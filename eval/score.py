"""Score saved Patram replies against the printed values. Needs no GPU and no key.
  python eval/score.py practice | test
Each printed value ends one of four ways: right and accepted, right but asked about, wrong and asked about, or wrong and accepted.
The last one is a silent error, and it is the number this evaluation is about."""
import collections, datetime, json, pathlib, random, re, sys
from decimal import Decimal

ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from rapidfuzz import fuzz
from common import clean_batch, month_year
from app import closer, evidence as ev, lists, reader

TODAY = datetime.date(2026, 12, 27)                                      # fixed, so the score is the same on any day
CELLS, HEAD = ("product", "batch", "expiry", "qty", "rate", "amount"), ("distributor", "bill_no", "bill_date", "total")
KINDS = {"unread": "blank", "maths": "maths", "serial": "maths", "expiry": "maths", "type": "maths", "list": "list", "name": "list", "twice": "twice", "closer": "zoom", "nodigit": "nodigit", "unseen": "unseen"}
LATER = {"nodigit", "unseen"}                                            # checks added because of the first test. They are never counted in it
# "fits" is a sum that is off by exactly a whole-percent discount, or a total that is off by exactly 5, 12 or 18% GST. The app asks about these too.
MATHS = {"maths", "fits"}
WAYS = [("Patram alone", {"blank"}), ("+ read twice", {"blank", "twice"}), ("+ bill maths and dates", {"blank", "twice", *MATHS}), ("+ failed list and medicine names", {"blank", "twice", "list", *MATHS}),
        ("+ enlarged re-read", {"blank", "twice", "list", "zoom", *MATHS})]
ALONE = [("read twice", {"blank", "twice"}), ("bill maths and dates", {"blank", *MATHS}), ("failed list and medicine names", {"blank", "list"}), ("enlarged re-read", {"blank", "zoom"}),
         ("the app without its enlarged re-read", {"blank", "list", *MATHS}), ("the app: one read, enlarged re-read, maths, dates, list and names", {"blank", "list", "zoom", *MATHS}),
         ("the app, if it understood exact discounts and GST", {"blank", "list", "zoom", "maths"})]


def plain(s): return " ".join(re.findall(r"[a-z0-9.+]+", str(s or "").lower()))


def same(f, a, b):
    """Is it the same value? Spacing, capitals, punctuation and 190.80 against 190.8 do not count as mistakes."""
    if a in (None, "") or b in (None, ""): return a in (None, "") and b in (None, "")
    if f == "batch": return clean_batch(a) == clean_batch(b)
    if f == "expiry": x, y = month_year(a), month_year(b); return x == y if x or y else plain(a) == plain(b)
    if f == "qty": x, y = ev.quantity(a), ev.quantity(b); return x == y if x or y else plain(a) == plain(b)
    if f in ("rate", "amount", "total"): x, y = ev.money(a), ev.money(b); return x == y if x is not None or y is not None else plain(a) == plain(b)
    if f == "bill_date": x, y = ev.bill_date(a), ev.bill_date(b); return x == y if x or y else plain(a) == plain(b)
    return plain(a).replace(" ", "") == plain(b).replace(" ", "")


def pair(A, B):
    """Line up two lists of rows, keeping their order. Returns [(row of A or None, row of B or None)]."""
    k = lambda r: " ".join(str(r.get(c) or "") for c in ("product", "batch", "expiry", "qty", "amount")).lower(); a, b = [k(r) for r in A], [k(r) for r in B]
    best = [[0.0] * (len(b) + 1) for _ in range(len(a) + 1)]; s = [[max(0, fuzz.ratio(x, y) - 55) for y in b] for x in a]
    for i in range(len(a) - 1, -1, -1):
        for j in range(len(b) - 1, -1, -1): best[i][j] = max(best[i + 1][j], best[i][j + 1], best[i + 1][j + 1] + s[i][j])
    i = j = 0; out = []
    while i < len(a) and j < len(b):
        if s[i][j] > 0 and best[i][j] == best[i + 1][j + 1] + s[i][j]: out.append((A[i], B[j])); i += 1; j += 1
        elif best[i][j] == best[i + 1][j]: out.append((A[i], None)); i += 1
        else: out.append((None, B[j])); j += 1
    return out + [(r, None) for r in A[i:]] + [(None, r) for r in B[j:]]


def number(sr): m = re.match(r"\d+", str(sr or "")); return int(m[0]) if m else None


def fits(d, page, rows):
    """Does an exact whole-percent discount explain this row, or an exact 5, 12 or 18% GST explain this total?"""
    if d["grp"] == "qty":
        r = rows[d["row_id"]]; q, rate, amt = ev.quantity(r["qty"]), ev.money(r["rate"]), ev.money(r["amount"])
        return None not in (q, rate, amt) and any(abs(q[0] * rate * (100 - p) / 100 - amt) <= Decimal("0.011") for p in range(1, 51))
    if d["grp"] == "total":
        total, amounts = ev.money(page["total"]), [ev.money(r["amount"]) for r in rows]
        return total is not None and None not in amounts and any(abs(sum(amounts) * (100 + g) / 100 - total) <= 1 for g in (5, 12, 18))
    return False


def questions(page, second, zoom, check, later=False):
    """Every question about one page: [(kind, row index or None, fields, text)]. The app's own checks run unchanged."""
    rows = [{**r, "id": i, "confirmed": {}} for i, r in enumerate(page["rows"])]; bill = {**{h: page[h] for h in ("doc_type", *HEAD)}, "confirmed": {}}; out = []
    for d in ev.find_doubts(bill, rows, page["complete"], check, TODAY, second=zoom or {}, unseen=zoom == {}):
        f = d["fields"] or [d["grp"]]
        if d["grp"] == "unseen": later and out.extend(("unseen", i, ("batch",), d["reasons"][0]["text"]) for i in range(len(rows))); continue
        for r in d["reasons"]:
            k = KINDS[r["kind"]]
            if later or k not in LATER: out.append(("fits" if k == "maths" and fits(d, page, rows) else k, d["row_id"], tuple(f), r["text"]))
    if second:
        for a, b in pair(rows, second["rows"]):
            if a is None: out.append(("twice", None, (f"missing:{number(b['sr'])}",), "Only the second read has this row"))
            elif b is None: out.append(("twice", a["id"], CELLS, "Only the first read has this row"))
            else:
                for f in CELLS:
                    if a[f] is not None and not same(f, a[f], b[f]): out.append(("twice", a["id"], (f,), f"The second read says {b[f]}"))
        for h in HEAD:
            if page[h] is not None and not same(h, page[h], second[h]): out.append(("twice", None, (h,), f"The second read says {second[h]}"))
    return out


def score_page(name, truth, page, second, zoom, failed, later=False):
    """One record per printed value, one per printed row, and any row that was never printed."""
    qs = questions(page, second, zoom, failed.check, later); asked = collections.defaultdict(set)
    for kind, row, fields, _ in qs:
        for f in fields: asked[(row, f)].add(kind)
    for i, r in enumerate(page["rows"]):
        for f in CELLS:
            if r[f] is None: asked[(i, f)].add("blank")
    values, rows, extra = [], [], []; ids = {id(r): i for i, r in enumerate(page["rows"])}
    for t, r in pair(truth["rows"], page["rows"]):
        if t is None: extra.append(r); continue
        i = None if r is None else ids[id(r)]; gap = asked.get((None, f"missing:{t['sr']}"), set())
        if r is None and not page["complete"]: gap = gap | asked.get((None, "incomplete"), set())
        for f in CELLS:
            v = None if r is None else r[f]; values.append({"page": name, "level": truth["level"], "sr": t["sr"], "field": f, "printed": t[f], "read": v, "ok": r is not None and same(f, t[f], v), "skipped": r is None, "asked": gap if r is None else asked.get((i, f), set())})
        verdict = "skipped" if r is None else failed.check(r)[0]
        rows.append({"page": name, "level": truth["level"], "sr": t["sr"], "kind": t["kind"], "failed": t["failed"], "printed": t["batch"], "read": r and r["batch"], "verdict": verdict,
                     "exact": r is not None and clean_batch(r["batch"]) in failed.keys, "asked": gap if r is None else asked.get((i, "batch"), set())})
    for h in HEAD: values.append({"page": name, "level": truth["level"], "sr": None, "field": h, "printed": truth[h], "read": page[h], "ok": same(h, truth[h], page[h]), "skipped": False, "asked": asked.get((None, h), set())})
    return {"page": name, "level": truth["level"], "layout": truth["layout"], "values": values, "rows": rows, "extra": extra, "questions": qs, "complete": page["complete"]}


def interval(pages, top, bottom, n=4000):
    """95% interval for a share, resampling whole pages, because mistakes on one page are not independent."""
    R = random.Random(1); pairs = [(top(p), bottom(p)) for p in pages]; got = []
    for _ in range(n):
        s = R.choices(pairs, k=len(pairs)); d = sum(x[1] for x in s); got.append(sum(x[0] for x in s) / d if d else 0)
    got.sort(); return got[int(.025 * n)], got[int(.975 * n) - 1]


def tally(pages, ways):
    """What one way of checking lets through and what it costs in questions."""
    silent = lambda p: sum(not v["ok"] and not v["asked"] & ways for v in p["values"]); ask = lambda p: sum(bool(v["asked"] & ways) for v in p["values"]); size = lambda p: len(p["values"])
    def missed(r):
        if not r["failed"] or r["asked"] & ways: return False
        return not (r["verdict"] in ("STOP", "CHECK") if "list" in ways else r["exact"])
    rows = [r for p in pages for r in p["rows"]]; bad = [r for r in rows if r["failed"]]; good = [r for r in rows if not r["failed"]]
    return {"values": sum(map(size, pages)), "wrong": sum(not v["ok"] for p in pages for v in p["values"]), "silent": sum(map(silent, pages)), "silent_ci": interval(pages, silent, size), "asked": sum(map(ask, pages)), "asked_ci": interval(pages, ask, size),
            "needless": sum(v["ok"] and bool(v["asked"] & ways) for p in pages for v in p["values"]), "clear_pages": sum(not any(q[0] in ways for q in p["questions"]) for p in pages),
            "failed": len(bad), "missed": [r for r in bad if missed(r)], "stopped": sum((r["verdict"] == "STOP") if "list" in ways else r["exact"] for r in good), "good": len(good),
            "silent_batch": sum(not v["ok"] and not v["asked"] & ways and v["field"] == "batch" for p in pages for v in p["values"])}


def load(folder, pas, name):
    f = ROOT / "reads" / folder / pas / f"{pathlib.Path(name).stem}.json"; return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


class List(lists.FailedList):
    def __init__(self): super().__init__(lists.read_csv(lists.FULL), [{"source": "cdsco", "loaded_at": ""}]); self.keys = {r["key"] for r in self.rows}


def score_set(which, folder=None, failed=None, later=False):
    """later: count the checks that were added after the first test."""
    import hashlib
    key = json.loads((ROOT / "bills" / f"eval_{which}" / "answers.json").read_text(encoding="utf-8")); folder = folder or f"eval_{which}"; failed = failed or List(); pages, sec = [], collections.defaultdict(list)
    for name, truth in key.items():
        d = load(folder, "first", name)
        if not d: continue
        if d["sha"] != hashlib.sha256((ROOT / "bills" / f"eval_{which}" / name).read_bytes()).hexdigest(): raise SystemExit(f"{name}: this reply is for a different picture")
        s, z = load(folder, "second", name), load(folder, "zoom", name)
        for k, x in (("first", d), ("second", s), ("zoom", z)): x and x["parts"] and sec[k].append(x["seconds"])
        pages.append(score_page(name, truth, reader.parse_page(d["parts"][0]["raw"]), s and reader.parse_page(s["parts"][0]["raw"]), closer.parse([x["raw"] for x in z["parts"]]) if z else None, failed, later))
    return pages, sec, len(key)


def money_text(s):                                                      # rupiah: 25.000 and Rp 25,000 are the same amount
    s = re.sub(r"[^\d.,]", "", str(s or "")).strip(".,"); return re.sub(r"\D", "", re.sub(r"[.,]\d{1,2}$", "", s)).lstrip("0")


def score_receipts(folder):
    d = ROOT / "reads" / folder; f = d / "receipts_truth.json"; out = {k: [] for k in ("name", "count", "price", "total")}; fails = []
    if not f.exists(): return None
    for name, t in json.loads(f.read_text(encoding="utf-8")).items():
        r = load(folder, "receipt", name)
        if not r: continue
        try: got = json.loads(re.search(r"\{.*\}", r["parts"][0]["raw"], re.S)[0])
        except (TypeError, ValueError): got = {}
        flat = lambda v: " ".join(map(str, v)) if isinstance(v, list) else v
        menu = t.get("menu") or []; menu = [m for m in ([menu] if isinstance(menu, dict) else menu) if isinstance(m, dict) and m.get("nm")]; items = [i for i in got.get("items") or [] if isinstance(i, dict)]
        A = [{"product": flat(m.get("nm")), "amount": flat(m.get("price"))} for m in menu]; B = [{"product": i.get("name"), "amount": i.get("price")} for i in items]
        for a, m in zip(A, menu): a["m"] = m
        for b, i in zip(B, items): b["i"] = i
        for a, b in pair(A, B):
            if a is None: continue
            m, i = a["m"], b["i"] if b else {}
            for k, want, have, eq in (("name", flat(m.get("nm")), i.get("name"), lambda x, y: plain(x).replace(" ", "") == plain(y).replace(" ", "")), ("count", flat(m.get("cnt")), i.get("count"), lambda x, y: re.sub(r"\D", "", str(x)) == re.sub(r"\D", "", str(y or ""))),
                                      ("price", flat(m.get("price")), i.get("price"), lambda x, y: money_text(x) == money_text(y))):
                if want in (None, ""): continue
                ok = bool(eq(want, have)); out[k].append((name, ok)); ok or fails.append((name, k, want, have))
        total = t.get("total") or {}; want = flat((total[0] if isinstance(total, list) else total).get("total_price"))
        if want: ok = money_text(want) == money_text(got.get("total")); out["total"].append((name, ok)); ok or fails.append((name, "total", want, got.get("total")))
    return out, fails


def show(pages, sec, n):
    vs = [v for p in pages for v in p["values"]]; print(f"{len(pages)} of {n} pages, {sum(len(p['rows']) for p in pages)} rows, {len(vs)} printed values;", "seconds a page:", {k: round(sum(v) / len(v), 1) for k, v in sec.items()})
    for l in ("fair", "poor", "bad"): x = [v for v in vs if v["level"] == l]; x and print(f"  {l}: {sum(not v['ok'] for v in x)} of {len(x)} values wrong or blank")
    for f in (*CELLS, *HEAD): x = [v for v in vs if v["field"] == f]; print(f"  {f}: {sum(v['ok'] for v in x)}/{len(x)}", end="")
    print()
    for name, ways in WAYS + [("only " + a, w) for a, w in ALONE]:
        t = tally(pages, ways); print(f"{name:62} silent {t['silent']:3} ({t['silent_ci'][0]:.1%}-{t['silent_ci'][1]:.1%})  asked {t['asked']:3} = {t['asked'] / t['values']:.1%}, needless {t['needless']:3}  failed missed {len(t['missed'])}/{t['failed']}  wrongly stopped {t['stopped']}/{t['good']}")


if __name__ == "__main__":
    pages, sec, n = score_set(sys.argv[1], *sys.argv[2:3]); show(pages, sec, n)
    for p in pages:
        for v in p["values"]:
            if not v["ok"]: print(f"  {p['page']} {p['level']} row {v['sr']} {v['field']}: printed {v['printed']!r}, read {v['read']!r}, asked by {sorted(v['asked']) or 'NOBODY'}")
        for r in p["extra"]: print(f"  {p['page']} INVENTED ROW {r}")
