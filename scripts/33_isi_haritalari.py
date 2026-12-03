"""Heat maps: where does the full Part 1 CNN look when it measures the medial minimum JSW? (design D, qualitative)

Sample fixed in docs/design/2026-11-02-ek-analizler-tasarim.md before running: test knees with a medial label, the
first 2 by knee_id for each expert KL grade, plus the 3 with the largest full-model mcmjsw error. Grad-CAM on the
last convolutional block (backbone.layer4) for the mcmjsw output; the map is |sum_k w_k A_k| (w_k = mean gradient),
i.e. how strongly a region moves the prediction in either direction, normalised to [0, 1] per knee.

Outputs: reports/figures/isi_haritalari.png, reports/isi_haritalari.md
"""
import os
import sys

import cv2
import matplotlib
import numpy as np
import pandas as pd
import torch

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.jsw_labels import TARGETS  # noqa: E402
from kneeoa.jsw_model import KneeCropDataset, load_trained  # noqa: E402

OUT = TARGETS.index("mcmjsw")


def gradcam(model, x) -> np.ndarray:
    acts, grads = {}, {}
    layer = model.backbone.layer4
    h1 = layer.register_forward_hook(lambda m, i, o: acts.__setitem__("a", o))
    h2 = layer.register_full_backward_hook(lambda m, gi, go: grads.__setitem__("g", go[0]))
    model.zero_grad()
    pred, _ = model(x)
    pred[0, OUT].backward()
    h1.remove(), h2.remove()
    w = grads["g"].mean(dim=(2, 3), keepdim=True)
    cam = (w * acts["a"]).sum(dim=1)[0].abs().detach().cpu().numpy()
    cam = cv2.resize(cam, (x.shape[3], x.shape[2]), interpolation=cv2.INTER_LINEAR)
    return cam / max(cam.max(), 1e-8)


def main():
    lab = pd.read_csv(os.path.join(ROOT, "data/processed/jsw_labels_v00.csv"))
    kl = pd.read_csv(os.path.join(ROOT, "data/processed/knee_labels_v00.csv"))[["knee_id", "xrkl"]]
    pr = pd.read_csv(os.path.join(ROOT, "data/processed/part1_cnn_preds.csv"))
    pr = pr[pr.source == "full"][["knee_id", "mcmjsw"]].rename(columns={"mcmjsw": "cnn"})
    t = lab[(lab.split == "test") & (lab.mask_mcmjsw == 1)].merge(kl, on="knee_id").merge(pr, on="knee_id")
    t["err"] = (t.cnn - t.mcmjsw).abs()
    t = t.sort_values("knee_id")
    pick = pd.concat([t[t.xrkl == g].head(2).assign(why=f"KL {g}") for g in range(5)]
                     + [t.nlargest(3, "err").assign(why="en büyük hata")])
    model = load_trained("full")
    ds = KneeCropDataset(pick[["knee_id", "crop_file", "knee"]].reset_index(drop=True))
    dev = next(model.parameters()).device
    n = len(pick)
    fig, axes = plt.subplots(3, (n + 2) // 3, figsize=(3.0 * ((n + 2) // 3), 9.6))
    for ax, i, r in zip(axes.ravel(), range(n), pick.itertuples()):
        x, _, _ = ds[i]
        cam = gradcam(model, x[None].to(dev))
        img = x[0].numpy() * 0.229 + 0.485
        ax.imshow(img, cmap="gray")
        ax.imshow(cam, cmap="jet", alpha=0.35)
        ax.set_title(f"{r.why}: uzman {r.mcmjsw:.2f}, CNN {r.cnn:.2f} mm", fontsize=7)
        ax.axis("off")
    for ax in axes.ravel()[n:]:
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "reports/figures/isi_haritalari.png"), dpi=110)
    plt.close(fig)
    L = ["# CNN nereye bakıyor? Isı haritaları (nitel)\n",
         "_`scripts/33_isi_haritalari.py` ile üretildi. Tasarım: `docs/design/2026-11-02-ek-analizler-tasarim.md` (D). "
         "Tam modelin medial en dar nokta çıktısı için Grad-CAM (son evrişim bloğu); renk, bir bölgenin tahmini ne kadar "
         "güçlü etkilediğini gösterir (yönü değil). Görüntüde medial taraf sağdadır. Sayısal iddia yoktur._\n",
         "- Örneklem önceden sabit: test dizlerinden her uzman KL derecesi için `knee_id` sırasına göre ilk 2 diz ve tam "
         "modelin en çok yanıldığı 3 diz.",
         "- Başlıklar: uzmanın ve CNN'in medial en dar nokta ölçümü (kırpıntı ölçeği, mm).",
         "- Görsel gözlem (2026-11-02, şekle bakılarak): haritalar hemen her dizde medial eklem aralığının üzerinde. En çok "
         "yanılınan 3 dizin 2'sinde pozisyonlama düzeneğinin metal cetveli eklemin hemen yanında ve ısı oraya taşıyor; "
         "cetvelin yakınlığı bir hata kaynağı olabilir (yalnızca gözlem, sınanmadı).\n",
         "![Isı haritaları](figures/isi_haritalari.png)\n"]
    with open(os.path.join(ROOT, "reports/isi_haritalari.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print(f"wrote heat maps for {n} knees")


if __name__ == "__main__":
    main()
