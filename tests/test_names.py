import pytest
from app import reader, store
from app.names import near_known

@pytest.mark.parametrize("name,want", [
    ("Amiodipine Tablets 5mg", [("AMIODIPINE", "AMLODIPINE")]), ("Amlod1pine Tablets 5mg", [("AMLOD1PINE", "AMLODIPINE")]), ("Paracetam0l Syrup", [("PARACETAM0L", "PARACETAMOL")]),
    ("Amlodipine Tablets 5mg", []), ("Amoxicillin Capsules 500mg", []), ("Amoxycillin Capsules 500mg", []), ("Vitamins Syrup", []), ("PANTOPRAZOLE40MG", []),
    ("Zyqtrova Forte 10", []), ("ORS Powder 21g", []), ("", []), (None, [])])
def test_only_a_near_miss_is_asked_about(name, want): assert near_known(name) == want

def test_a_name_already_in_stock_is_not_asked_about(): assert near_known("Amiodipine Tablets 5mg", frozenset({"AMIODIPINE"})) == []

def test_no_question_on_any_printed_practice_name(key): assert [r["product"] for rows in key.values() for r in rows if near_known(r["product"])] == []

def test_the_question_never_changes_the_name(db, page, monkeypatch):
    """The real misread from the practice pages: asked about, kept as read, settled by a person, and not asked again once in stock."""
    real = reader.read_page
    def misread(path, sha): d = real(path, sha); return {**d, "raw": d["raw"].replace("Amlodipine", "Amiodipine")}
    monkeypatch.setattr(reader, "read_page", misread)
    b = store.add_page(db, page("bill002_clean")); row = b["rows"][0]; d = next(d for d in b["doubts"] if d["grp"] == "product")
    assert row["product"] == "Amiodipine Tablets 5mg" and d["row_id"] == row["id"] and [r["kind"] for r in d["reasons"]] == ["name"]
    b = store.settle(db, b["id"], d["key"])
    assert b["rows"][0]["product"] == "Amiodipine Tablets 5mg" and not [d for d in b["doubts"] if d["grp"] == "product"]
