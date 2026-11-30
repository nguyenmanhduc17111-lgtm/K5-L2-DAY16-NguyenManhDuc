"""Tạo trang HTML để kiểm thủ công: xem ảnh dạng lưới, tick Đúng/Sai, xuất review.csv.

Cách dùng (từ thư mục gốc repo):
  python scripts/make_review_html.py                  # vòng hiện tại -> evidence/review.html
  python scripts/make_review_html.py evidence/round1  # vòng 1        -> evidence/round1/review.html
Mở file .html bằng trình duyệt (cần Internet để tải ảnh từ cocodataset.org).
"""
import csv
import html
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "evidence")
SUB = ROOT / "submission.json"


def read(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


review = read(EV / "review.csv")
extra = {}
for m in ("baseline", "proposed"):
    for r in read(EV / f"{m}_topk.csv"):
        e = extra.setdefault(r["sample_id"], {})
        e[m] = int(r["rank"])
        if r.get("caption_example"):
            e["caption"] = r["caption_example"].strip()
        if r.get("clip_score"):
            e["clip"] = r["clip_score"]

items = []
for r in review:
    e = extra.get(r["sample_id"], {})
    items.append({
        "sample_id": r["sample_id"], "coco_image_id": r["coco_image_id"], "image_url": r["image_url"],
        "appears_in": r["appears_in"], "verified": r.get("verified", "").strip().lower(), "note": r.get("note", ""),
        "baseline": e.get("baseline"), "proposed": e.get("proposed"), "caption": e.get("caption", ""), "clip": e.get("clip"),
    })
items.sort(key=lambda x: (x["proposed"] or 99, x["baseline"] or 99))

rule = ""
if SUB.exists():
    try:
        p = json.load(open(SUB, encoding="utf-8")).get("protocol", {})
        rule = " — ".join(x for x in (p.get("scenario", ""), p.get("verification_rule", "")) if x)
    except Exception:
        pass
rule = rule or "Đúng khi thấy rõ MỘT chiếc xe máy có 2 người đang ngồi trên xe (người lái + người ngồi sau)."

page = """<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kiểm ảnh thủ công</title>
<style>
:root{--bg:#f6f7f9;--card:#fff;--ink:#1b1f24;--mute:#5f6b7a;--line:#dde2e8;--ok:#1f8a4c;--okbg:#e4f5ea;--no:#c0392b;--nobg:#fbe7e4;--acc:#2f5bd3}
@media (prefers-color-scheme:dark){:root{--bg:#14171b;--card:#1d2127;--ink:#e8ebef;--mute:#9aa5b1;--line:#323840;--okbg:#173524;--nobg:#3a1d1a;--acc:#7ea0ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,Segoe UI,Roboto,sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--line);padding:12px 16px;display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center}
h1{font-size:17px;margin:0}.rule{flex-basis:100%;color:var(--mute);margin:0}
.stats{display:flex;gap:12px;flex-wrap:wrap;font-variant-numeric:tabular-nums}.stats b{color:var(--ink)}.stats span{color:var(--mute)}
.sp{flex:1}button,select{font:inherit;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:8px;padding:6px 12px;cursor:pointer}
button.pri{background:var(--acc);border-color:var(--acc);color:#fff;font-weight:600}
main{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px;padding:16px;max-width:1500px;margin:auto}
.card{background:var(--card);border:2px solid var(--line);border-radius:12px;overflow:hidden;display:flex;flex-direction:column}
.card.true{border-color:var(--ok);background:var(--okbg)}.card.false{border-color:var(--no);background:var(--nobg)}
.img{background:#0003;aspect-ratio:4/3;display:flex;align-items:center;justify-content:center;cursor:zoom-in}
.img img{width:100%;height:100%;object-fit:contain}
.body{padding:10px 12px;display:flex;flex-direction:column;gap:8px}
.meta{display:flex;gap:6px;flex-wrap:wrap;align-items:center}.id{font-weight:600;margin-right:auto}
.tag{font-size:12px;border-radius:99px;padding:2px 8px;border:1px solid var(--line);color:var(--mute)}
.tag.b{border-color:#c98a00;color:#c98a00}.tag.p{border-color:var(--acc);color:var(--acc)}
.cap{color:var(--mute);font-style:italic;margin:0}
.btns{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.btns button{padding:8px}.btns .y.on{background:var(--ok);border-color:var(--ok);color:#fff}.btns .n.on{background:var(--no);border-color:var(--no);color:#fff}
input.note{width:100%;font:inherit;padding:6px 8px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink)}
#zoom{position:fixed;inset:0;background:#000d;display:none;align-items:center;justify-content:center;z-index:9;cursor:zoom-out}#zoom img{max-width:96vw;max-height:94vh}
</style></head><body>
<header>
 <h1>Kiểm ảnh thủ công — Đề B</h1>
 <div class="stats" id="stats"></div><div class="sp"></div>
 <select id="filter"><option value="all">Tất cả</option><option value="todo">Chưa kiểm</option><option value="baseline">Chỉ baseline</option><option value="proposed">Chỉ proposed</option></select>
 <button class="pri" id="export">Xuất review.csv</button>
 <p class="rule"><b>Quy tắc:</b> __RULE__ &nbsp;·&nbsp; Phím tắt: rê chuột lên ảnh rồi bấm <b>Đ</b>/<b>1</b> = Đúng, <b>S</b>/<b>2</b> = Sai.</p>
</header>
<main id="grid"></main><div id="zoom"><img alt=""></div>
<script>
const ITEMS = __DATA__;
const KEY = "review:" + location.pathname;
let saved = {}; try { saved = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) {}
for (const it of ITEMS) { const s = saved[it.sample_id]; if (s) { it.verified = s.verified ?? it.verified; it.note = s.note ?? it.note; } }
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(Object.fromEntries(ITEMS.map(i => [i.sample_id, {verified: i.verified, note: i.note}])))); } catch (e) {} };
const grid = document.getElementById("grid"), esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
let hover = null;
function stats() {
  const p = m => { const L = ITEMS.filter(i => i[m]); const t = L.filter(i => i.verified === "true").length; const d = L.filter(i => i.verified).length; return `<span>${m}:</span> <b>${t}/${L.length}</b> <span>(đã kiểm ${d})</span>`; };
  const done = ITEMS.filter(i => i.verified).length;
  document.getElementById("stats").innerHTML = `<span>Đã kiểm</span> <b>${done}/${ITEMS.length}</b> · ${p("baseline")} · ${p("proposed")}`;
}
function setV(it, v, card) { it.verified = it.verified === v ? "" : v; card.className = "card " + it.verified; card.querySelector(".y").classList.toggle("on", it.verified === "true"); card.querySelector(".n").classList.toggle("on", it.verified === "false"); save(); stats(); }
function render() {
  const f = document.getElementById("filter").value; grid.innerHTML = "";
  for (const it of ITEMS) {
    if (f === "todo" && it.verified) continue; if ((f === "baseline" || f === "proposed") && !it[f]) continue;
    const c = document.createElement("div"); c.className = "card " + it.verified;
    c.innerHTML = `<div class="img"><img loading="lazy" src="${esc(it.image_url)}" alt="${esc(it.sample_id)}"></div>
      <div class="body"><div class="meta"><span class="id">${esc(it.sample_id)}</span>
      ${it.baseline ? `<span class="tag b">baseline #${it.baseline}</span>` : ""}${it.proposed ? `<span class="tag p">proposed #${it.proposed}</span>` : ""}
      ${it.clip ? `<span class="tag">clip ${esc(it.clip)}</span>` : ""}</div>
      ${it.caption ? `<p class="cap">“${esc(it.caption)}”</p>` : ""}
      <div class="btns"><button class="y ${it.verified === "true" ? "on" : ""}">✓ Đúng</button><button class="n ${it.verified === "false" ? "on" : ""}">✗ Sai</button></div>
      <input class="note" placeholder="Ghi chú / lý do sai" value="${esc(it.note)}"></div>`;
    c.querySelector(".y").onclick = () => setV(it, "true", c); c.querySelector(".n").onclick = () => setV(it, "false", c);
    c.querySelector(".note").oninput = e => { it.note = e.target.value; save(); };
    c.querySelector(".img").onclick = () => { const z = document.getElementById("zoom"); z.querySelector("img").src = it.image_url; z.style.display = "flex"; };
    c.onmouseenter = () => hover = [it, c]; c.onmouseleave = () => hover = null;
    grid.appendChild(c);
  }
  stats();
}
document.getElementById("zoom").onclick = e => e.currentTarget.style.display = "none";
document.getElementById("filter").onchange = render;
document.addEventListener("keydown", e => { if (!hover || e.target.tagName === "INPUT") return; const k = e.key.toLowerCase();
  if (k === "1" || k === "đ" || k === "d") setV(hover[0], "true", hover[1]); if (k === "2" || k === "s") setV(hover[0], "false", hover[1]); });
document.getElementById("export").onclick = () => {
  const miss = ITEMS.filter(i => !i.verified).length;
  if (miss && !confirm(`Còn ${miss} ảnh chưa kiểm. Vẫn xuất?`)) return;
  const q = v => /[",\\n]/.test(v) ? '"' + String(v).replace(/"/g, '""') + '"' : v;
  const rows = [["sample_id","coco_image_id","image_url","appears_in","verified","note"], ...ITEMS.map(i => [i.sample_id, i.coco_image_id, i.image_url, i.appears_in, i.verified, i.note || ""])];
  const blob = new Blob(["\\ufeff" + rows.map(r => r.map(x => q(String(x ?? ""))).join(",")).join("\\r\\n") + "\\r\\n"], {type: "text/csv;charset=utf-8"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "review.csv"; a.click();
};
render();
</script></body></html>
"""
out = EV / "review.html"
out.write_text(page.replace("__RULE__", html.escape(rule)).replace("__DATA__", json.dumps(items, ensure_ascii=False)), encoding="utf-8")
print(f"Đã tạo {out} ({len(items)} ảnh). Mở bằng trình duyệt.")
