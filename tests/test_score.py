"""The evaluation's scorer, checked on replies whose mistakes are known because they were planted here."""
import copy, json, pathlib, sys
import pytest
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "eval"))
import score as s

KEY = json.loads((ROOT / "bills/eval_practice/answers.json").read_text(encoding="utf-8")); NAME = "practice_001.jpg"; TRUTH = KEY[NAME]

@pytest.fixture(scope="module")
def failed(): return s.List()

def reply(t): return {"doc_type": "purchase_bill", **{h: t[h] for h in s.HEAD}, "rows": [{"sr": str(r["sr"]), **{c: r[c] for c in s.CELLS}} for r in t["rows"]], "complete": True}
def big(t): return {r["sr"]: {f: r[f] for f in s.closer.FIELDS} for r in t["rows"]}
def wrong(p): return {(v["sr"], v["field"]): v["asked"] for v in p["values"] if not v["ok"]}

def test_perfect_replies_have_no_errors_and_miss_nothing(failed):
    pages = [s.score_page(n, t, reply(t), reply(t), big(t), failed) for n, t in KEY.items()]
    for _, ways in s.WAYS + s.ALONE: t = s.tally(pages, ways); assert (t["wrong"], t["silent"], t["missed"], t["stopped"]) == (0, 0, [], 0) and t["failed"] == sum(r["failed"] for p in KEY.values() for r in p["rows"])
    assert s.tally(pages, s.WAYS[1][1])["asked"] == 0 and sum(len(p["values"]) for p in pages) == sum(len(t["rows"]) * 6 + 4 for t in KEY.values())

def test_each_slip_is_credited_to_the_evidence_that_saw_it(failed):
    g = reply(TRUTH); rows = g["rows"]; rows[0]["batch"] = "XX11"; rows[1]["qty"] = "77"; rows[3]["expiry"] = "11/21"; rows[5]["product"] = None; rows[6]["product"] = "Cetirizlne Tablets 10mg"
    w = wrong(s.score_page(NAME, TRUTH, g, None, big(TRUTH), failed))
    assert w == {(1, "batch"): {"zoom"}, (2, "qty"): {"maths"}, (4, "expiry"): {"maths", "zoom"}, (6, "product"): {"blank"}, (7, "product"): {"list", "zoom"}}
    assert wrong(s.score_page(NAME, TRUTH, g, reply(TRUTH), None, failed))[(1, "batch")] == {"twice"}
    assert wrong(s.score_page(NAME, TRUTH, g, None, None, failed))[(1, "batch")] == set()                     # nobody saw it: a silent error

def test_a_skipped_row_is_six_wrong_values_unless_the_numbering_shows_it(failed):
    g = reply(TRUTH); del g["rows"][4]; w = wrong(s.score_page(NAME, TRUTH, g, None, None, failed)); assert len(w) == 6 and all("maths" in a for a in w.values())
    g = reply(TRUTH); del g["rows"][-1]; w = wrong(s.score_page(NAME, TRUTH, g, None, None, failed)); assert len(w) == 6 and not any(w.values())      # the last row leaves no gap: silent

def test_a_missed_failed_batch_is_counted(failed):
    i = next(i for i, r in enumerate(TRUTH["rows"]) if r["failed"]); g = reply(TRUTH); g["rows"][i]["batch"] = "QQ00001"; p = [s.score_page(NAME, TRUTH, g, None, None, failed)]
    assert [r["sr"] for r in s.tally(p, {"blank", "maths", "fits", "list"})["missed"]] == [i + 1]
    p = [s.score_page(NAME, TRUTH, g, reply(TRUTH), None, failed)]; assert s.tally(p, {"blank", "twice"})["missed"] == []

def test_an_invented_row_is_reported(failed):
    g = reply(TRUTH); g["rows"].insert(2, {"sr": "99", "product": "Zzzz", "batch": "00", "expiry": "01/30", "qty": "1", "rate": "1", "amount": "1"}); p = s.score_page(NAME, TRUTH, g, None, None, failed); assert len(p["extra"]) == 1 and not wrong(p)

@pytest.mark.parametrize("f,a,b,want", [("batch", "KI-24923", "ki24923", True), ("batch", "KI24923", "KI24928", False), ("expiry", "05/29", "May-2029", True), ("rate", "190.80", "190.8", True), ("qty", "10+1", "10", False), ("product", "Calpol 650 Tab", "CALPOL 650 TAB", True), ("product", "Calpol 650 Tab", "Calpol 500 Tab", False), ("total", None, "5", False)])
def test_what_counts_as_the_same_value(f, a, b, want): assert s.same(f, a, b) is want

@pytest.mark.parametrize("a,b,same", [("25.000", "Rp 25,000", True), ("1.500", "15.000", False), ("25000.00", "25000", True)])
def test_receipt_money(a, b, same): assert (s.money_text(a) == s.money_text(b)) is same


def test_causes_are_told_apart():
    import after
    row = {"product": "Dolo 650", "batch": "AB1O5", "rate": "10.00", "qty": "5", "amount": "50.00", "expiry": "01/28"}; other = {**row, "product": "Zincovit", "batch": "ZX99"}
    H = {"p": {"1": {"mrp": "14.20", "mfg": "SMP", "row": row}, "2": {"mrp": "9.00", "mfg": "XYZ", "row": other}}}
    why = lambda f, read, **k: after.cause({"field": f, "sr": "1", "printed": row[f], "read": read, "skipped": False, **k}, "p", H)
    assert why("batch", "SMP") == why("batch", "XYZ") == "Maker code taken as the batch number" and why("rate", "14.2") == "MRP taken as the rate"
    assert why("batch", "AB105").startswith("Batch number: look-alikes") and why("batch", "ZX99") == "Value from another row" and why("batch", "AB777") == "Batch number: other misread"
    assert why("qty", None) == "Left blank" and why("qty", None, skipped=True) == "Row skipped"


def test_drawing_the_pages_again_gives_the_same_answers():
    import after
    assert len(after.hidden("test")) == 36 and len(after.hidden("practice")) == 8


@pytest.mark.skipif(not pathlib.Path("/System/Library/Fonts/Supplemental/Arial Narrow.ttf").exists(), reason="drawing the pages again needs the fonts of a Mac")
@pytest.mark.parametrize("which", ["practice", "test", "test2"])
def test_kept_columns_are_the_drawn_ones(which):
    import after
    assert {p: {n: {k: v for k, v in x.items() if k != "row"} for n, x in rows.items()} for p, rows in after.hidden(which).items()} == after.redraw(which)
