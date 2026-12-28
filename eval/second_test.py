"""The second test: do the two fixes made after the first test hold on pages nobody has seen?
  python eval/second_test.py freeze     before any page is read
  python eval/second_test.py            write RESULTS_2.md"""
import datetime, json, sys
import second_pages, after, report as r, score as s

FROZEN, FOLDER = s.ROOT / "eval/FROZEN_2.json", "eval_test2_4bit"
RULES = r.RULES + ["eval/after.py", "eval/second_pages.py", "eval/second_test.py", "eval/kaggle_second.py"]
THEN = after.APP; NOW = THEN | s.LATER
WAYS = [("Patram alone", {"blank"}), ("The app as first tested", THEN), ("**The app now, with both fixes**", NOW)]


def freeze():
    if (s.ROOT / "reads" / FOLDER).exists(): raise SystemExit("These pages have already been read. Nothing can be frozen now.")
    pages = sorted((s.ROOT / "bills/eval_test2").iterdir())
    FROZEN.write_text(json.dumps({"frozen_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "rules": {p: r.sha(p) for p in RULES}, "pages": {f"bills/eval_test2/{p.name}": r.sha(f"bills/eval_test2/{p.name}") for p in pages}}, indent=1))
    print(f"Froze {len(RULES)} rule files and {len(pages)} page files")


def changed():
    f = json.loads(FROZEN.read_text()); return f["frozen_at"], [p for p, h in {**f["rules"], **f["pages"]}.items() if not (s.ROOT / p).exists() or r.sha(p) != h]


def build():
    pages, sec, total = s.score_set("test2", FOLDER, later=True); n = len(pages); H = after.hidden("test2"); vs = [v for p in pages for v in p["values"]]; o = {"pages": n, "total": total}
    T = {k: s.tally(pages, w) for k, w in WAYS}; o["T"] = T; lost = {}
    for k, w in WAYS:
        miss = {(x["page"], x["sr"]) for x in T[k]["missed"]}; lo, hi = s.interval(pages, lambda p: sum((p["page"], x["sr"]) in miss for x in p["rows"]), lambda p: sum(x["failed"] for x in p["rows"])); lost[k] = (miss, lo, hi)
    o["ways"] = r.table(("Way of checking", "Wrong values accepted", "95% interval", "of which batch numbers", "Values sent to a person", "Questions on right values", "Failed batches missed", "95% interval", "Good batches stopped"),
        [(k, r.of(t["silent"], t["values"]), r.span(t["silent_ci"], t["silent"], t["values"], n), t["silent_batch"], r.of(t["asked"], t["values"]), t["needless"], f"{len(t['missed'])} of {t['failed']}", r.span(lost[k][1:], len(t["missed"]), t["failed"], n), f"{t['stopped']} of {t['good']}") for k, t in T.items()])
    d, lo, hi = after.gap(pages, pages, THEN, NOW); o["gap"] = f"{d * 100:.1f} points fewer wrong values accepted than before the fixes, 95% interval {lo * 100:.1f} to {hi * 100:.1f}"
    lev = ("fair", "poor", "bad"); share = lambda x: r.of(sum(v["ok"] for v in x), len(x)); names = {"product": "Medicine name", "batch": "Batch number", "expiry": "Expiry", "qty": "Quantity", "rate": "Rate", "amount": "Amount", "distributor": "Distributor", "bill_no": "Bill number", "bill_date": "Bill date", "total": "Bill total"}
    o["fields"] = r.table(("Value", "4-bit", *(f"{l} pages" for l in lev)), [(names[f], *(share([v for v in vs if v["field"] == f and (l is None or v["level"] == l)]) for l in (None, *lev))) for f in names])
    C = {}
    for v in vs:
        if not v["ok"]: c = C.setdefault(after.cause(v, v["page"], H), [0, 0, 0]); c[0] += 1; c[1] += not v["asked"] & THEN; c[2] += not v["asked"] & NOW
    o["causes"] = r.table(("What went wrong", "Values", "Nobody asked, before the fixes", "Nobody asked, now"), [(k, *v) for k, v in sorted(C.items(), key=lambda x: -x[1][0])])
    miss = lost[WAYS[2][0]][0]; o["missed"] = r.table(("Page", "Kind", "Row", "Printed", "Patram read", "What went wrong"), [(v["page"].removesuffix(".jpg"), v["level"], v["sr"], f"`{v['printed']}`", f"`{v['read']}`" if v["read"] else "blank", after.cause(v, v["page"], H)) for v in vs if v["field"] == "batch" and (v["page"], v["sr"]) in miss]) if miss else "None on these pages."
    both = [a + (s.load(FOLDER, "zoom", p["page"]) or {"seconds": 0})["seconds"] for a, p in zip([s.load(FOLDER, "first", p["page"])["seconds"] for p in pages], pages)]; avg = sum(both) / len(both); o["speed"] = (avg, r.T4 * avg / 3600 * 1000)
    o["unseen"] = [p["page"].removesuffix(".jpg") for p in pages if not (s.load(FOLDER, "zoom", p["page"]) or {"parts": []})["parts"]]
    short = {**r.SHORT, "nodigit": "no digit", "unseen": "no second look"}; w = [v for v in vs if not v["ok"]]
    o["failures"] = r.table(("Page", "Kind", "Value", "Printed", "Patram read", "Raised by"), [(v["page"].removesuffix(".jpg"), v["level"], (f"row {v['sr']}, " if v["sr"] else "") + names[v["field"]].lower(), f"`{v['printed']}`", "row skipped" if v["skipped"] else f"`{v['read']}`" if v["read"] is not None else "blank", ", ".join(sorted({short.get(k, k) for k in v["asked"]})) or "**nothing**") for v in w])
    o["counts"] = f"{n} pages, {sum(len(p['rows']) for p in pages)} medicine rows, {len(vs):,} printed values, {T['Patram alone']['failed']} failed batches"; return o


def write():
    o = build(); at, moved = changed(); d = next(x for p in sorted((s.ROOT / "bills/eval_test2").glob("*.jpg")) if (x := s.load(FOLDER, "first", p.name)))
    text = f"""# Second test: do the fixes hold?

The first test ([RESULTS.md](RESULTS.md)) found two faults in the app, and both were fixed:
1. **Maker codes.** Patram gave the maker's code as the batch number. The app now asks about any batch number that has no digit in it.
2. **No second look.** On one page the rows could not be found and enlarged, and the app did not say so. It now asks the person to compare every batch number on such a page.

Pages that have been seen cannot prove a fix, so these are new: {o['counts']}, in six new layouts with other medicines, drawn by `eval/second_pages.py`.
Three layouts have a maker column, against one in the first test, and two of the ten maker codes contain a digit, which the new check cannot notice.
Rules and pages were fingerprinted at {at}, before any page was read. {'Nothing has changed since.' if not moved else 'Changed since then: ' + ', '.join(f'`{m}`' for m in moved) + '.'}
Read once with `{d['model']}` in {d['precision'].replace('4bit', '4-bit (NF4)')} on one {d['gpu']}. The full weights were not run on these pages.

{o['ways']}

{o['gap']}.
Pages where the rows could not be found: {', '.join(o['unseen']) or 'none'}. Time for the app's read and enlarged look: {o['speed'][0]:.0f} s a page, ${o['speed'][1]:.2f} per 1,000 pages at ${r.T4:.2f} per T4 hour.

{(s.ROOT / 'eval/NOTES_2.md').read_text(encoding='utf-8')}
## Failed batches the app still missed
{o['missed']}

## How well Patram read these pages
{o['fields']}

## What went wrong
{o['causes']}

## Every value Patram got wrong
{o['failures']}
"""
    (s.ROOT / "RESULTS_2.md").write_text(text, encoding="utf-8"); print(f"Wrote RESULTS_2.md from {o['pages']} of {o['total']} pages")


if __name__ == "__main__": freeze() if sys.argv[1:] == ["freeze"] else write()
