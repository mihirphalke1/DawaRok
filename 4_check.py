"""Check saved reads against the failed list and print what needs action.
  python 4_check.py --reads dev"""
import argparse, json, pathlib
from common import check_row, load_failed
ap = argparse.ArgumentParser(); ap.add_argument("--reads", default="dev"); ap.add_argument("--list", default="data/failed_batches.csv"); a = ap.parse_args()
failed = load_failed(a.list if pathlib.Path(a.list).exists() else "data/sample_failed_batches.csv"); n = {}
for f in sorted((pathlib.Path("reads") / a.reads).glob("*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    if not d["complete"]: print(f"{d['page']}: READ INCOMPLETE. Look at this page by hand.")
    for r in d["rows"]:
        s, why, m = check_row(r, failed); n[s] = n.get(s, 0) + 1
        if s != "NOT_LISTED":
            print(f"{s:7} {d['page']} row {r.get('sr')}: {r.get('product')} | batch {r.get('batch')} | {why}" + (f" | {m['month']}: {m['reason'][:70]}" if m else ""))
print("\nTotals:", n)
