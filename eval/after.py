"""Looks taken after the test, to explain the mistakes. Nothing here changes a frozen number.
  python eval/after.py"""
import json, random, re
import make_pages as m, report as r, score as s
from common import LOOKALIKE, clean_batch

HIDDEN = s.ROOT / "eval/hidden.json"
APP = next(w for n, w in s.ALONE if n.startswith("the app:")); BARE = next(w for n, w in s.ALONE if n.startswith("the app without")); LADDER = dict(s.WAYS)
fold = lambda x: clean_batch(x).translate(LOOKALIKE)
num = lambda x: re.sub(r"[^0-9.]", "", str(x or "")).rstrip("0").rstrip(".")


def redraw(which):
    """Draw the columns Patram was not asked for (MRP, maker) again from the same seeds. The rest must match the answer key exactly.
    Only on a Mac: which medicines fit on a bill depends on its fonts."""
    if which == "test2": import second_pages
    c = m.SETS[which]; key = json.loads((m.ROOT / f"bills/eval_{which}/answers.json").read_text(encoding="utf-8")); out = {}
    failed = [x for x in m.load_failed(m.ROOT / "data/failed_batches.csv") if x["exp"] and x["exp"] >= (2027, 1) and 5 <= len(x["key"]) <= 12 and 8 < len(x["product"]) < 60 and sum(ch in m.SWAP for ch in x["key"]) > 1 and x["product"].isascii()]
    for n in range(c["pages"]):
        rows = m.make_rows(random.Random(f"{c['seed']}-{n}"), which, m.LAYOUTS[c["layouts"][n % len(c["layouts"])]], failed); name = f"{which}_{n + 1:03d}.jpg"
        assert [{k: v for k, v in x.items() if k != "_"} for x in rows] == key[name]["rows"], name
        shown = {col[0] for col in m.LAYOUTS[key[name]["layout"]]["cols"]}; out[name] = {str(x["sr"]): {k: v for k, v in x["_"].items() if k in shown} for x in rows}
    return out


def hidden(which="test"):
    """Those columns as kept in hidden.json, so that scoring runs on any computer. A test compares the file with redraw()."""
    key = json.loads((m.ROOT / f"bills/eval_{which}/answers.json").read_text(encoding="utf-8")); kept = json.loads(HIDDEN.read_text(encoding="utf-8"))[which]
    return {page: {str(x["sr"]): {**kept[page][str(x["sr"])], "row": x} for x in v["rows"]} for page, v in key.items()}


def cause(v, page, H):
    if v["skipped"]: return "Row skipped"
    if v["read"] is None: return "Left blank"
    rows = H[page]; me = rows.get(str(v["sr"]), {}); f, x = v["field"], str(v["read"])
    if f == "batch" and x in {o.get("mfg") for o in rows.values()}: return "Maker code taken as the batch number"
    if f == "rate" and num(x) == num(me.get("mrp")): return "MRP taken as the rate"
    if f == "batch" and fold(x) == fold(v["printed"]): return "Batch number: look-alikes only, such as O for 0 or I for 1"
    if v["sr"] and any(k != str(v["sr"]) and num(o["row"][f]) == num(x) if f in ("rate", "amount") else k != str(v["sr"]) and f in ("product", "batch") and o["row"][f] == x for k, o in rows.items()): return "Value from another row"
    return {"batch": "Batch number: other misread", "product": "Medicine name: misread", "expiry": "Expiry: misread"}.get(f, "Bill details: misread" if not v["sr"] else "Quantity, rate or amount: misread")


def gap(a, b, wa, wb, n=4000):
    """How many fewer silent errors b has than a, as a share of all values. The same pages are drawn for both, so page difficulty cancels out."""
    left = lambda p, w: sum(not v["ok"] and not v["asked"] & w for v in p["values"]); B = {p["page"]: p for p in b}; t = [(left(p, wa) - left(B[p["page"]], wb), len(p["values"])) for p in a]
    R = random.Random(1); g = sorted(sum(x for x, _ in q) / sum(y for _, y in q) for q in (R.choices(t, k=len(t)) for _ in range(n))); return sum(x for x, _ in t) / sum(y for _, y in t), g[int(.025 * n)], g[int(.975 * n) - 1]


def build():
    full, four = s.score_set("test")[0], s.score_set("test", "eval_test_4bit")[0]; H = hidden(); C = {}
    for col, pages in ((0, full), (2, four)):
        for p in pages:
            for v in p["values"]:
                if not v["ok"]: c = C.setdefault(cause(v, p["page"], H), [0, 0, 0, 0]); c[col] += 1; c[col + 1] += not v["asked"] & APP
    out = {"causes": r.table(("What went wrong", "Full weights", "of which nobody was asked", "4-bit", "of which nobody was asked"), [(k, *v) for k, v in sorted(C.items(), key=lambda x: -x[1][0])])}
    lost = []; share = {}
    for name, pages in (("full weights", full), ("4-bit", four)):
        for label, w in (("Patram alone", {"blank"}), ("the app", APP)):
            miss = {(x["page"], x["sr"]) for x in s.tally(pages, w)["missed"]}; top = lambda p: sum((p["page"], x["sr"]) in miss for x in p["rows"]); lo, hi = s.interval(pages, top, lambda p: sum(x["failed"] for x in p["rows"])); share[name, label] = (len(miss), lo, hi)
            if label == "the app":
                for p in pages:
                    for v in p["values"]:
                        if v["field"] == "batch" and (p["page"], v["sr"]) in miss: lost.append((p["page"].removesuffix(".jpg"), p["level"] if "level" in p else v["level"], v["sr"], name, f"`{v['printed']}`", f"`{v['read']}`", cause(v, p["page"], H)))
    out["missed"] = r.table(("Page", "Kind", "Row", "Version", "Printed", "Patram read", "What went wrong"), sorted(lost)); out["share"] = share
    pairs = [("Patram alone → the app", gap(full, full, {"blank"}, APP)), ("The app without its enlarged re-read → with it", gap(full, full, BARE, APP)),
             ("Enlarged re-read → a second full read instead, with the same maths, dates, list and names", gap(full, full, APP, LADDER["+ failed list and medicine names"])), ("The app, full weights → the app, 4-bit", gap(full, four, APP, APP))]
    fmt = lambda x: f"{x * 100:+.1f}".replace("+0.0", "0.0").replace("-0.0", "0.0"); out["gaps"] = r.table(("Change", "Fewer wrong values accepted, in points", "95% interval", "Clear difference?"), [(k, fmt(d), f"{fmt(lo)} to {fmt(hi)}", "yes" if lo > 0 or hi < 0 else "no") for k, (d, lo, hi) in pairs])
    dig = lambda pages: [(v["ok"], bool(v["asked"] & APP)) for p in pages for v in p["values"] if v["field"] == "batch" and v["read"] and not re.search(r"\d", str(v["read"]))]
    d = dig(full); out["digitless"] = (len(d), sum(ok for ok, _ in d), sum(not a for _, a in d)); return out


if __name__ == "__main__":
    for k, v in build().items(): print(f"\n## {k}\n{v}")
