"""Fill an EMPTY store with synthetic bills and ward issues, checked only against the failed list up to August 2026.
Loading a newer list in Recall then finds batches that were bought and issued before the government listed them.
  python -m app.demo"""
import json, sys
from common import month_year
from . import base, lists, stock, store

STOP_AT = (2026, 8)
ISSUES = [("NON09", 6, "Ward A"), ("NON09", 4, "Emergency"), ("NON09", 3, "Ward B"), ("4660", 5, "Ward B"), ("LOP25014", 10, "Front counter"), ("VT260343", 12, "Ward A"), ("S635081", 5, "Front counter"),
          ("TAK851306", 20, "Front counter"), ("GM735865", 40, "Children's ward"), ("BN93333", 5, "Emergency")]


def answer(db, b, truth):
    """Settle every open question from the answer key, as a careful person would from the printed page."""
    printed = {str(t["sr"]): t for t in truth}; fix = {"total": f"{sum(float(t['amount']) for t in truth):.2f}", "bill_no": "T1-003"}
    while b["doubts"]:
        d = b["doubts"][0]
        if d["row_id"]: b = store.settle(db, b["id"], d["key"], {f: str(printed[d["sr"]][f]) for f in d["fields"]})
        elif d["grp"].startswith("missing:"): b = store.add_row(db, b["id"], d["grp"][8:], {f: str(printed[d["grp"][8:]][f]) for f in store.CELLS})
        else: b = store.settle(db, b["id"], d["key"], {f: fix[f] for f in d["fields"]})
    return b


def build(db):
    full = lists.FULL.exists(); rows = [r for r in lists.read_csv(lists.FULL if full else lists.SAMPLE) if (m := month_year(r["month"])) and m <= STOP_AT]
    with base.tx(db):
        for t in ("recall_matches", "failed_rows", "list_versions"): db.execute(f"DELETE FROM {t}")
        lists.add_rows(db, "List up to Aug 2026", "cdsco" if full else "sample", rows)
    lists._cache.clear(); key = json.loads((base.ROOT / "bills/dev/answers.json").read_text(encoding="utf-8"))
    for i in range(1, 6):
        name = f"bill{i:03d}_clean.png"; b = store.add_page(db, (base.ROOT / "bills/dev" / name).read_bytes()); store.save(db, answer(db, b, key[name])["id"])
    lots = {l["batch_key"]: l for l in stock.search(db)["lots"]}
    for n, (batch, qty, place) in enumerate(ISSUES): stock.issue(db, lots[batch]["id"], qty, place, f"demo-issue-{n}")


if __name__ == "__main__":
    db = base.connect()
    if db.execute("SELECT COUNT(*) FROM bills").fetchone()[0]: sys.exit("This store already has bills, so nothing was changed. The demo only fills an empty store.")
    build(db); print("Demo stock is ready. Open Recall and load a newer list.")
