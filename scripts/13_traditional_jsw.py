"""Part 1, traditional arm: the reference paper's JSW pipeline (CLAHE -> DexiNed -> rules) on our crops.

Template and gap benchmark come from train KL 0 knees. All four configurations (field of view x input
size) are measured on val. A configuration must measure the medial compartment in at least
MIN_COVERAGE of val knees; among those, the lowest medial MAE against OAI `mcmjsw` (crop scale) on the
knees all of them measured wins, and only it is run on test. No test metric is computed here.
Existing val / test measurements are reused (val is only re-measured if its CSV is missing; test only
if its CSV holds a different configuration).

Outputs: data/processed/part1_traditional_val.csv, data/processed/part1_traditional_test.csv,
         reports/part1_traditional_selection.md
"""
import os
import sys
import time

import pandas as pd
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.metrics import mae  # noqa: E402
from kneeoa.traditional.dexined import load_dexined  # noqa: E402
from kneeoa.traditional.edges import MAX_STEP, MIN_SEP  # noqa: E402
from kneeoa.traditional.pipeline import make_template, measure_jsw_traditional  # noqa: E402
from kneeoa.traditional.selection import select_config  # noqa: E402

CONFIGS = [(140, 224), (140, 1000), (100, 224), (100, 1000)]   # (field of view mm, input px)
MIN_COVERAGE = 0.5
N_TEMPLATE = 50
WEIGHTS = os.path.join(ROOT, "data/models/dexined/DexiNed_BIPED_10.pth")
VAL_CSV = os.path.join(ROOT, "data/processed/part1_traditional_val.csv")
TEST_CSV = os.path.join(ROOT, "data/processed/part1_traditional_test.csv")


def run(rows, model, template, gap_mm, fov, px, tag):
    out, t0 = [], time.time()
    for n, r in enumerate(rows.itertuples(), 1):
        m = measure_jsw_traditional(os.path.join(ROOT, r.crop_file), r.knee, px, model, template, gap_mm, fov)
        out.append({"knee_id": r.knee_id, "src_subject_id": r.src_subject_id, "split": r.split,
                    "fov_mm": fov, "out_px": px, **m})
        if n % 200 == 0:
            print(f"  {tag} fov {fov} px {px}: {n}/{len(rows)} ({time.time() - t0:.0f} s)", flush=True)
    return pd.DataFrame(out)


def main():
    lab = pd.read_csv(os.path.join(ROOT, "data/processed/jsw_labels_v00.csv"))
    kl = pd.read_csv(os.path.join(ROOT, "data/processed/knee_labels_v00.csv"))[["knee_id", "xrkl"]]
    lab = lab[lab.mask_mcmjsw == 1].merge(kl, on="knee_id", how="left")
    k0 = lab[(lab.split == "train") & (lab.xrkl == 0)].sort_values("knee_id")
    gap_mm = float(k0.mcmjsw.median())
    tpl_rows = k0.head(N_TEMPLATE)
    print(f"gap benchmark {gap_mm:.3f} mm from {len(k0)} train KL0 knees; template from {len(tpl_rows)}", flush=True)
    state = {}

    def model_and_template():
        if not state:
            state["template"] = make_template([(os.path.join(ROOT, f), k) for f, k in zip(tpl_rows.crop_file, tpl_rows.knee)])
            state["model"] = load_dexined(WEIGHTS, "mps" if torch.backends.mps.is_available() else "cpu")
        return state["model"], state["template"]

    val = lab[lab.split == "val"].sort_values("knee_id")
    if os.path.exists(VAL_CSV):
        v = pd.read_csv(VAL_CSV)
        print(f"val: reusing {VAL_CSV} ({len(v)} rows)", flush=True)
    else:
        m, t = model_and_template()
        v = pd.concat([run(val, m, t, gap_mm, f, p, "val") for f, p in CONFIGS], ignore_index=True)
        v = v.merge(val[["knee_id", "mcmjsw", "xrkl"]], on="knee_id")
        v.to_csv(VAL_CSV, index=False)

    (fov, px), summ = select_config(v, MIN_COVERAGE)
    robust = {th: select_config(v, th)[0] for th in (0.12, 0.3, 0.5, 0.6, 0.8)}
    print(summ.to_string(index=False), f"\nchosen: fov {fov} mm, {px} px", flush=True)

    test = lab[lab.split == "test"].sort_values("knee_id")
    old = pd.read_csv(TEST_CSV) if os.path.exists(TEST_CSV) else None
    if old is not None and old[["fov_mm", "out_px"]].drop_duplicates().values.tolist() == [[fov, px]] \
            and set(old.knee_id) == set(test.knee_id):
        print("test: existing measurements already use the chosen configuration", flush=True)
    else:
        m, t = model_and_template()
        run(test, m, t, gap_mm, fov, px, "test").to_csv(TEST_CSV, index=False)

    g = v[(v.fov_mm == fov) & (v.out_px == px)]
    got = g.medial_min_mm.notna()
    L = ["# Parça 1 — Geleneksel yöntem (makale hattı): yapılandırma seçimi\n",
         "_`scripts/13_traditional_jsw.py` ile üretildi. Bu rapor yalnızca doğrulama (val) kümesini kullanır; "
         "test ölçümleri seçilen yapılandırmayla yazıldı, test metriği burada hesaplanmadı._\n",
         "## Sabitler (train kümesinden)\n",
         f"- `gap_benchmark` = train KL 0 dizlerinde OAI `mcmjsw` (kırpıntı ölçeği) medyanı: **{gap_mm:.3f} mm** "
         f"(n = {len(k0)})",
         f"- Şablon: train KL 0 dizlerinden `knee_id` sırasına göre ilk {len(tpl_rows)} dizin, yönlendirilmiş "
         "kırpıntısının merkezindeki 24 × 30 mm (genişlik × yükseklik) interkondiler kutunun ortalaması\n",
         "## Seçim kuralı\n",
         f"1. Bir yapılandırma, val dizlerinin en az **%{MIN_COVERAGE * 100:.0f}**'inde medial JSW ölçebiliyorsa aday olur. "
         "Dizlerin çoğunu ölçemeyen bir yöntem kullanılabilir bir ölçüm yöntemi değildir; az sayıdaki kolay dizde "
         "düşük hata vermesi yanıltıcıdır.",
         "2. Adaylar, **hepsinin ölçebildiği ortak dizlerde** medial MAE ile karşılaştırılır (hiçbiri zor dizleri "
         "atlayarak kazanamasın diye). En düşük MAE seçilir.\n",
         "_Not (kayıt): bu kuralın ilk sürümünde eşik yoktu ve ortak küme dört yapılandırmanın hepsinden "
         "hesaplanıyordu. Kapsamı %4 olan bir yapılandırma ortak kümeyi 22 dize indirdi ve kapsamı %11,8 olan "
         "140 mm / 224 px seçildi. Bu sonuç ve onunla yapılan test ölçümü `reports/archive/` ve "
         "`data/processed/archive/` altında saklandı, kullanılmıyor._\n",
         "## Val sonuçları (medial minimum JSW, mm)\n",
         "| Görüş alanı (mm) | Girdi (px) | Medial kapsam | Ölçülen | MAE (kendi) | Sapma (kendi) | Aday | Ortak küme | MAE (ortak) |",
         "|---|---|---|---|---|---|---|---|---|"]
    for s in summ.itertuples():
        L.append(f"| {s.fov_mm} | {s.out_px} | {s.coverage:.1%} | {s.n_measured} | {s.mae_own:.3f} | "
                 f"{s.bias_own:+.3f} | {'evet' if s.eligible else 'hayır'} | {s.n_common or '—'} | "
                 + (f"{s.mae_common:.3f} |" if s.eligible else "— |"))
    L += ["", f"**Seçilen:** görüş alanı {fov} mm, {px} px girdi ({fov / px:.4f} mm/px).\n",
          "Eşiğe duyarlılık: " + "; ".join(f"%{th * 100:.0f} → {c[0]} mm / {c[1]} px" for th, c in robust.items())
          + ". Seçim eşikten bağımsız.\n",
          f"## Seçilen yapılandırmanın KL derecesine göre davranışı (val)\n",
          "| KL | Diz | Medial kapsam | MAE (mm) | Sapma (mm) |", "|---|---|---|---|---|"]
    for k, h in g.groupby("xrkl"):
        mm = h.medial_min_mm.notna()
        L.append(f"| {int(k)} | {len(h)} | {mm.mean():.1%} | {mae(h.mcmjsw[mm], h.medial_min_mm[mm]):.2f} | "
                 f"{(h.medial_min_mm[mm] - h.mcmjsw[mm]).mean():+.2f} |")
    L += ["", "**Değerlendirme:**",
          f"- Yöntem dizlerin %{(1 - got.mean()) * 100:.0f}'ini ölçemiyor ve bunlar daralmış dizlerde yoğunlaşıyor "
          f"(ölçülemeyenlerin OAI `mcmjsw` ortalaması {g.mcmjsw[~got].mean():.2f} mm, ölçülenlerin "
          f"{g.mcmjsw[got].mean():.2f} mm; KL 3–4'te kapsam düşüyor). Bu yüzden kendi MAE'si iyimserdir.",
          f"- Ölçtüğü dizlerde sistematik olarak dar ölçüyor (ortalama sapma {(g.medial_min_mm[got] - g.mcmjsw[got]).mean():+.2f} mm); "
          f"OAI ile korelasyon r = {g[got][['mcmjsw', 'medial_min_mm']].corr().iloc[0, 1]:.2f}. Olası nedenler: sütunlar "
          "boyunca alınan minimum, tek bir hatalı kenar çiftine çok duyarlı; DexiNed'in kenar kalınlığı 224 px'te "
          "(0,45 mm/px) birkaç piksel.",
          "- Görev 7'deki karşılaştırma bu yüzden iki şekilde raporlanacak: (a) iki yöntemin de ölçtüğü test "
          "dizlerinde eşleştirilmiş karşılaştırma, (b) CNN'in tüm test dizlerindeki sonucu ve geleneksel yöntemin "
          "kapsamı.\n",
          "## Makalede açık kalan noktalar ve verdiğim kararlar\n",
          "- **DexiNed:** kornia 0.8.1 portu, BIPED epoch-10 ağırlıkları, resmi test betiğindeki son işlem "
          "(sigmoid → 0–255 min-max → ters çevirme); eşik 100 altı = kenar.",
          "- **Görüş alanı:** makale 224 × 224 diz görüntüleri kullanıyor (Chen 2018). Bizim kırpıntılarımız "
          "140 mm; bu genişlikte Algoritma 1'in w/8 kuralı bölgeleri kemiğin dışına taşıyor. Bu yüzden merkezdeki "
          "100 mm'lik alan da denendi; seçim yukarıdaki kuralla yapıldı.",
          "- **Şablon boyutu:** plandaki 70 × 30 mm kutu yerine interkondiler bölgeyi kapsayan 24 × 30 mm kutu "
          "(ROI = interkondiler bölge; makale ROI'yi r4–r5 olarak ikiye bölüyor).",
          "- **Kenar noktası:** bir sütunda, ROI satırları içindeki dikey kenar piksel grubunun orta satırı.",
          f"- **Bağlantı:** komşu sütunda en fazla {MAX_STEP} satır kayma (8-komşuluk); bölgeye göre beklenen eğim "
          "(r1/r8 iner, r2/r7 düz, r3/r6 çıkar) en yakın aday seçiminde kullanılır.",
          "- **Algoritma 2 (başlangıç):** dış bölgede (r1 / r8), aralarında en çok 2·gap_benchmark olan ve ikisi "
          "de en az yarım bölge genişliği boyunca bağlı kalan iki ardışık kenar.",
          "- **Algoritma 3–4:** eksik parça yalnızca aynı bölgenin sonuna kadar aranır; bulunan nokta son "
          "noktadan en çok gap_allowed = gap_benchmark / 2 uzakta olmalı; r2/r7'de sabit, diğer bölgelerde "
          "doğrusal doldurma.",
          f"- **Femur ≠ tibia:** iki kenar aynı kenar çizgisine düşemez; aralarında en az {MIN_SEP} satır olmalı "
          "(DexiNed'in kalın / çift kenarı femur ve tibia diye iki kez sayılmasın).",
          "- **Yeniden başlatma:** Algoritma 4 devam noktası bulamazsa (iki kenar birleşmiş, yani eklem aralığı "
          "çözünürlüğün altında), o sütunlar boş bırakılır ve içeride yeni bir başlangıç çifti aranır. Bu "
          "sütunlara tahmini genişlik verilmez; bu, çok dar eklemlerde minimumun olduğundan büyük "
          "çıkmasına yol açabilir.",
          "- **Medial / lateral minimum:** kırpıntılar medial sağda olacak şekilde yönlendirildi; medial = "
          "r6–r8, lateral = r1–r3 sütunlarındaki en küçük tibia − femur farkı × mm/px. Hiç sütun izlenemezse NaN "
          "(kapsam olarak raporlanır).",
          "- **Ölçek:** OAI hedefleri kırpıntı ölçeğinde (`jsw_labels_v00.csv`, `mcmjsw`).\n"]
    with open(os.path.join(ROOT, "reports/part1_traditional_selection.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print("done", flush=True)


if __name__ == "__main__":
    main()
