"""Write RESULTS.md from the saved replies. Every number in it comes from here, so anyone can rebuild it.
  python eval/report.py            the frozen test set
  python eval/report.py practice   a trial of the same report on practice pages, printed and not saved"""
import collections, hashlib, json, sys
import score as s

FROZEN = s.ROOT / "eval" / "FROZEN.json"
T4 = 0.35                                                                # US dollars per T4 per hour, on demand, Google Cloud, Iowa. Read on 27 December 2026.
RULES = ["common.py", "app/evidence.py", "app/names.py", "app/closer.py", "app/lines.py", "app/lists.py", "app/reader.py", "3_read_bills.py", "data/failed_batches.csv", "data/medicine_words.txt",
         "eval/prompts.py", "eval/kaggle_read.py", "eval/kaggle_go.py", "eval/make_pages.py", "eval/score.py", "eval/report.py"]
SHORT = {"fits": "maths", "zoom": "enlarged re-read", "twice": "second read", "list": "list or name"}
sha = lambda p: hashlib.sha256((s.ROOT / p).read_bytes()).hexdigest()
pc = lambda x: f"{x:.1%}"
def span(c, count, size, pages):
    """An interval cannot be drawn from mistakes that never happened. Then say how rare such pages could still be."""
    if 0 < count < size: return f"{pc(c[0])} to {pc(c[1])}"
    return f"{'none' if not count else 'all'} on {pages} pages; up to {1 - .05 ** (1 / pages):.0%} of pages could differ"

of = lambda a, b: f"{a} of {b}" + (f" ({a / b:.1%})" if b else "")


def freeze():
    """Record exactly what will be used, before any test page is read."""
    import datetime
    pages = sorted((s.ROOT / "bills/eval_test").iterdir())
    if (s.ROOT / "reads/eval_test").exists(): raise SystemExit("Test pages have already been read. Nothing can be frozen now.")
    FROZEN.write_text(json.dumps({"frozen_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "rules": {p: sha(p) for p in RULES}, "pages": {f"bills/eval_test/{p.name}": sha(f"bills/eval_test/{p.name}") for p in pages}}, indent=1))
    print(f"Froze {len(RULES)} rule files and {len(pages)} page files")


def changed():
    f = json.loads(FROZEN.read_text()); return f["frozen_at"], [p for p, h in {**f["rules"], **f["pages"]}.items() if not (s.ROOT / p).exists() or sha(p) != h]


def table(head, rows): return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(map(str, r)) + " |" for r in rows)])


def ways_table(pages, ways):
    out = []
    for name, w in ways:
        t = s.tally(pages, w); out.append((name, of(t["silent"], t["values"]), span(t["silent_ci"], t["silent"], t["values"], len(pages)), t["silent_batch"], of(t["asked"], t["values"]), span(t["asked_ci"], t["asked"], t["values"], len(pages)), t["needless"], f"{len(t['missed'])} of {t['failed']}", f"{t['stopped']} of {t['good']}"))
    return table(("Way of checking", "Wrong values accepted", "95% interval", "of which batch numbers", "Values sent to a person", "95% interval", "Questions on right values", "Failed batches missed", "Good batches stopped"), out)


def cost(sec, gpus): return sec / 3600 * T4 * gpus * 1000


def speed(sec, gpus): m = sum(sec) / len(sec); return f"{m:.0f} s", f"{sorted(sec)[len(sec) // 2]:.0f} s", f"{60 / m:.2f}", f"${cost(m, gpus):.2f}"


def build(which):
    failed = s.List(); pages, sec, n = s.score_set(which, failed=failed); four, sec4, _ = s.score_set(which, f"eval_{which}_4bit", failed); vs = [v for p in pages for v in p["values"]]; rows = [r for p in pages for r in p["rows"]]
    wrong = [v for v in vs if not v["ok"]]; levels = [l for l in ("fair", "poor", "bad") if any(p["level"] == l for p in pages)]; out = {}
    out["counts"] = f"{len(pages)} pages, {len(rows)} medicine rows, {len(vs)} printed values, {sum(r['failed'] for r in rows)} failed batches"
    field = lambda ps, f: of(sum(v["ok"] for p in ps for v in p["values"] if v["field"] == f), sum(v["field"] == f for p in ps for v in p["values"]))
    names = {"product": "Medicine name", "batch": "Batch number", "expiry": "Expiry", "qty": "Quantity", "rate": "Rate", "amount": "Amount", "distributor": "Distributor", "bill_no": "Bill number", "bill_date": "Bill date", "total": "Bill total"}
    out["fields"] = table(("Value", "Full weights", *(f"{l} pages" for l in levels), "4-bit"), [(names[f], field(pages, f), *(field([p for p in pages if p["level"] == l], f) for l in levels), field(four, f) if four else "not run") for f in names])
    out["ways"] = ways_table(pages, s.WAYS); out["alone"] = ways_table(pages, s.ALONE)
    app = next(w for n, w in s.ALONE if n.startswith("the app:"))
    if four: out["four"] = ways_table(pages, [("Full weights, Patram alone", {"blank"}), ("Full weights, the app", app)]) + "\n" + "\n".join(ways_table(four, [("4-bit, Patram alone", {"blank"}), ("4-bit, the app", app)]).split("\n")[2:])
    def both(folder, ps): return [s.load(folder, "first", p["page"])["seconds"] + (s.load(folder, "zoom", p["page"]) or {"seconds": 0})["seconds"] for p in ps]
    timed = [("Full weights, one read", "2 × T4", 2, sec.get("first")), ("Full weights, second full read", "2 × T4", 2, sec.get("second")), ("Full weights, enlarged rows", "2 × T4", 2, sec.get("zoom")), ("**Full weights, the app: one read and enlarged rows**", "2 × T4", 2, both(f"eval_{which}", pages))]
    if four: timed += [("4-bit, one read", "1 × T4", 1, sec4.get("first")), ("4-bit, enlarged rows", "1 × T4", 1, sec4.get("zoom")), ("**4-bit, the app: one read and enlarged rows**", "1 × T4", 1, both(f"eval_{which}_4bit", four))]
    out["speed"] = table(("Read", "GPU", "Average", "Median", "Pages a minute", "Cost per 1,000 pages"), [(label, gpu, *speed(x, g)) for label, gpu, g, x in timed if x])
    bare = lambda folder, ps: [p["page"].removesuffix(".jpg") for p in ps if not (s.load(folder, "zoom", p["page"]) or {"parts": []})["parts"]]
    out["unseen"] = bare(f"eval_{which}", pages); out["unseen4"] = bare(f"eval_{which}_4bit", four) if four else []
    caught = collections.Counter(tuple(sorted({"blank": "left blank", "twice": "second read", "maths": "bill maths or dates", "fits": "bill maths or dates", "list": "list or names", "zoom": "enlarged re-read"}[k] for k in v["asked"])) for v in wrong)
    out["evidence"] = table(("Raised by", "Wrong values"), [(" and ".join(dict.fromkeys(k)) or "**nothing: silent under every check**", c) for k, c in caught.most_common()])
    label = lambda v: f"row {v['sr']}, {names[v['field']].lower()}" if v["sr"] else names[v["field"]].lower(); quote = lambda x: "blank" if x is None else f"`{x}`"; got_ = lambda v: "row skipped" if v["skipped"] else quote(v["read"])
    out["failures"] = table(("Page", "Kind", "Value", "Printed", "Patram read", "Raised by"), [(v["page"].removesuffix(".jpg"), v["level"], label(v), quote(v["printed"]), got_(v), ", ".join(sorted(SHORT.get(k, k) for k in v["asked"])) or "**nothing**") for v in wrong]) if wrong else "None."
    if four: w4 = [v for p in four for v in p["values"] if not v["ok"]]; out["failures4"] = table(("Page", "Kind", "Value", "Printed", "4-bit read", "Raised by"), [(v["page"].removesuffix(".jpg"), v["level"], label(v), quote(v["printed"]), got_(v), ", ".join(sorted(SHORT.get(k, k) for k in v["asked"])) or "**nothing**") for v in w4]) if w4 else "None."
    out["extra"] = sum(len(p["extra"]) for p in pages); r = s.score_receipts(f"eval_{which}")
    if r:
        got, fails = r; pagesof = lambda x: [[(n, ok) for n, ok in x if n == k] for k in dict.fromkeys(n for n, _ in x)]
        out["receipts"] = table(("Value", "Exactly right", "95% interval"), [({"name": "Item name", "count": "Item count", "price": "Item price", "total": "Total to pay"}[k], of(sum(ok for _, ok in x), len(x)), span(s.interval(pagesof(x), lambda p: sum(ok for _, ok in p), len), sum(ok for _, ok in x), len(x), len(pagesof(x)))) for k, x in got.items() if x])
        out["receipt_count"] = len({n for x in got.values() for n, _ in x}); out["receipt_fails"] = table(("Receipt", "Value", "Answer key", "Patram read"), [(n.removesuffix(".jpg"), k, quote(a), quote(b)) for n, k, a, b in fails]) if fails else "None."
    return out, pages, four, sec, sec4


if __name__ == "__main__":
    if sys.argv[1:] == ["freeze"]: freeze(); raise SystemExit
    out, *_ = build((sys.argv[1:] or ["test"])[0])
    for k, v in out.items(): print(f"\n## {k}\n{v}")
