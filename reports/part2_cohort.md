# Parça 2 — Kohort ve özellik setleri

_`scripts/16_build_prognosis_cohort.py` ile üretildi._

## Kohort

- Dahil: kullanılabilir baseline kırpıntısı olan, OAI proje 16 `mcmjsw` değeri hem V00'da hem V06'da (≈ 48. ay) olan dizler; V00'da `mcmjsw > 0`, kemik kemiğe değil (`mjswbb ≠ 1`), ölçülemedi bayrağı yok.
- Sonuç: `delta_mm = mjsw48 − mjsw0` (iki ham OAI okuması); olay = `delta_mm ≤ -0.7` mm.
- Toplam **4881** diz, **1211** olay (%24.8).

| Bölüm | Diz | Olay | Olay oranı | Ortalama değişim (mm) |
|---|---|---|---|---|
| train | 3452 | 869 | 25.2% | -0.409 |
| val | 711 | 179 | 25.2% | -0.422 |
| test | 718 | 163 | 22.7% | -0.386 |

## Özellik setleri (hepsi yalnızca baseline bilgisi)

| Set | Özellik sayısı | Eksik değer içeren diz oranı |
|---|---|---|
| A | 25 | 14.6% |
| A+G | 53 | 14.6% |
| B | 51 | 40.6% |
| B+G | 79 | 40.6% |

- A (klinik): race, ethnicity, site, e_cohort, bmi, height_av, weight_met, famhxkr, koos_qol, physical, mental, pase, cesd, w20mpace, w400mtim, cspace, womac_pain, womac_stiffness, womac_disability, womac_total, koos_pain, koos_symptoms, knee_surgery_ever, age_at_image, sex
- B'nin A'ya eklediği uzman ölçümleri: mcmjsw, jsw150, jsw175, jsw200, jsw225, jsw250, jsw275, jsw300, ljsw700, ljsw725, ljsw750, ljsw775, ljsw800, ljsw825, ljsw850, ljsw875, ljsw900, xrkl, xrjsm, xrjsl, xrostm, xrostl, xrosfm, xrosfl, ftangle, bmang
- G (görüntü): g_mcmjsw, g_jsw150, g_jsw175, g_jsw200, g_jsw225, g_jsw250, g_jsw275, g_jsw300, g_ljsw700, g_ljsw725, g_ljsw750, g_ljsw775, g_ljsw800, g_ljsw825, g_ljsw850, g_ljsw875, g_ljsw900, g_lateral_min_pred, g_pc1, g_pc2, g_pc3, g_pc4, g_pc5, g_pc6, g_pc7, g_pc8, g_pc9, g_pc10
- G, train dizileri için o dizi görmemiş kat modellerinden (çapraz üretim), val/test için tam modelden gelir; temsil PCA'sı yalnızca train dizileriyle kuruldu.
- Hiçbir sette V06 değeri, `delta_mm` ya da olay bilgisi yok (betik bunu doğrular).

