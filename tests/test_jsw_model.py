import os

import numpy as np
import pandas as pd
import pytest
import torch

from kneeoa.jsw_model import JSWRegressor, KneeCropDataset, masked_smooth_l1

LABELS = "data/processed/jsw_labels_v00.csv"


def test_masked_loss_ignores_masked_entries():
    pred = torch.tensor([[1.0, 2.0, 3.0]])
    mask = torch.tensor([[1.0, 0.0, 1.0]])
    a = masked_smooth_l1(pred, torch.tensor([[1.5, 0.0, 2.0]]), mask)
    b = masked_smooth_l1(pred, torch.tensor([[1.5, 99.0, 2.0]]), mask)
    assert torch.isclose(a, b)
    assert a.item() > 0


def test_regressor_output_shapes():
    m = JSWRegressor(n_out=17, pretrained=False).eval()
    with torch.no_grad():
        pred, emb = m(torch.zeros(2, 3, 512, 512))
    assert pred.shape == (2, 17) and emb.shape == (2, 512)


@pytest.mark.skipif(not os.path.exists(LABELS), reason="needs the processed crops")
def test_dataset_has_no_horizontal_flip():
    lab = pd.read_csv(LABELS).head(40)
    plain = KneeCropDataset(lab, size=512, train=False)
    diffs = [float(plain[i][0][0, :, :256].mean() - plain[i][0][0, :, 256:].mean()) for i in range(len(lab))]
    i = int(np.argmax(np.abs(diffs)))                 # the knee with the most lopsided brightness
    aug = KneeCropDataset(lab.iloc[[i]], size=512, train=True)
    signs = {np.sign(float(x[0, :, :256].mean() - x[0, :, 256:].mean())) for x in (aug[0][0] for _ in range(20))}
    assert signs == {np.sign(diffs[i])}


def test_saved_embeddings_load_without_pickle(tmp_path):
    from kneeoa.jsw_model import save_embeddings

    path = str(tmp_path / "embed.npz")
    ids, src = np.array(["9XXXXXX_R", "9XXXXXX_L"], dtype=object), np.array(["full", "fold0"], dtype=object)
    save_embeddings(path, ids, np.ones((2, 512), np.float32), src)
    e = np.load(path, allow_pickle=False)
    assert e["knee_id"].tolist() == ids.tolist() and e["source"].tolist() == src.tolist()
    assert e["embed"].shape == (2, 512)


@pytest.mark.skipif(not os.path.exists(LABELS), reason="needs the processed crops")
def test_fit_resumes_from_checkpoint(tmp_path):
    from kneeoa.jsw_model import fit

    lab = pd.read_csv(LABELS)
    lab = lab[lab.mask_mcmjsw == 1]
    tr, va = lab[lab.split == "train"].head(8), lab[lab.split == "val"].head(4)
    cfg = {"size": 64, "batch": 4, "patience": 5}
    ck = str(tmp_path / "last.pt")
    _, h1 = fit(tr, va, {**cfg, "epochs": 1}, ckpt=ck, log=lambda m: None)
    assert os.path.exists(ck)
    _, h2 = fit(tr, va, {**cfg, "epochs": 2}, ckpt=ck, log=lambda m: None)
    assert h2.epoch.tolist() == [1, 2]                  # epoch 1 restored, only epoch 2 trained
    assert h2.val_mae_mcmjsw.iloc[0] == h1.val_mae_mcmjsw.iloc[0]


@pytest.mark.skipif(not os.path.exists("data/models/jsw_cnn/full.pt"), reason="needs trained models")
def test_load_trained_restores_target_scaling():
    from kneeoa.jsw_model import load_trained

    m = load_trained("full")
    assert not m.training and float(m.t_std[0]) > 0.1      # buffers come from the checkpoint, not defaults
