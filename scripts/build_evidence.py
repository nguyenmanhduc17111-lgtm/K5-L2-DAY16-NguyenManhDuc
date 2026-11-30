"""Kiểm mù top-K của 2 cách, gộp kết quả kiểm, ghi evidence/selected.csv + data_manifest.csv và tính precision@K.

Cách dùng (chạy từ thư mục gốc repo, chỉ cần Python 3, không cần thư viện ngoài):
  1) python scripts/build_evidence.py init
       -> evidence/review.csv           : mỗi ảnh duy nhất một dòng (có cột appears_in, KHÔNG đưa cho người kiểm)
       -> evidence/review_blind.html    : trang kiểm mù — ảnh trộn ngẫu nhiên, ẩn tên phương pháp, thứ hạng, caption
  2) Người kiểm A và B mở review_blind.html bằng trình duyệt (cần Internet để tải ảnh từ COCO),
     tự chấm Đúng/Sai theo quy tắc ở đầu trang, KHÔNG bàn nhau, bấm "Tải CSV" -> review_A.csv, review_B.csv.
     Chép hai file vào evidence/.
  3) python scripts/build_evidence.py merge evidence/review_A.csv evidence/review_B.csv
       -> ghi kết quả vào evidence/review.csv; ảnh hai người chấm khác nhau để trống, note = "BẤT ĐỒNG ..."
     Người phân xử (TV5) điền verified = true/false cho các dòng bất đồng trong evidence/review.csv.
  4) python scripts/build_evidence.py finalize "Tên người kiểm quyền"
       -> evidence/selected.csv (đúng tiêu đề mẫu), data_manifest.csv (đủ giấy phép từng ảnh),
          in bảng precision@K, chênh lệch, số ảnh trùng, số bất đồng và các ca sai để chép vào README.
Ảnh có trong cả 2 danh sách dùng chung một kết quả kiểm (lấy từ review.csv).
"""
import csv
import datetime
import html
import json
import random
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # để in tiếng Việt trên console Windows

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "evidence"
TOPK = {"baseline": EV / "baseline_topk.csv", "proposed": EV / "proposed_topk.csv"}
# Thử thách bổ sung (+15): kiểm cùng lượt (kiểm mù chung), báo riêng trong evidence/bonus.csv
BONUS = {"clip_1_query": EV / "bonus_single_topk.csv", "labels_then_clip": EV / "bonus_hybrid_topk.csv"}
BONUS_CSV = EV / "bonus.csv"


def all_lists():
    d = dict(TOPK)
    d.update({m: p for m, p in BONUS.items() if p.exists()})
    return d
REVIEW = EV / "review.csv"
BLIND = EV / "review_blind.html"
AGREE = EV / "agreement.json"
SELECTED = EV / "selected.csv"
MANIFEST = ROOT / "data_manifest.csv"
SUBMISSION = ROOT / "submission.json"
INSTANCES = ROOT / "data" / "coco" / "annotations" / "instances_val2017.json"
LICFILE = EV / "image_licenses.json"   # giấy phép 38 ảnh, xuất từ Colab (nhẹ hơn instances_val2017.json)
REVIEW_HDR = ["sample_id", "coco_image_id", "image_url", "appears_in", "verified", "note"]
BLIND_SEED = 0


def read(p):
    with open(p, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def url_of(iid):
    return f"http://images.cocodataset.org/val2017/{int(iid):012d}.jpg"


def write_review(rows):
    with open(REVIEW, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=REVIEW_HDR)
        w.writeheader()
        w.writerows(rows)


def rule_text():
    try:
        return json.load(open(SUBMISSION, encoding="utf-8"))["protocol"]["verification_rule"]
    except Exception:
        return "(Xem verification_rule trong submission.json)"


def init():
    seen = {}
    for m, p in all_lists().items():
        for r in read(p):
            s = seen.setdefault(r["sample_id"], {"coco_image_id": r["coco_image_id"], "in": []})
            s["in"].append(f"{m}#{r['rank']}")
    old = {r["sample_id"]: r for r in read(REVIEW)} if REVIEW.exists() else {}
    rows = []
    for sid, s in seen.items():
        o = old.get(sid, {})
        rows.append({"sample_id": sid, "coco_image_id": s["coco_image_id"], "image_url": url_of(s["coco_image_id"]),
                     "appears_in": " ".join(s["in"]), "verified": o.get("verified", ""), "note": o.get("note", "")})
    write_review(rows)

    blind = [r["sample_id"] for r in rows]
    random.Random(BLIND_SEED).shuffle(blind)
    url = {r["sample_id"]: r["image_url"] for r in rows}
    cards = "\n".join(
        f'<div class="c" data-id="{s}"><img src="{url[s]}" loading="lazy"><b>{s}</b>'
        f'<label><input type="radio" name="{s}" value="true"> Đúng</label>'
        f'<label><input type="radio" name="{s}" value="false"> Sai</label>'
        f'<input class="n" placeholder="ghi chú (bắt buộc nếu Sai)"></div>' for s in blind)
    page = f"""<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><title>Kiểm mù — Đề B</title>
<style>body{{font-family:system-ui,sans-serif;margin:16px;background:#fafafa}}.r{{background:#fff;border:1px solid #ddd;padding:12px;max-width:1100px}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px;margin-top:12px}}
.c{{background:#fff;border:1px solid #ddd;padding:8px;display:flex;flex-direction:column;gap:4px}}
.c img{{width:100%;height:220px;object-fit:contain;background:#222;cursor:zoom-in}}.c.done{{border-color:#2a7}}.n{{width:100%}}
#bar{{position:sticky;top:0;background:#fafafa;padding:8px 0}}</style></head><body>
<h2>Kiểm mù — {len(blind)} ảnh (trộn, ẩn phương pháp và thứ hạng)</h2>
<div class="r"><b>Quy tắc xác minh:</b> {html.escape(rule_text())}</div>
<div id="bar">Người kiểm: <input id="who" placeholder="A hoặc B" size="4"> <button onclick="dl()">Tải CSV</button> <span id="cnt"></span></div>
<div class="g">{cards}</div>
<script>
const cs=[...document.querySelectorAll('.c')];
function upd(){{let d=0;cs.forEach(c=>{{const ok=c.querySelector('input:checked');c.classList.toggle('done',!!ok);if(ok)d++}});
document.getElementById('cnt').textContent=d+'/'+cs.length+' đã chấm';}}
document.addEventListener('change',upd);upd();
cs.forEach(c=>c.querySelector('img').onclick=e=>window.open(e.target.src));
function dl(){{const who=document.getElementById('who').value.trim()||'X';
let t='sample_id,verified,note\\n';cs.forEach(c=>{{const v=c.querySelector('input:checked');
const n=c.querySelector('.n').value.replace(/"/g,'""');t+=c.dataset.id+','+(v?v.value:'')+',"'+n+'"\\n'}});
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\\ufeff'+t],{{type:'text/csv'}}));
a.download='review_'+who+'.csv';a.click();}}
</script></body></html>"""
    BLIND.write_text(page, encoding="utf-8")
    print(f"Đã ghi {REVIEW} ({len(rows)} ảnh duy nhất) và {BLIND}.")
    print("Đưa review_blind.html cho 2 người kiểm; KHÔNG đưa review.csv (có cột appears_in lộ phương pháp).")


def norm(v):
    v = (v or "").strip().lower()
    return v if v in ("true", "false") else ""


def merge(path_a, path_b):
    a = {r["sample_id"]: r for r in read(path_a)}
    b = {r["sample_id"]: r for r in read(path_b)}
    rows = read(REVIEW)
    agree = disagree = incomplete = 0
    for r in rows:
        ra, rb = a.get(r["sample_id"], {}), b.get(r["sample_id"], {})
        va, vb = norm(ra.get("verified")), norm(rb.get("verified"))
        na, nb = (ra.get("note") or "").strip(), (rb.get("note") or "").strip()
        if not va or not vb:
            incomplete += 1
            r["note"] = f"THIẾU: A={va or '?'} B={vb or '?'}"
        elif va == vb:
            agree += 1
            r["verified"] = va
            r["note"] = "; ".join(x for x in (na, nb) if x)
        else:
            disagree += 1
            r["verified"] = ""
            r["note"] = f"BẤT ĐỒNG A={va} ({na}) | B={vb} ({nb}) — người phân xử điền verified"
    write_review(rows)
    json.dump({"agree": agree, "disagree": disagree, "incomplete": incomplete, "total": len(rows)},
              open(AGREE, "w", encoding="utf-8"))
    print(f"Đồng ý: {agree} | Bất đồng: {disagree} | Thiếu: {incomplete} | Tổng: {len(rows)}")
    if agree + disagree:
        print(f"Tỷ lệ đồng ý giữa 2 người kiểm: {agree}/{agree + disagree}")
    print("Người phân xử điền verified cho các dòng BẤT ĐỒNG trong evidence/review.csv, rồi chạy finalize.")


def finalize(checker=""):
    rev = {r["sample_id"]: r for r in read(REVIEW)}
    rows, missing, lists = [], [], {}
    for m, p in TOPK.items():
        lists[m] = read(p)
        for r in lists[m]:
            v = norm(rev.get(r["sample_id"], {}).get("verified"))
            if not v:
                missing.append(f"{m}#{r['rank']} {r['sample_id']}")
                continue
            rows.append([m, r["rank"], r["sample_id"], v, "evidence/review.csv"])
    with open(SELECTED, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["method", "rank", "sample_id", "verified", "reference"])
        w.writerows(rows)

    # data_manifest.csv: viết lại đủ một dòng cho mỗi ảnh đã dùng trong bảng minh chứng
    lic, lic_url = {}, {}
    if INSTANCES.exists():
        inst = json.load(open(INSTANCES, encoding="utf-8"))
        L = {l["id"]: l for l in inst["licenses"]}
        for im in inst["images"]:
            l = L.get(im["license"], {})
            lic[im["id"]], lic_url[im["id"]] = l.get("name", ""), l.get("url", "")
    elif LICFILE.exists():
        for k, l in json.load(open(LICFILE, encoding="utf-8")).items():
            lic[int(k)], lic_url[int(k)] = l["name"], l["url"]
    else:
        print(f"CẢNH BÁO: không thấy {INSTANCES} hay {LICFILE}; giấy phép từng ảnh để 'review'.")
    with open(MANIFEST, encoding="utf-8-sig") as f:
        header = next(csv.reader(f))
    today = datetime.date.today().isoformat()
    with open(MANIFEST, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        for sid, r in rev.items():
            iid = int(r["coco_image_id"])
            ln = lic.get(iid, "")
            w.writerow({
                "sample_id": sid, "source_name": "COCO 2017", "source_url": url_of(iid),
                "source_version": "val2017", "source_item_id": f"{iid:012d}.jpg", "access_date": today,
                "license_ref": (f"image: {ln} ({lic_url.get(iid, '')}); annotations: CC BY 4.0; COCO Terms of Use + Flickr Terms"
                                if ln else "image: Flickr (chưa rõ); annotations: CC BY 4.0"),
                "rights_status": "allowed" if ln else "review",
                "approved_use": "lab-noncommercial", "rights_checked_on": today,
                "rights_checked_by": checker or "unknown", "share_allowed": "no",
                "transformations": "resize+center-crop 224px trong bộ nhớ cho CLIP; file gốc không đổi, không phân phối lại",
                "checksum": "", "role": "pool", "group_id": "unknown",
            })

    k = {m: len(lists[m]) for m in lists}
    tp = {m: sum(r[3] == "true" for r in rows if r[0] == m) for m in lists}
    done = {m: sum(1 for r in rows if r[0] == m) for m in lists}
    print("\n| Cách | Đúng / K | precision@K | Đã kiểm |\n| --- | --- | --- | --- |")
    try:
        proto = json.load(open(SUBMISSION, encoding="utf-8"))["protocol"]
        names = {"baseline": "Đối chứng: " + proto["baseline"]["name"], "proposed": "Đề xuất: " + proto["proposed"]["name"]}
    except Exception:
        names = {}
    for m in lists:
        print(f"| {names.get(m, m)} | {tp[m]}/{k[m]} | {tp[m] / k[m]:.0%} | {done[m]}/{k[m]} |")
    if k["baseline"] == k["proposed"]:
        K = k["baseline"]
        d = (tp["proposed"] - tp["baseline"]) / K * 100
        ratio = f" (gấp {tp['proposed'] / tp['baseline']:.2f} lần)" if tp["baseline"] else \
            " (đối chứng = 0 nên chỉ báo chênh lệch tuyệt đối)"
        print(f"\nChênh lệch: {d:+.0f} điểm phần trăm{ratio}")
    both = {r["sample_id"] for r in lists["baseline"]} & {r["sample_id"] for r in lists["proposed"]}
    print(f"Ảnh khác nhau đã kiểm: {len(rev)}; trùng giữa 2 cách: {len(both)}; "
          "nhóm cảnh: chưa xác định (COCO không có mã cảnh) — đếm mỗi ảnh là 1 đơn vị.")
    if AGREE.exists():
        a = json.load(open(AGREE, encoding="utf-8"))
        print(f"Đồng ý giữa 2 người kiểm trước phân xử: {a['agree']}/{a['agree'] + a['disagree']}")
    print("\nCa sai (để chọn ví dụ cho mục Phân tích lỗi):")
    for m in lists:
        for r in lists[m]:
            rv = rev.get(r["sample_id"], {})
            if norm(rv.get("verified")) == "false":
                print(f"  {m} hạng {r['rank']} — {r['sample_id']} — {url_of(r['coco_image_id'])} — {rv.get('note', '')}")
    bonus_rows = []
    for m, p in BONUS.items():
        if not p.exists():
            continue
        lst = read(p)
        for r in lst:
            v = norm(rev.get(r["sample_id"], {}).get("verified"))
            bonus_rows.append([m, r["rank"], r["sample_id"], v or "", "evidence/review.csv"])
        ok = sum(norm(rev.get(r["sample_id"], {}).get("verified")) == "true" for r in lst)
        print(f"Thử thách bổ sung — {m}: {ok}/{len(lst)} = {ok / len(lst):.0%}")
    if bonus_rows:
        with open(BONUS_CSV, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["method", "rank", "sample_id", "verified", "reference"])
            w.writerows(bonus_rows)
        print(f"Đã ghi {BONUS_CSV}")
    print(f"\nĐã ghi {SELECTED} ({len(rows)} dòng) và {MANIFEST} ({len(rev)} ảnh).")
    if missing:
        print("CHƯA KIỂM:", ", ".join(missing))
        print("=> Đặt status = \"partial\" trong submission.json nếu nộp khi chưa kiểm đủ.")
    else:
        print("=> Đã kiểm đủ: đổi status = \"completed\" trong submission.json và điền group_id.")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "init"
    if cmd == "init":
        init()
    elif cmd == "merge":
        merge(sys.argv[2], sys.argv[3])
    elif cmd == "finalize":
        finalize(sys.argv[2] if len(sys.argv) > 2 else "")
    else:
        sys.exit(__doc__)
