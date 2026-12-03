"""Build a local, offline viewer that shows every knee crop next to its labels.

Output (all under data/processed/, which stays local; NDA data must not be shared):
  knee_crops_v00_preview/<knee_id>.jpg   640 px display previews (8-bit, windowed; for viewing only)
  crop_viewer/index.html + data.js       open index.html in Safari/Chrome (double-click); no server needed
"""
import json
import os
from multiprocessing import Pool

import cv2
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(ROOT, "data/processed")
PREVIEW = os.path.join(PROC, "knee_crops_v00_preview")
VIEWER = os.path.join(PROC, "crop_viewer")
PREVIEW_PX = 640


def make_preview(kid):
    out = os.path.join(PREVIEW, f"{kid}.jpg")
    if os.path.exists(out):
        return
    c = cv2.imread(os.path.join(PROC, "knee_crops_v00", f"{kid}.png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
    m = c.shape[0] // 5
    body = c[m:-m, m:-m]
    body = body[body > 0]
    lo, hi = np.percentile(body, [2, 98]) if body.size else (0, 1)
    t = np.clip((c - lo) / max(hi - lo, 1e-6), 0, 1)
    img = cv2.resize((t * 255).astype(np.uint8), (PREVIEW_PX, PREVIEW_PX), interpolation=cv2.INTER_AREA)
    cv2.imwrite(out, img, [cv2.IMWRITE_JPEG_QUALITY, 88])


def num(v, nd=None):
    if pd.isna(v):
        return None
    return round(float(v), nd) if nd is not None else int(v)


def main():
    os.makedirs(PREVIEW, exist_ok=True)
    os.makedirs(VIEWER, exist_ok=True)
    crops = pd.read_csv(os.path.join(PROC, "knee_crops_v00.csv"))
    ml = pd.read_csv(os.path.join(PROC, "knees_v00_ml.csv"))
    img = pd.read_csv(os.path.join(PROC, "images_v00.csv"))
    with Pool(max(os.cpu_count() - 3, 1)) as p:
        p.map(make_preview, crops.knee_id.tolist(), chunksize=32)

    d = crops.merge(ml, on=["knee_id", "src_subject_id", "side", "knee"], how="left", suffixes=("", "_ml"))
    d = d.merge(img[["src_subject_id", "manufacturer", "modality"]], on="src_subject_id", how="left")
    rows = []
    for r in d.itertuples():
        rows.append({
            "id": r.knee_id, "s": int(r.src_subject_id), "k": r.knee, "acc": str(r.accession_number),
            "kl": num(r.xrkl), "jm": num(r.xrjsm), "jl": num(r.xrjsl),
            "ofm": num(r.xrosfm), "ofl": num(r.xrosfl), "otm": num(r.xrostm), "otl": num(r.xrostl),
            "mjsw": num(r.mcmjsw, 2), "fta": num(r.ftangle, 1),
            "age": num(r.age_at_image), "sex": r.sex if isinstance(r.sex, str) else None,
            "bmi": num(r.bmi, 1), "wp": num(r.womac_pain, 1), "kp": num(r.koos_pain, 1),
            "split": r.split if isinstance(r.split, str) else None,
            "rev": r.crop_review, "use": bool(r.crop_usable),
            "flags": r.auto_flags if isinstance(r.auto_flags, str) else "",
            "mf": (r.manufacturer if isinstance(r.manufacturer, str) else "(boş)") + " / " + str(r.modality),
            "sp": num(r.native_spacing_mm, 3), "med": "sağında" if r.medial_side_in_crop == "right" else "solunda",
        })
    with open(os.path.join(VIEWER, "data.js"), "w") as f:
        f.write("const KNEES = " + json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + ";\n")
    with open(os.path.join(VIEWER, "index.html"), "w") as f:
        f.write(HTML)
    print(f"viewer: {len(rows)} knees -> {os.path.relpath(os.path.join(VIEWER, 'index.html'), ROOT)}")


HTML = r"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Diz kırpıntıları</title>
<style>
:root{--bg:#f7f7f5;--card:#fff;--text:#1d1d1b;--muted:#6b6a65;--line:#e2e1dc;--accent:#185fa5;--bad:#a32d2d;--badbg:#fcebeb;--chip:#eeede8}
@media (prefers-color-scheme:dark){:root{--bg:#1b1b1a;--card:#252524;--text:#ecebe6;--muted:#a09f99;--line:#3a3a38;--accent:#85b7eb;--bad:#f09595;--badbg:#3d2020;--chip:#323230}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
header{padding:16px 20px 8px}
h1{font-size:20px;font-weight:600;margin:0 0 4px}
.sub{color:var(--muted);font-size:13px}
.bar{display:flex;flex-wrap:wrap;gap:10px;align-items:end;padding:8px 20px 12px;position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);z-index:2}
label{display:flex;flex-direction:column;font-size:12px;color:var(--muted);gap:3px}
select,input{font:inherit;padding:5px 8px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--text)}
input{width:120px}
.count{margin-left:auto;font-size:13px;color:var(--muted)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px;padding:16px 20px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden;cursor:pointer}
.card.bad{border-color:var(--bad);background:var(--badbg)}
.card img{width:100%;aspect-ratio:1;display:block;background:#000}
.meta{padding:8px 10px}
.id{font-weight:600;font-size:13px}
.chips{display:flex;flex-wrap:wrap;gap:4px;margin-top:4px}
.chip{background:var(--chip);border-radius:5px;padding:1px 6px;font-size:12px}
.chip.kl{background:var(--accent);color:var(--card);font-weight:600}
.chip.bad{background:var(--bad);color:var(--card)}
.pager{display:flex;gap:8px;justify-content:center;align-items:center;padding:4px 20px 24px}
button{font:inherit;padding:6px 14px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--text);cursor:pointer}
button:disabled{opacity:.4;cursor:default}
.modal{display:none;position:fixed;inset:0;background:rgba(0,0,0,.6);z-index:5;align-items:center;justify-content:center;padding:16px}
.modal.open{display:flex}
.box{background:var(--card);border-radius:12px;max-width:980px;width:100%;max-height:100%;overflow:auto;display:flex;flex-wrap:wrap}
.box img{width:min(640px,100%);display:block;background:#000}
.info{padding:16px 18px;flex:1;min-width:260px}
.info table{border-collapse:collapse;width:100%;font-size:13px}
.info td{padding:4px 0;border-bottom:1px solid var(--line)}
.info td:first-child{color:var(--muted);padding-right:12px}
.note{font-size:12px;color:var(--muted);margin-top:10px}
footer{padding:0 20px 24px;color:var(--muted);font-size:12px}
</style>
</head>
<body>
<header>
<h1>OAI baseline diz kırpıntıları</h1>
<div class="sub">Her kart bir diz: 140 × 140 mm, eklem merkezde. Notlar OAI okumalarından (KL: proje 15/37, JSW: proje 16). Karta tıklayınca büyür.</div>
</header>
<div class="bar">
<label>KL<select id="f-kl"><option value="">Tümü</option><option>0</option><option>1</option><option>2</option><option>3</option><option>4</option><option value="na">Not yok</option></select></label>
<label>Medial JSN<select id="f-jm"><option value="">Tümü</option><option>0</option><option>1</option><option>2</option><option>3</option></select></label>
<label>Diz<select id="f-k"><option value="">Tümü</option><option value="R">Sağ</option><option value="L">Sol</option></select></label>
<label>Bölüm<select id="f-split"><option value="">Tümü</option><option value="train">Eğitim</option><option value="val">Doğrulama</option><option value="test">Test</option></select></label>
<label>Kırpma<select id="f-rev"><option value="">Tümü</option><option value="use">Kullanılabilir</option><option value="wrong">Hatalı</option><option value="flag">Otomatik işaretli</option></select></label>
<label>Sırala<select id="f-sort"><option value="id">Hasta kimliği</option><option value="kl">KL (artan)</option><option value="mjsw">mJSW (artan)</option></select></label>
<label>Hasta kimliği<input id="f-q" placeholder="ör. 9XXXXXX"></label>
<div class="count" id="count"></div>
</div>
<div class="grid" id="grid"></div>
<div class="pager"><button id="prev">Önceki</button><span id="page"></span><button id="next">Sonraki</button></div>
<footer>Yerel sayfa. Veriler NIH NDA OAI kullanım koşullarına tabidir; paylaşmayın veya internete yüklemeyin.</footer>
<div class="modal" id="modal"><div class="box"><img id="m-img" alt=""><div class="info"><table id="m-tab"></table><div class="note" id="m-note"></div><p><button id="m-close">Kapat</button></p></div></div></div>
<script src="data.js"></script>
<script>
const PER = 48; let page = 0, list = [];
const $ = id => document.getElementById(id);
const fmt = (v, u = "") => v === null || v === undefined ? "—" : v + u;
function apply() {
  const kl = $("f-kl").value, jm = $("f-jm").value, k = $("f-k").value, sp = $("f-split").value,
        rv = $("f-rev").value, q = $("f-q").value.trim(), so = $("f-sort").value;
  list = KNEES.filter(d =>
    (kl === "" || (kl === "na" ? d.kl === null : d.kl === +kl)) &&
    (jm === "" || d.jm === +jm) && (k === "" || d.k === k) && (sp === "" || d.split === sp) &&
    (rv === "" || (rv === "use" ? d.use : rv === "wrong" ? !d.use : d.flags !== "")) &&
    (q === "" || String(d.s).startsWith(q)));
  const key = so === "id" ? d => d.id : so === "kl" ? d => (d.kl ?? 9) : d => (d.mjsw ?? 99);
  list.sort((a, b) => { const x = key(a), y = key(b); return x < y ? -1 : x > y ? 1 : a.id < b.id ? -1 : 1; });
  page = 0; render();
}
function card(d) {
  const c = document.createElement("div");
  c.className = "card" + (d.use ? "" : " bad");
  c.innerHTML = `<img loading="lazy" src="../knee_crops_v00_thumbs/${d.id}.jpg" alt="">
  <div class="meta"><div class="id">${d.s} · ${d.k === "R" ? "sağ diz" : "sol diz"}</div>
  <div class="chips"><span class="chip kl">KL ${fmt(d.kl)}</span><span class="chip">JSN m${fmt(d.jm)} l${fmt(d.jl)}</span>
  <span class="chip">mJSW ${fmt(d.mjsw, " mm")}</span>${d.use ? "" : '<span class="chip bad">kırpma hatalı</span>'}</div></div>`;
  c.onclick = () => open(d);
  return c;
}
function render() {
  const g = $("grid"); g.innerHTML = "";
  list.slice(page * PER, page * PER + PER).forEach(d => g.appendChild(card(d)));
  const pages = Math.max(1, Math.ceil(list.length / PER));
  $("count").textContent = `${list.length} diz`;
  $("page").textContent = `Sayfa ${page + 1} / ${pages}`;
  $("prev").disabled = page === 0; $("next").disabled = page >= pages - 1;
}
function open(d) {
  $("m-img").src = `../knee_crops_v00_preview/${d.id}.jpg`;
  const rows = [["Hasta (OAI ID)", d.s], ["Diz", d.k === "R" ? "Sağ" : "Sol"], ["Görüntü barkodu", d.acc],
    ["KL", fmt(d.kl)], ["JSN medial / lateral (OARSI 0–3)", `${fmt(d.jm)} / ${fmt(d.jl)}`],
    ["Osteofit femur m/l, tibia m/l", `${fmt(d.ofm)}/${fmt(d.ofl)}, ${fmt(d.otm)}/${fmt(d.otl)}`],
    ["Medial minimum JSW", fmt(d.mjsw, " mm")], ["Femorotibial açı", fmt(d.fta, "°")],
    ["Yaş / cinsiyet", `${fmt(d.age)} / ${fmt(d.sex)}`], ["BMI", fmt(d.bmi)],
    ["WOMAC ağrı (0–20)", fmt(d.wp)], ["KOOS ağrı (0–100)", fmt(d.kp)], ["Bölüm", fmt(d.split)],
    ["Cihaz", d.mf], ["Orijinal piksel aralığı", fmt(d.sp, " mm")],
    ["Kırpma kontrolü", d.rev === "ok" ? "gözle doğru" : d.rev === "wrong" ? "gözle hatalı" : "gözle incelenmedi"],
    ["Otomatik işaretler", d.flags || "—"]];
  $("m-tab").innerHTML = rows.map(r => `<tr><td>${r[0]}</td><td>${r[1]}</td></tr>`).join("");
  $("m-note").textContent = `Medial (iç) taraf görüntünün ${d.med}.`;
  $("modal").classList.add("open");
}
["f-kl","f-jm","f-k","f-split","f-rev","f-sort"].forEach(id => $(id).onchange = apply);
$("f-q").oninput = apply;
$("prev").onclick = () => { page--; render(); window.scrollTo(0, 0); };
$("next").onclick = () => { page++; render(); window.scrollTo(0, 0); };
$("m-close").onclick = () => $("modal").classList.remove("open");
$("modal").onclick = e => { if (e.target.id === "modal") $("modal").classList.remove("open"); };
document.addEventListener("keydown", e => { if (e.key === "Escape") $("modal").classList.remove("open"); });
apply();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
