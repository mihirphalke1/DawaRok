"""The enlarged second look: a difference asks a person, and it never changes a value by itself."""
import datetime, json

import pytest

from app import closer, evidence as ev

ROW = {"id": 1, "sr": "2", "product": "Cetirizine Tablets 10mg", "batch": "KI-24923", "expiry": "12/28", "qty": "10", "rate": "10.00", "amount": "100.00", "confirmed": {}}
BILL = {"doc_type": "purchase_bill", "distributor": "A", "bill_no": "1", "bill_date": "01/12/2026", "total": "100.00", "confirmed": {}}
OK = lambda r: ("NOT_LISTED", "", None)
ask = lambda second, row=ROW, bill=BILL: [(d["row_id"], d["grp"], [r["text"] for r in d["reasons"]]) for d in ev.find_doubts(bill, [{**row, "sr": "1", "id": 0}, row], True, OK, datetime.date(2026, 12, 27), second=second) if d["grp"] != "total"]
SAME = {"product": "CETIRIZINE TABLETS 10MG", "batch": "ki24923", "expiry": "Dec-2028"}


def test_the_same_value_written_another_way_asks_nothing(): assert ask({1: SAME, 2: SAME}) == []
def test_a_blank_second_look_proves_nothing(): assert ask({2: {"product": None, "batch": None, "expiry": None}}) == [] == ask({})


@pytest.mark.parametrize("f,v", [("batch", "KI-24928"), ("expiry", "12/26"), ("product", "Betadine Ointment 20g")])
def test_a_difference_asks_about_that_value_only(f, v): assert ask({2: {**SAME, f: v}}) == [(1, f, [f"Enlarged, it reads “{v}”"])]


def test_an_answer_is_remembered_until_the_value_or_the_evidence_changes():
    second = {2: {**SAME, "batch": "KI-24928"}}; d = next(d for d in ev.find_doubts(BILL, [ROW], True, OK, datetime.date(2026, 12, 27), second=second) if d["grp"] == "batch")
    kept = {**ROW, "confirmed": {"batch": d["sig"]}}
    assert ask(second, kept) == [] and ask({2: {**SAME, "batch": "KI-24925"}}, kept) != []


def test_a_last_row_the_first_read_left_out_is_asked_about(): assert ask({1: SAME, 2: SAME, 3: SAME}) == [(None, "missing:3", ["Row 3 was not read at first. It shows in the enlarged rows"])]


def test_replies_are_read_leniently_and_a_number_seen_twice_is_dropped():
    raws = ['```json\n[{"sr": 1, "product": "A", "batch": 5099, "expiry": ""}, {"sr": "2.", "batch": "X1"}]\n```', '[{"sr": "3", "batch": "Y"}, {"sr": "3", "batch": "Z"}, {"batch": "no number"}, 7', None, "Sorry"]
    assert closer.parse(raws) == {1: {"product": "A", "batch": "5099", "expiry": None}, 2: {"product": None, "batch": "X1", "expiry": None}}
