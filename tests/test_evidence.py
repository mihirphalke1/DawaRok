import datetime
from decimal import Decimal
import pytest
from common import check_row
from app import evidence as ev
TODAY = datetime.date(2026, 12, 25)

def row(**k): return {"id": 1, "sr": "1", "product": "Cetirizine Tablets 10mg", "batch": "AB12345", "expiry": "08/28", "qty": "20", "rate": "10.00", "amount": "200.00", "confirmed": {}, **k}
def kinds(r): return {d["grp"]: [x["kind"] for x in d["reasons"]] for d in ev.row_doubts(r, lambda x: check_row(x, []), TODAY)}

@pytest.mark.parametrize("s,want", [("10", (10, 0)), ("10+1", (10, 1)), (" 10 + 2 ", (10, 2)), ("10.00", (10, 0)), ("0", None), ("", None), (None, None), ("-5", None), ("1O", None), ("10.5", None)])
def test_quantity(s, want): assert ev.quantity(s) == want

@pytest.mark.parametrize("s,want", [("1,284.20", "1284.20"), ("₹ 95", "95"), ("Rs. 95.50", "95.50"), ("95/-", "95"), ("abc", None), ("NaN", None), (None, None)])
def test_money(s, want): assert ev.money(s) == (Decimal(want) if want else None)

def test_clean_row_raises_nothing(): assert kinds(row()) == {}
def test_free_strips_use_billed_quantity(): assert kinds(row(qty="20+2")) == {}
def test_rate_rounding_is_allowed(): assert kinds(row(qty="30", rate="3.33", amount="100.00")) == {}

@pytest.mark.parametrize("change,want", [
    ({"amount": "220.00"}, {"qty": ["maths"]}), ({"qty": "28"}, {"qty": ["maths"]}), ({"rate": None}, {"qty": ["unread"]}), ({"qty": "2O"}, {"qty": ["maths"]}),
    ({"batch": None}, {"batch": ["unread"]}), ({"batch": "NIL"}, {"batch": ["unread"]}), ({"product": None}, {"product": ["unread"]}),
    ({"expiry": None}, {"expiry": ["unread"]}), ({"expiry": "13/2028"}, {"expiry": ["expiry"]}), ({"expiry": "11/26"}, {"expiry": ["expiry"]}), ({"expiry": "08/2048"}, {"expiry": ["expiry"]}),
    ({"expiry": "12/26"}, {}), ({"batch": "", "expiry": ""}, {})])                  # this month is not expired; '' = a person said none is printed
def test_each_kind_of_doubt(change, want): assert kinds(row(**change)) == want

def test_serial_gaps():
    f = lambda *s: ev.missing_serials([{"sr": x} for x in s])
    assert f("1", "2", "4") == [3] and f("2.", "3)", "4") == [1] and f("15", "16", "18") == [17] and f("1", "2") == [] and f(None, None) == []

def test_total_check_allows_round_off_only():
    bill = {"doc_type": "purchase_bill", "distributor": "X", "bill_no": "1", "bill_date": "01/12/2026", "confirmed": {}}
    g = lambda t: [d["grp"] for d in ev.bill_doubts({**bill, "total": t}, [row()], True, TODAY)]
    assert g("200") == g("200.60") == [] and g("224.00") == ["total"] and g(None) == ["total"]


def test_a_batch_number_without_a_digit_is_asked_about():
    """The first test: Patram gave the maker's code, like SMP, as the batch number."""
    from app import evidence as ev
    r = {"id": 1, "sr": "1", "product": "Losartan Tablets 50mg", "batch": "SMP", "expiry": "01/2029", "qty": "2", "rate": "1", "amount": "2", "confirmed": {}}; ask = lambda b: [k["kind"] for d in ev.row_doubts({**r, "batch": b}, lambda _: ("NOT_LISTED", "", None), __import__("datetime").date(2026, 12, 28), frozenset(), {}) if d["grp"] == "batch" for k in d["reasons"]]
    assert ask("SMP") == ["nodigit"] and ask("SMP1") == [] and ask("A-B") == ["nodigit"] and ask("") == []


def test_a_page_with_no_second_look_says_so(db, page, monkeypatch):
    from app import reader, store
    monkeypatch.setattr(reader, "live", lambda: True); monkeypatch.setattr(store, "row_outlines", lambda *_: {})
    monkeypatch.setattr(reader.rb, "ask", lambda *_: ('{"doc_type": "purchase_bill", "distributor": "SAMPLE PHARMA DISTRIBUTORS", "bill_no": "1", "bill_date": "01/11/2026", "total": "2.00", "rows": [{"sr": "1", "product": "Losartan Tablets 50mg", "batch": "AB12", "expiry": "01/2029", "qty": "2", "rate": "1", "amount": "2"}]}', 1.0))
    b = store.add_page(db, page("bill001_clean")); assert b["second"] == "none" and [d["grp"] for d in b["doubts"]] == ["unseen"]
    b = store.settle(db, b["id"], b["doubts"][0]["key"]); assert b["doubts"] == [] and store.save(db, b["id"])["status"] == "saved"
