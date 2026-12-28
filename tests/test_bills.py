import collections, json, threading
import pytest
from common import clean_batch, clean_name, month_year
from app import base, reader, stock, store
from app.demo import answer as finish
from app.pretend import HEAD

EXPECT = {  # every question each page should raise: the planted mistakes, and batches one character from the failed list
    "bill001_clean": {"3:qty", "8:batch", "6:batch", "total"}, "bill001_dirty": {"3:qty", "8:batch", "6:batch", "11:expiry"},
    "bill002_clean": {"missing:7", "5:batch", "total"}, "bill002_dirty": {"missing:7", "5:batch", "2:qty", "total"},
    "bill003_clean": {"4:expiry", "2:batch"}, "bill003_dirty": {"4:expiry", "2:batch", "bill_no"},
    "bill004_clean": {"total"}, "bill004_dirty": {"total"}, "bill005_clean": set(), "bill005_dirty": {"6:product"}}

def names(b): return {f"{d['sr']}:{d['grp']}" if d["row_id"] else d["grp"] for d in b["doubts"]}

@pytest.mark.parametrize("name", EXPECT)
def test_questions_match_the_planted_mistakes(db, page, name):
    b = store.add_page(db, page(name)); assert names(b) == EXPECT[name] and b["source"] == "pretend" and b["synthetic"]

def test_unsure_means_not_in_stock(db, page):
    b = store.add_page(db, page("bill001_clean"))
    with pytest.raises(store.Problem) as e: store.save(db, b["id"])
    assert e.value.code == "open" and stock.search(db)["lots"] == []

def test_stock_equals_the_printed_bills(db, page, key):
    want = collections.Counter()
    for i in range(1, 6):
        name = f"bill{i:03d}_clean"; truth = key[name + ".png"]; b = finish(db, store.add_page(db, page(name)), truth, HEAD[name[:7]]); store.save(db, b["id"])
        for t in truth: want[(clean_name(t["product"]), clean_batch(t["batch"]), "%d-%02d" % month_year(t["expiry"]))] += t["qty"]
    got = {(clean_name(l["product"]), clean_batch(l["batch"]), l["expiry"]): l["left"] for l in stock.search(db)["lots"]}
    assert got == dict(want) and sum(got.values()) == sum(t["qty"] for i in range(1, 6) for t in key[f"bill{i:03d}_clean.png"])
    for l in stock.search(db)["lots"]: assert sum(s["qty"] for s in l["sources"]) == l["left"]       # every number opens its bill

def test_failed_batches_go_on_hold_and_only_those(db, page, key):
    for i in range(1, 6): n = f"bill{i:03d}_clean"; store.save(db, finish(db, store.add_page(db, page(n)), key[n + ".png"], HEAD[n[:7]])["id"])
    held = {clean_batch(l["batch"]) for l in stock.search(db)["lots"] if l["state"] == "held"}
    assert held == {t["batch"] for i in range(1, 6) for t in key[f"bill{i:03d}_clean.png"] if t["failed"]}

def test_saving_twice_counts_once_even_at_the_same_moment(db, page):
    b = store.add_page(db, page("bill005_clean")); res = []
    def go():
        c = base.connect()
        try: store.save(c, b["id"]); res.append("ok")
        except store.Problem as e: res.append(e.code)
        finally: c.close()
    ts = [threading.Thread(target=go) for _ in range(6)]; [t.start() for t in ts]; [t.join() for t in ts]
    assert sorted(res) == ["ok"] + ["saved"] * 5 and db.execute("SELECT COUNT(*) FROM movements").fetchone()[0] == 10

def test_same_photo_opens_the_same_bill(db, page):
    a, b = store.add_page(db, page("bill005_clean")), store.add_page(db, page("bill005_clean")); assert a["id"] == b["id"] and b["already"]

def test_second_photo_of_a_saved_bill_is_stopped(db, page, key):
    store.save(db, store.add_page(db, page("bill005_clean"))["id"]); before = stock.search(db)
    b = finish(db, store.add_page(db, page("bill005_dirty")), key["bill005_dirty.png"], HEAD["bill005"])
    with pytest.raises(store.Problem) as e: store.save(db, b["id"])
    assert e.value.code == "same_bill" and stock.search(db) == before
    store.save(db, b["id"], another_page=True); assert sum(l["left"] for l in stock.search(db)["lots"]) == 2 * sum(l["left"] for l in before["lots"])

def test_a_failure_halfway_saves_nothing(db, page, monkeypatch):
    b = store.add_page(db, page("bill005_clean")); real, n = store.clean_batch, [0]
    def boom(s):
        n[0] += 1
        if n[0] > 12: raise RuntimeError("power cut")
        return real(s)
    monkeypatch.setattr(store, "clean_batch", boom)
    with pytest.raises(RuntimeError): store.save(db, b["id"])
    assert db.execute("SELECT COUNT(*) FROM movements").fetchone()[0] == 0 and store.view(db, b["id"])["status"] == "draft"

def test_keeping_an_odd_value_is_allowed_and_recorded(db, page):
    b = store.add_page(db, page("bill001_clean")); d = next(d for d in b["doubts"] if d["grp"] == "qty")
    b = store.settle(db, b["id"], d["key"]); assert "3:qty" not in names(b)
    assert [r["outcome"] for r in db.execute("SELECT outcome FROM doubts WHERE grp = 'qty'")] == ["kept"]
    assert next(r for r in b["rows"] if r["sr"] == "3")["amount"] == "1284.20"

def test_fixing_the_cause_clears_the_total(db, page, key):
    b = store.add_page(db, page("bill002_clean")); t = next(t for t in key["bill002_clean.png"] if t["sr"] == 7)
    b = store.add_row(db, b["id"], "7", {f: str(t[f]) for f in store.CELLS}); assert names(b) == {"5:batch"} and [r["sr"] for r in b["rows"]] == [str(i) for i in range(1, 13)]
    assert {r["grp"]: r["outcome"] for r in db.execute("SELECT * FROM doubts")} == {"batch": "open", "missing:7": "changed", "total": "cleared"}

def test_unusable_answers_are_refused_and_change_nothing(db, page):
    b = store.add_page(db, page("bill001_clean")); d = next(d for d in b["doubts"] if d["sr"] == "8")
    for v in (None, {"batch": "--"}):
        if v is None:
            with pytest.raises(store.Problem): store.settle(db, b["id"], d["key"], None)
        else:
            with pytest.raises(store.Problem): store.settle(db, b["id"], d["key"], v)
    assert store.view(db, b["id"])["doubts"] == b["doubts"]
    b = store.settle(db, b["id"], d["key"], {"batch": ""}); assert "8:batch" not in names(b) and next(r for r in b["rows"] if r["sr"] == "8")["list"]["status"] == "UNREAD"

def test_typing_a_failed_batch_number_is_caught(db, page):
    b = store.add_page(db, page("bill001_clean")); d = next(d for d in b["doubts"] if d["sr"] == "6")
    b = store.settle(db, b["id"], d["key"], {"batch": "S635001"}); assert next(r for r in b["rows"] if r["sr"] == "6")["list"]["status"] == "STOP"

def test_saved_bills_cannot_change(db, page):
    b = store.add_page(db, page("bill005_clean")); store.save(db, b["id"]); rid = b["rows"][0]["id"]
    for f in (lambda: store.edit_row(db, b["id"], rid, {"qty": "999"}), lambda: store.remove_row(db, b["id"], rid), lambda: store.discard(db, b["id"]), lambda: store.add_row(db, b["id"], "99", {})):
        with pytest.raises(store.Problem) as e: f()
        assert e.value.code == "saved"

def test_header_can_be_corrected(db, page):
    b = store.add_page(db, page("bill005_clean")); b = store.edit_header(db, b["id"], {"bill_no": "T1-0O5", "bill_date": "20/11/2026"}); assert (b["bill_no"], b["bill_date"], b["doubts"]) == ("T1-0O5", "20/11/2026", [])
    with pytest.raises(store.Problem): store.edit_header(db, b["id"], {"distributor": " "})

def test_a_discarded_draft_can_be_added_again(db, page):
    b = store.add_page(db, page("bill001_clean")); store.discard(db, b["id"]); assert store.recent(db) == [] and names(store.add_page(db, page("bill001_clean"))) == EXPECT["bill001_clean"]

def test_unknown_page_without_patram_is_an_honest_error(db, page):
    from io import BytesIO; from PIL import Image
    f = BytesIO(); Image.new("RGB", (300, 300), "white").save(f, "PNG")
    with pytest.raises(store.Problem) as e: store.add_page(db, f.getvalue())
    assert e.value.code == "not_connected" and store.recent(db) == []
    with pytest.raises(store.Problem) as e: store.add_page(db, b"not a picture")
    assert e.value.code == "bad_file"

def test_live_patram_is_used_once_and_never_mixed_with_pretend(db, page, monkeypatch):
    calls = []; monkeypatch.setattr(reader, "live", lambda: True)
    def ask(path, prompt): calls.append(prompt); return '{"doc_type":"purchase_bill","distributor":"A","bill_no":"1","bill_date":"01/12/2026","rows":[{"sr":1,"product":"X","batch":"B1234","expiry":"01/28","qty":2,"rate":"5.00","amount":"10.00"}],"total":"10.00"}', 1.5
    monkeypatch.setattr(reader.rb, "ask", ask); b = store.add_page(db, page("bill001_clean")); assert b["source"] == "patram" and len(b["rows"]) == 1 and b["rows"][0]["qty"] == "2"
    store.discard(db, b["id"]); store.add_page(db, page("bill001_clean")); assert calls == [reader.PROMPT]
    def fail(*_): raise TimeoutError()
    monkeypatch.setattr(reader.rb, "ask", fail)
    with pytest.raises(store.Problem) as e: store.add_page(db, page("bill002_clean"))
    assert e.value.code == "read_failed"                                      # a pretend reply exists for this page, and must not be used

def test_a_store_may_delete_the_sample_bills(db, page, monkeypatch, tmp_path):
    raw = json.dumps({"doc_type": "purchase_bill", "distributor": "New Seller", "rows": [{"sr": "1", "product": "Cetirizine Tablets 10mg", "batch": "AB123", "expiry": "08/2028", "qty": "10", "rate": "2.00", "amount": "20.00"}], "total": "20.00"})
    monkeypatch.setattr(reader, "live", lambda: True); monkeypatch.setattr(reader.rb, "ask", lambda *a, **k: (raw, 1.0))
    photo = page("bill002_clean"); monkeypatch.setattr(store, "ROOT", tmp_path); store.samples.cache_clear()
    try: b = store.add_page(db, photo); assert b["source"] == "patram" and len(b["rows"]) == 1 and store.list_samples(db) == []
    finally: store.samples.cache_clear()


def test_a_typed_slip_is_asked_about_once_more(db, page):
    """Typing 2820 for 20 must not reach stock in silence. Saying it is printed like that is still allowed."""
    b = store.add_page(db, page("bill001_dirty")); row = lambda b, sr: next(r for r in b["rows"] if r["sr"] == sr); find = lambda b, k: next((d for d in b["doubts"] if d["sr"] and f"{d['sr']}:{d['grp']}" == k), None)
    b = store.settle(db, b["id"], find(b, "3:qty")["key"], {"qty": "2820", "rate": "63.21", "amount": "1264.20"}); d = find(b, "3:qty"); assert d and "2820" in d["reasons"][0]["text"] and row(b, "3")["qty"] == "2820"
    assert find(store.settle(db, b["id"], d["key"]), "3:qty") is None                                  # they looked again and kept it
    b = store.settle(db, b["id"], find(b, "11:expiry")["key"], {"expiry": "05/2021"}); d = find(b, "11:expiry"); assert "already expired" in d["reasons"][0]["text"]
    b = store.settle(db, b["id"], d["key"], {"expiry": row(b, "10")["expiry"]}); assert find(b, "11:expiry") is None
    b = store.settle(db, b["id"], find(b, "6:batch")["key"], {"batch": "S635007"}); d = find(b, "6:batch"); assert d and row(b, "6")["list"]["status"] == "CHECK"      # typed, and still one character from S635001
    assert find(store.settle(db, b["id"], d["key"]), "6:batch") is None

def test_a_typed_total_that_does_not_add_up_is_asked_about_once_more(db, page):
    b = store.add_page(db, page("bill001_dirty")); old = b["total"]; total = lambda b: next((d for d in b["doubts"] if d["grp"] == "total"), None)
    b = store.edit_header(db, b["id"], {"total": "99"}); assert total(b); b = store.settle(db, b["id"], total(b)["key"]); assert total(b) is None
    b = store.edit_header(db, b["id"], {"total": old}); assert total(b) is None and b["total"] == old


FIRST = json.loads((base.ROOT / "reads/dev/bill002_clean.json").read_text(encoding="utf-8"))["raw"]       # a real Patram reply
def looks(monkeypatch, change):
    """Patram's answers: the saved real reply for the page, and for the enlarged rows the same values with `change` applied."""
    calls = []; monkeypatch.setattr(reader, "live", lambda: True); rows = [{k: str(r[k]) for k in ("sr", "product", "batch", "expiry")} for r in reader.parse_page(FIRST)["rows"]]
    for r in rows: r.update(change.get(r["sr"], {}))
    def ask(path, prompt):
        calls.append(prompt)
        if prompt == reader.PROMPT: return FIRST, 1.0
        n = calls.count(prompt); return json.dumps(rows[(n - 1) * 6: n * 6]), 0.5
    monkeypatch.setattr(reader.rb, "ask", ask); return calls

def test_the_second_look_only_adds_questions_and_runs_once(db, page, monkeypatch):
    calls = looks(monkeypatch, {"4": {"batch": "ZZ999"}}); b = store.add_page(db, page("bill002_clean")); assert b["second"] == "waiting"; before = {r["sr"]: r["batch"] for r in b["rows"]}; had = {d["key"] for d in b["doubts"]}
    b = store.second_look(db, b["id"]); assert b["second"] == "done" and calls.count(reader.closer.PROMPT) == 2 and {r["sr"]: r["batch"] for r in b["rows"]} == before
    new = [d for d in b["doubts"] if any(r["kind"] == "closer" for r in d["reasons"])]; assert [(d["sr"], d["grp"], d["reasons"][-1]["text"]) for d in new] == [("4", "batch", "Enlarged, it reads “ZZ999”")] and had <= {d["key"] for d in b["doubts"]}
    kept = store.settle(db, b["id"], new[0]["key"]); assert not any(r["kind"] == "closer" for d in kept["doubts"] for r in d["reasons"])
    store.second_look(db, b["id"]); store.discard(db, b["id"]); assert store.add_page(db, page("bill002_clean"))["second"] == "done" and calls.count(reader.closer.PROMPT) == 2      # saved replies are reused

def test_a_bill_is_not_saved_in_silence_without_its_second_look(db, page, monkeypatch):
    looks(monkeypatch, {}); b = store.add_page(db, page("bill002_clean")); monkeypatch.setattr(reader.rb, "ask", lambda *_: (_ for _ in ()).throw(TimeoutError()))
    b = store.second_look(db, b["id"]); assert b["second"] == "failed" and len(b["rows"]) == 12
    blank = {"distributor": "Demo", "bill_no": "7", "bill_date": "01/12/2026"}                             # that reply came from an older prompt, without the bill's heading
    while b["doubts"]: d = b["doubts"][0]; b = store.settle(db, b["id"], d["key"], {d["grp"]: blank[d["grp"]]} if d["grp"] in blank else None)
    with pytest.raises(store.Problem) as e: store.save(db, b["id"])
    assert e.value.code == "second_look" and store.save(db, b["id"], without_second=True)["status"] == "saved"

def test_a_pretend_read_never_gets_a_second_look(db, page): b = store.add_page(db, page("bill001_dirty")); assert b["second"] == "none" == store.second_look(db, b["id"])["second"]


def test_the_first_bill_from_a_seller_is_asked_about_once(db, page):
    db.execute("DELETE FROM distributors"); db.commit(); b = store.add_page(db, page("bill005_clean")); assert [(d["grp"], d["reasons"][0]["kind"]) for d in b["doubts"]] == [("distributor", "seller")]
    with pytest.raises(store.Problem): store.save(db, b["id"])
    b = store.settle(db, b["id"], "bill:distributor"); assert b["doubts"] == []; store.save(db, b["id"])
    b = store.add_page(db, page("bill001_clean")); assert b["distributor"] == "SAMPLE PHARMA DISTRIBUTORS" and not any(d["grp"] == "distributor" for d in b["doubts"])      # known now

def test_the_buyer_read_as_the_seller_is_caught(db, page):
    b = store.add_page(db, page("bill005_clean")); assert b["doubts"] == []
    b = store.edit_header(db, b["id"], {"distributor": "Sample Hospital Store"}); assert b["doubts"] == []      # a person typed it, so it is not questioned
    db.execute("UPDATE bills SET distributor = 'Sample Hospital Store', confirmed = '{}' WHERE id = ?", (b["id"],)); db.commit(); b = store.view(db, b["id"]); d = b["doubts"][0]
    assert d["fields"] == ["distributor"] and "not the buyer" in d["reasons"][0]["text"]
    b = store.settle(db, b["id"], d["key"], {"distributor": "A SELLER NEVER SEEN BEFORE"}); assert b["doubts"] == [] and b["distributor"] == "A SELLER NEVER SEEN BEFORE"      # typed from the paper: not asked twice
