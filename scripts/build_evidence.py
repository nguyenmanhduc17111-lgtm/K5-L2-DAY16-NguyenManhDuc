"""Gộp top-K của 2 cách thành evidence/selected.csv, thêm dòng cho data_manifest.csv và tính precision@K.

Cách dùng (chạy từ thư mục gốc repo):
  1) python scripts/build_evidence.py init
       -> tạo evidence/review.csv: mỗi ảnh duy nhất một dòng, cột verified để trống.
  2) TV5 xem từng ảnh (cột image_url), điền verified = true/false và ghi chú vào evidence/review.csv.
  3) python scripts/build_evidence.py finalize
       -> ghi evidence/selected.csv (đúng tiêu đề mẫu), thêm dòng còn thiếu vào data_manifest.csv,
          in precision@K của từng cách.
Ảnh có trong cả 2 danh sách dùng chung một kết quả kiểm (lấy từ review.csv).
"""
import csv
import datetime
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # để in tiếng Việt trên console Windows

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "evidence"
TOPK = {"baseline": EV / "baseline_topk.csv", "proposed": EV / "proposed_topk.csv"}
REVIEW = EV / "review.csv"
SELECTED = EV / "selected.csv"
MANIFEST = ROOT / "data_manifest.csv"
INSTANCES = ROOT / "data" / "coco" / "annotations" / "instances_val2017.json"


def read(p):
    with open(p, encoding="utf-8-sig") as f:  # -sig: đọc được cả CSV có BOM (Excel, review.html)
        return list(csv.DictReader(f))


def init():
    seen = {}
    for m, p in TOPK.items():
        for r in read(p):
            s = seen.setdefault(r["sample_id"], {"coco_image_id": r["coco_image_id"], "in": []})
            s["in"].append(f"{m}#{r['rank']}")
    old = {r["sample_id"]: r for r in read(REVIEW)} if REVIEW.exists() else {}
    with open(REVIEW, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sample_id", "coco_image_id", "image_url", "appears_in", "verified", "note"])
        for sid, s in seen.items():
            o = old.get(sid, {})
            url = f"http://images.cocodataset.org/val2017/{int(s['coco_image_id']):012d}.jpg"
            w.writerow([sid, s["coco_image_id"], url, " ".join(s["in"]), o.get("verified", ""), o.get("note", "")])
    print(f"Đã ghi {REVIEW} ({len(seen)} ảnh duy nhất). Điền cột verified rồi chạy finalize.")


def finalize():
    rev = {r["sample_id"]: r for r in read(REVIEW)}
    rows, missing = [], []
    for m, p in TOPK.items():
        for r in read(p):
            v = rev.get(r["sample_id"], {}).get("verified", "").strip().lower()
            if v not in ("true", "false"):
                missing.append(f"{m}#{r['rank']} {r['sample_id']}")
                continue
            rows.append([m, r["rank"], r["sample_id"], v, "evidence/review.csv"])
    with open(SELECTED, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["method", "rank", "sample_id", "verified", "reference"])
        w.writerows(rows)

    # data_manifest.csv: thêm dòng cho mẫu chưa có
    lic = {}
    if INSTANCES.exists():
        inst = json.load(open(INSTANCES, encoding="utf-8"))
        names = {l["id"]: l["name"] for l in inst["licenses"]}
        lic = {im["id"]: names.get(im["license"], "") for im in inst["images"]}
    with open(MANIFEST, encoding="utf-8") as f:
        header = next(csv.reader(f))
    have = {r["sample_id"] for r in read(MANIFEST)}
    today = datetime.date.today().isoformat()
    added = 0
    with open(MANIFEST, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        for sid, r in rev.items():
            if sid in have:
                continue
            iid = int(r["coco_image_id"])
            ln = lic.get(iid, "")
            w.writerow({
                "sample_id": sid, "source_name": "COCO", "source_url": "https://cocodataset.org",
                "source_version": "val2017", "source_item_id": f"{iid:012d}.jpg", "access_date": today,
                "license_ref": f"Annotations CC BY 4.0; image: {ln}" if ln else "Annotations CC BY 4.0; image: Flickr (xem lai)",
                "rights_status": "review", "approved_use": "lab", "rights_checked_on": today,
                "rights_checked_by": "", "share_allowed": "review", "transformations": "none",
                "checksum": "", "role": "pool", "group_id": "unknown",
            })
            added += 1

    for m in TOPK:
        k = len(read(TOPK[m]))
        mr = [r for r in rows if r[0] == m]
        tp = sum(r[3] == "true" for r in mr)
        print(f"{m}: precision@{k} = {tp}/{k} = {tp / k:.0%}  (đã kiểm {len(mr)}/{k})")
    print(f"Đã ghi {SELECTED} ({len(rows)} dòng); thêm {added} dòng vào data_manifest.csv")
    if missing:
        print("CHƯA KIỂM:", ", ".join(missing))
    print("Nhớ: TV2 xem lại rights_status / share_allowed / rights_checked_by trong data_manifest.csv.")


if __name__ == "__main__":
    {"init": init, "finalize": finalize}[sys.argv[1] if len(sys.argv) > 1 else "init"]()
