"""Part 1 CNN: millimetre JSW (17 OAI targets) regressed from a knee crop.

ResNet-34 (ImageNet weights) + Linear(512, 17), masked smooth-L1 on train-standardized targets,
early stopping on val `mcmjsw` MAE. Crops are oriented (medial on the right) and resized to 512 px
(140 mm / 512 = 0.273 mm/px). No horizontal flip: it would swap medial and lateral.
"""
import copy
import os
import time

import cv2
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision

from kneeoa.crops import oriented_crop
from kneeoa.jsw_labels import TARGETS
from kneeoa.metrics import mae

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CROP_MM = 140.0
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], np.float32)[:, None, None]
IMAGENET_STD = np.array([0.229, 0.224, 0.225], np.float32)[:, None, None]
DEFAULTS = {"size": 512, "lr": 3e-4, "wd": 1e-4, "batch": 32, "epochs": 40, "patience": 5, "seed": 2026}


def get_device() -> str:
    return "mps" if torch.backends.mps.is_available() else "cpu"


def load_resized(df: pd.DataFrame, size: int = 512) -> np.ndarray:
    """Oriented crops resized to size x size (uint16, same intensity scale as the PNGs)."""
    out = np.empty((len(df), size, size), np.uint16)
    for i, (f, k) in enumerate(zip(df.crop_file, df.knee)):
        a = cv2.resize(oriented_crop(f if os.path.isabs(f) else os.path.join(ROOT, f), k), (size, size),
                       interpolation=cv2.INTER_AREA)
        out[i] = np.clip(np.rint(a), 0, 65535)
    return out


class KneeCropDataset(torch.utils.data.Dataset):
    """(image 3xSxS, targets mm with masked entries set to 0, mask) per knee."""

    def __init__(self, df: pd.DataFrame, size: int = 512, train: bool = False, images=None, seed=None):
        self.df = df.reset_index(drop=True)
        self.size, self.train = size, train
        self.images = load_resized(self.df, size) if images is None else images
        m = self.df.reindex(columns=[f"mask_{t}" for t in TARGETS]).fillna(0).to_numpy(np.float32)
        t = self.df.reindex(columns=TARGETS).to_numpy(np.float32)
        self.masks = m
        self.targets = np.where(m > 0, np.nan_to_num(t), 0).astype(np.float32)
        self.rng = np.random.default_rng(seed)

    def __len__(self):
        return len(self.df)

    def __getitem__(self, i):
        s = self.size
        a = self.images[i].astype(np.float32)
        lo, hi = np.percentile(a[int(0.2 * s):int(0.8 * s), int(0.2 * s):int(0.8 * s)], [1, 99])
        a = np.clip((a - lo) / max(hi - lo, 1e-6), 0, 1)
        if self.train:
            r = self.rng
            M = cv2.getRotationMatrix2D((s / 2, s / 2), r.uniform(-5, 5), 1.0)
            M[:, 2] += r.uniform(-3, 3, 2) / (CROP_MM / s)          # +-3 mm shift
            a = cv2.warpAffine(a, M, (s, s), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            a = a * r.uniform(0.9, 1.1) + r.uniform(-0.1, 0.1)       # contrast, brightness +-10 %
        x = (np.repeat(a[None], 3, axis=0) - IMAGENET_MEAN) / IMAGENET_STD
        return torch.from_numpy(x.astype(np.float32)), torch.from_numpy(self.targets[i]), torch.from_numpy(self.masks[i])


class JSWRegressor(nn.Module):
    """forward(x) -> (prediction in train-standardized units, 512-d embedding)."""

    def __init__(self, n_out: int = 17, pretrained: bool = True):
        super().__init__()
        net = torchvision.models.resnet34(weights=torchvision.models.ResNet34_Weights.IMAGENET1K_V1 if pretrained else None)
        net.fc = nn.Identity()
        self.backbone = net
        self.head = nn.Linear(512, n_out)
        self.register_buffer("t_mean", torch.zeros(n_out))
        self.register_buffer("t_std", torch.ones(n_out))

    def forward(self, x):
        e = self.backbone(x)
        return self.head(e), e


def masked_smooth_l1(pred, target, mask) -> torch.Tensor:
    loss = F.smooth_l1_loss(pred, target, reduction="none") * mask
    return loss.sum() / mask.sum().clamp(min=1)


@torch.no_grad()
def _run_eval(model, loader, dev):
    model.eval()
    preds, embs, losses = [], [], []
    for x, y, m in loader:
        p, e = model(x.to(dev))
        y, m = y.to(dev), m.to(dev)
        losses.append(masked_smooth_l1(p, (y - model.t_mean) / model.t_std, m).item() * len(x))
        preds.append((p * model.t_std + model.t_mean).cpu().numpy())
        embs.append(e.cpu().numpy())
    return np.concatenate(preds), np.concatenate(embs), sum(losses) / len(loader.dataset)


def fit(train_df, val_df, cfg=None, train_images=None, val_images=None, log=print, ckpt=None):
    """Train on train_df, early-stop on val `mcmjsw` MAE; returns (best model, history).

    With `ckpt`, the full training state is saved after every epoch and, if the file exists, training
    resumes from it (model, optimizer, shuffling and augmentation random state, history, early stopping).
    """
    cfg = {**DEFAULTS, **(cfg or {})}
    torch.manual_seed(cfg["seed"])
    dev = get_device()
    tr = KneeCropDataset(train_df, cfg["size"], True, train_images, seed=cfg["seed"])
    va = KneeCropDataset(val_df, cfg["size"], False, val_images)
    model = JSWRegressor(len(TARGETS)).to(dev)
    tm = np.where(tr.masks > 0, tr.targets, np.nan)
    model.t_mean.copy_(torch.tensor(np.nanmean(tm, axis=0), dtype=torch.float32))
    model.t_std.copy_(torch.tensor(np.maximum(np.nanstd(tm, axis=0), 1e-3), dtype=torch.float32))
    g = torch.Generator().manual_seed(cfg["seed"])
    tl = torch.utils.data.DataLoader(tr, batch_size=cfg["batch"], shuffle=True, generator=g)
    vl = torch.utils.data.DataLoader(va, batch_size=64)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg["lr"], weight_decay=cfg["wd"])
    k = TARGETS.index("mcmjsw")
    vm = va.masks[:, k] > 0
    best, best_state, wait, hist, start = np.inf, None, 0, [], 1
    if ckpt and os.path.exists(ckpt):
        st = torch.load(ckpt, map_location="cpu", weights_only=True)
        model.load_state_dict(st["model"])
        opt.load_state_dict(st["opt"])
        g.set_state(st["gen"])
        tr.rng.bit_generator.state = st["rng"]
        best, best_state, wait, hist = st["best"], st["best_state"], st["wait"], st["hist"]
        start = cfg["epochs"] + 1 if st["stopped"] else st["epoch"] + 1
        log(f"resumed from {ckpt} after epoch {st['epoch']}")
    for ep in range(start, cfg["epochs"] + 1):
        t0, tot = time.time(), 0.0
        model.train()
        for x, y, m in tl:
            x, y, m = x.to(dev), y.to(dev), m.to(dev)
            loss = masked_smooth_l1(model(x)[0], (y - model.t_mean) / model.t_std, m)
            opt.zero_grad()
            loss.backward()
            opt.step()
            tot += loss.item() * len(x)
        p, _, vloss = _run_eval(model, vl, dev)
        v_mae = mae(va.targets[vm, k], p[vm, k])
        hist.append({"epoch": ep, "train_loss": float(tot / len(tr)), "val_loss": float(vloss),
                     "val_mae_mcmjsw": float(v_mae), "seconds": float(time.time() - t0)})
        log(f"epoch {ep}: train {tot / len(tr):.4f} val {vloss:.4f} val mcmjsw MAE {v_mae:.3f} mm ({time.time() - t0:.0f} s)")
        stop = False
        if v_mae < best:
            best, best_state, wait = float(v_mae), copy.deepcopy({n: t.cpu() for n, t in model.state_dict().items()}), 0
        else:
            wait += 1
            stop = wait >= cfg["patience"]
        if ckpt:
            torch.save({"model": {n: t.cpu() for n, t in model.state_dict().items()}, "opt": opt.state_dict(),
                        "gen": g.get_state(), "rng": tr.rng.bit_generator.state, "best": best,
                        "best_state": best_state, "wait": wait, "hist": hist, "epoch": ep, "stopped": stop},
                       ckpt + ".tmp")
            os.replace(ckpt + ".tmp", ckpt)                # never leave a half-written checkpoint
        if stop:
            break
    model.load_state_dict(best_state)
    h = pd.DataFrame(hist)
    h["best"] = h.val_mae_mcmjsw == h.val_mae_mcmjsw.min()
    return model, h


def predict(model, df, images=None, size: int = 512):
    """mm predictions for the 17 targets (DataFrame with knee_id) and 512-d embeddings."""
    dev = next(model.parameters()).device
    ds = KneeCropDataset(df, size, False, images)
    p, e, _ = _run_eval(model, torch.utils.data.DataLoader(ds, batch_size=64), dev)
    out = pd.DataFrame(p, columns=TARGETS)
    out.insert(0, "knee_id", ds.df.knee_id.values)
    return out, e


def load_trained(name: str) -> JSWRegressor:
    """A saved Part 1 model ('full' or 'fold0'..'fold4') in eval mode on get_device()."""
    ck = torch.load(os.path.join(ROOT, "data/models/jsw_cnn", f"{name}.pt"), map_location="cpu", weights_only=True)
    m = JSWRegressor(len(TARGETS), pretrained=False)
    m.load_state_dict(ck["state_dict"])
    return m.to(get_device()).eval()


def save_embeddings(path, knee_id, embed, source) -> None:
    """npz with fixed-width string ids, so readers can load it with allow_pickle=False."""
    np.savez(path, knee_id=np.asarray(knee_id).astype(str), embed=np.asarray(embed, np.float32),
             source=np.asarray(source).astype(str))
