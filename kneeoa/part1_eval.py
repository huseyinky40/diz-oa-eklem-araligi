"""Part 1 evaluation on the test split: CNN vs the paper's traditional pipeline, mm JSW against OAI.

Medial: OAI `mcmjsw` (crop scale). Lateral: minimum of the OAI lateral profile (ljsw700..900), on knees
with the full profile. The head-to-head comparison uses the knees both methods measured; the CNN is also
reported on every labelled test knee, together with the traditional method's coverage.
Success (design 7.5): CI of MAE(CNN) - MAE(traditional) entirely below 0 AND CCC(CNN) >= 0.80.
"""
import numpy as np
import pandas as pd

from kneeoa.jsw_labels import LATERAL, MEDIAL
from kneeoa.metrics import bland_altman, lins_ccc, mae, paired_bootstrap, pearson_r, rmse

CCC_MIN = 0.80
KL_GROUPS = {"KL 0–1": (0, 1), "KL 2": (2,), "KL 3–4": (3, 4)}
# Report text; the val numbers come from scripts/18_review_sensitivity_val.py (independent review, 2026-10-31).
LIMITATIONS = [
    "Referans OAI'nin kendi uzman ölçümüdür (proje 16) ve CNN bu ölçümü yeniden üretmeyi öğrendi. Sonuç "
    "\"OAI uzman ölçümüyle uyum\" olarak okunmalı, anatomik gerçeğe karşı doğruluk olarak değil.",
    "Koşullar eşit değil: CNN OAI etiketleriyle eğitildi, makalenin yöntemi eğitimsiz ve kural tabanlı. Asıl "
    "mesaj, mm ölçümünde öğrenen yöntemin kural tabanlı hattan çok daha doğru ve kapsamlı olması.",
    "Geleneksel yöntem, makaledeki tarife göre bizim yeniden uygulamamızdır, yazarların kodu değil. Makale mm "
    "değil JSN yüzdesi veriyor (Algoritma 5); mm cinsinden karşılaştırmayı biz kurduk.",
    "Raporlanan çalıştırmada makalenin Algoritma 3, satır 7–10 kuralı eksikti: tibia kenarı için daha uzaktaki "
    "geçerli kenarın seçilmesi. Kural sonradan eklendi. Val'de geleneksel MAE 1,18 mm'den 1,00 mm'ye indi "
    "(`reports/review_sensitivity_val.md`). Testte, kullanıcı onayıyla sonradan yapılan ek analizde (testin ikinci "
    "kullanımı) geleneksel MAE 1,21 mm'den 1,01 mm'ye indi; fark −0,83 mm [−0,89; −0,77], karar yine SAĞLANDI "
    "(`reports/part1_traditional_alg3_ek.md`).",
    "Farkın bir kısmı geleneksel yöntemin sabit sapmasından geliyor: ölçtüğü dizlerde ortalama yaklaşık 1 mm "
    "dar ölçüyor. Bu sabit sapma val'de val'e uydurularak giderildiğinde (yöntem için en iyimser durum) MAE "
    "0,78 mm, doğrusal kalibrasyonla 0,73 mm oluyor; CNN aynı dizlerde 0,175 mm. Karar değişmiyor, ama farkın "
    "büyüklüğünün bir bölümü kalibrasyon eksikliğinden kaynaklanıyor.",
    "CNN'in erken durdurması val `mcmjsw` MAE'sine göre yapıldı; val sayıları bu yüzden iyimser. Test sayıları "
    "bundan etkilenmez.",
    "Tüm sonuçlar OAI içi; başka hastane veya cihaz verisiyle dış doğrulama yapılmadı. Swissray cihazında ölçek "
    "belirsizliği var (`reports/part1_scale_check.md`).",
]


def agreement(y, p) -> dict:
    y, p = np.asarray(y, float), np.asarray(p, float)
    ok = ~(np.isnan(y) | np.isnan(p))
    if ok.sum() < 2:
        return {"n": int(ok.sum()), "mae": np.nan, "rmse": np.nan, "r": np.nan, "ccc": np.nan,
                "ba_bias": np.nan, "ba_loa_low": np.nan, "ba_loa_high": np.nan}
    y, p = y[ok], p[ok]
    ba = bland_altman(y, p)
    return {"n": int(ok.sum()), "mae": mae(y, p), "rmse": rmse(y, p), "r": pearson_r(y, p), "ccc": lins_ccc(y, p),
            "ba_bias": ba["bias"], "ba_loa_low": ba["loa_low"], "ba_loa_high": ba["loa_high"]}


def _table(rows):
    return pd.DataFrame([{"method": m, "set": s, **agreement(y, p)} for m, s, y, p in rows])


def evaluate_part1(labels, cnn, trad, images, n_boot: int = 2000) -> dict:
    t = labels[labels.split == "test"]
    c = cnn[(cnn.split == "test") & (cnn.source == "full")]
    c = c[["knee_id", "lateral_min_pred"] + ["mcmjsw"] + MEDIAL + LATERAL].rename(
        columns=lambda k: k if k == "knee_id" else f"cnn_{k}")
    r = trad[trad.split == "test"][["knee_id", "medial_min_mm", "lateral_min_mm"]].rename(
        columns={"medial_min_mm": "trad_med", "lateral_min_mm": "trad_lat"})
    d = (t.merge(c, on="knee_id", how="left").merge(r, on="knee_id", how="left")
         .merge(images[["knee_id", "manufacturer", "modality"]], on="knee_id", how="left"))

    med = d[d.mask_mcmjsw == 1]
    both = med[med.cnn_mcmjsw.notna() & med.trad_med.notna()]
    main = _table([("CNN", "ikisinin de ölçtüğü", both.mcmjsw, both.cnn_mcmjsw),
                   ("Geleneksel", "ikisinin de ölçtüğü", both.mcmjsw, both.trad_med),
                   ("CNN", "tüm etiketli test", med.mcmjsw, med.cnn_mcmjsw)])
    boot = paired_bootstrap(both.mcmjsw, both.cnn_mcmjsw, both.trad_med, both.src_subject_id, mae, n_boot)
    ccc_cnn = float(main.ccc.iloc[0])
    verdict = bool(boot["hi"] < 0 and ccc_cnn >= CCC_MIN)

    full_lat = (d[[f"mask_{k}" for k in LATERAL]] == 1).all(axis=1)
    lat = d[full_lat].assign(lat_true=lambda x: x[LATERAL].min(axis=1))
    lat_both = lat[lat.cnn_lateral_min_pred.notna() & lat.trad_lat.notna()]
    lateral = _table([("CNN", "ikisinin de ölçtüğü", lat_both.lat_true, lat_both.cnn_lateral_min_pred),
                      ("Geleneksel", "ikisinin de ölçtüğü", lat_both.lat_true, lat_both.trad_lat),
                      ("CNN", "tam lateral profili olan tüm test", lat.lat_true, lat.cnn_lateral_min_pred)])

    profile = pd.DataFrame([{"target": k, "n": int((d[f"mask_{k}"] == 1).sum()),
                             "mae": mae(d.loc[d[f"mask_{k}"] == 1, k], d.loc[d[f"mask_{k}"] == 1, f"cnn_{k}"])}
                            for k in ["mcmjsw"] + MEDIAL + LATERAL])

    groups = [(name, med.xrkl.isin(kls)) for name, kls in KL_GROUPS.items()]
    groups += [(f"{m} / {mo}", (med.manufacturer == m) & (med.modality == mo))
               for (m, mo), _ in med.groupby(["manufacturer", "modality"])]
    sub = []
    for name, sel in groups:
        g = med[sel]
        gb = g[g.cnn_mcmjsw.notna() & g.trad_med.notna()]
        sub.append({"group": name, "n": len(g), "trad_coverage": float(g.trad_med.notna().mean()) if len(g) else np.nan,
                    "n_both": len(gb), "mae_cnn_both": mae(gb.mcmjsw, gb.cnn_mcmjsw) if len(gb) else np.nan,
                    "mae_trad_both": mae(gb.mcmjsw, gb.trad_med) if len(gb) else np.nan,
                    "mae_cnn_all": mae(g.mcmjsw, g.cnn_mcmjsw) if len(g) else np.nan})
    bb = med[med.mjswbb == 1]
    bone = _table([("CNN", "kemik kemiğe", bb.mcmjsw, bb.cnn_mcmjsw), ("Geleneksel", "kemik kemiğe", bb.mcmjsw, bb.trad_med)])
    bone["n_knees"] = len(bb)
    return {"main": main, "lateral": lateral, "profile": profile, "subgroups": pd.DataFrame(sub),
            "bootstrap": boot, "verdict": verdict, "ccc_cnn": ccc_cnn, "bone_on_bone": bone,
            "coverage": {"n_labelled": len(med), "n_trad": int(med.trad_med.notna().sum()),
                         "n_cnn": int(med.cnn_mcmjsw.notna().sum()), "n_both": len(both)},
            "medial_both": both, "medial_all": med}
