"""Compare with the answer key.   python 5_score.py --set dev [--reads dev_fake]"""
import argparse, json, pathlib
from common import check_row, clean_batch, load_failed, month_year
ap = argparse.ArgumentParser(); ap.add_argument("--set", default="dev"); ap.add_argument("--reads"); ap.add_argument("--list", default="data/failed_batches.csv"); a = ap.parse_args()
failed = load_failed(a.list if pathlib.Path(a.list).exists() else "data/sample_failed_batches.csv")
key = json.loads((pathlib.Path("bills") / a.set / "answers.json").read_text(encoding="utf-8")); base = {r["key"] for r in failed}
for tag in ("clean", "dirty"):
    c = dict(pages=0, rows=0, batch=0, expiry=0, bad=0, stop=0, check=0, missed=0, plain=0, false_stop=0, good_check=0, good=0, lost=0); miss = []
    for page, truth in key.items():
        f = pathlib.Path("reads") / (a.reads or a.set) / (pathlib.Path(page).stem + ".json")
        if tag not in page or not f.exists(): continue
        c["pages"] += 1; got = {str(r.get("sr")).strip(". "): r for r in json.loads(f.read_text(encoding="utf-8"))["rows"]}
        for t in truth:
            c["rows"] += 1; r = got.get(str(t["sr"])); s = check_row(r, failed)[0] if r else "LOST"; r = r or {}
            right = clean_batch(r.get("batch")) == t["batch"]
            c["batch"] += right; c["expiry"] += month_year(r.get("expiry")) == month_year(t["expiry"]); c["lost"] += s == "LOST"
            if t["failed"]:
                c["bad"] += 1; c["plain"] += clean_batch(r.get("batch")) in base
                if s == "STOP": c["stop"] += 1
                elif s in ("CHECK", "UNREAD", "LOST"): c["check"] += 1
                else: c["missed"] += 1; miss.append(f"{page} row {t['sr']}: printed {t['batch']}, read {r.get('batch')}")
            else: c["good"] += 1; c["false_stop"] += s == "STOP"; c["good_check"] += s in ("CHECK", "UNREAD", "LOST")
    if not c["pages"]: continue
    p = lambda x, y: f"{x}/{y} ({100*x/y:.1f}%)" if y else "none"
    print(f"\n{tag.upper()}: {c['pages']} pages, {c['rows']} rows\n  Batch number read exactly      {p(c['batch'], c['rows'])}\n  Expiry read exactly            {p(c['expiry'], c['rows'])}"
          f"\n  Failed batches caught          {p(c['stop']+c['check'], c['bad'])}   = {c['stop']} stop + {c['check']} sent to a person"
          f"\n  Failed batches silently missed {p(c['missed'], c['bad'])}   <- this must be 0\n  Baseline: exact lookup catches {p(c['plain'], c['bad'])}"
          f"\n  Good rows wrongly stopped      {p(c['false_stop'], c['good'])}\n  Good rows sent to a person     {p(c['good_check'], c['good'])}\n  Rows Patram skipped            {c['lost']}")
    for m in miss: print("   MISSED", m)
