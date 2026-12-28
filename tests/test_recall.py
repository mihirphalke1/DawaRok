import csv, io, random, sqlite3, uuid
import pytest
from common import check_row, clean_batch, load_failed
from app import base, lists, recall, reader, stock, store
from app.base import Problem

def rid(): return uuid.uuid4().hex
def sample(*months): return [r for r in lists.read_csv(lists.SAMPLE) if not months or r["month"] in months]
def as_csv(rows): f = io.StringIO(); w = csv.DictWriter(f, lists.COLS); w.writeheader(); w.writerows(rows); return f.getvalue().encode()
def state(db): return {l["batch"]: l["state"] for l in stock.search(db, finished=True)["lots"] if l["state"]}

def test_same_answers_as_the_plain_matching_rules():
    rows = lists.read_csv(lists.FULL if lists.FULL.exists() else lists.SAMPLE)[-1500:]; f = lists.FailedList(rows, [{"source": "sample", "loaded_at": ""}])
    if not lists.FULL.exists(): assert f.rows == load_failed(lists.SAMPLE)
    R = random.Random(5); some = [r for r in f.rows if len(r["key"]) > 2]
    for _ in range(150):
        r = R.choice(some); b = list(r["key"]); k = R.randrange(4)
        if k == 1: b[R.randrange(len(b))] = R.choice("0123456789OISB")
        if k == 2: b.pop(R.randrange(len(b)))
        if k == 3: b.insert(R.randrange(len(b)), R.choice("0123456789"))
        x = {"product": R.choice([r["product"], "Cetirizine Tablets"]), "batch": "".join(b), "expiry": R.choice([r["expiry"], "01/2031", None])}; assert f.check(x) == check_row(x, f.rows)

def test_new_list_finds_batches_already_bought_and_issued(demo):
    before = state(demo); assert before == {"SST25006": "held", "25460922": "held"}                        # listed in August, so caught when the bills were added
    out = recall.load_file(demo, "sep.csv", as_csv(sample("SEP-2026")))
    assert (out["failed"], out["rechecked"], out["added"]) == (4, demo.execute("SELECT COUNT(*) FROM lots").fetchone()[0], 38) and out["list"]["up_to"] == "Sep 2026"
    s = state(demo); assert {b for b, v in s.items() if v == "held"} == {"SST25006", "25460922", "NON09", "4660", "LOP25014", "VT260343"}
    assert {b for b, v in s.items() if v == "look"} == {"S635081", "T26H297", "NON89"} and out["close"] == 3
    t = stock.trail(demo, next(l["id"] for l in stock.search(demo)["lots"] if l["batch"] == "NON09"))
    assert (t["received"], t["left"]) == (20, 7) and {p["name"]: p["net"] for p in t["places"]} == {"Ward A": 6, "Emergency": 4, "Ward B": 3} and t["moves"][0]["bill_no"] == "T1-002"

def test_batches_that_left_the_store_are_still_found(demo):
    l = next(l for l in stock.search(demo, finished=True)["lots"] if l["batch"] == "LOP25014"); assert l["left"] == 0        # the front counter took all of it
    recall.load_file(demo, "sep.csv", as_csv(sample("SEP-2026"))); m = next(m for m in recall.overview(demo)["matches"] if m["failed_batch"] == "LOP25014"); assert (m["lot"]["left"], m["lot"]["out"], m["decision"]) == (0, l["received"], "hold")
    r = stock.search(demo); assert "LOP25014" in {x["batch"] for x in r["lots"]} and r["total"] == len(r["lots"]) and r["total"] + r["finished"] == len(stock.search(demo, finished=True)["lots"])      # still out at a ward, so never "finished"
    assert all(x["left"] or x["state"] for x in r["lots"])

def test_wards_can_send_back_a_held_batch_but_not_get_more(demo):
    recall.load_file(demo, "sep.csv", as_csv(sample("SEP-2026"))); l = next(l for l in stock.search(demo)["lots"] if l["batch"] == "NON09"); w = stock.trail(demo, l["id"])["places"][0]
    assert stock.give_back(demo, l["id"], w["net"], w["id"], rid())["left"] == 13
    with pytest.raises(Problem) as e: stock.issue(demo, l["id"], 1, "Ward A", rid())
    assert e.value.code == "held"

def test_loading_again_asks_nothing_twice(demo):
    data = as_csv(sample("SEP-2026")); recall.load_file(demo, "a.csv", data); m = next(m for m in recall.overview(demo)["matches"] if m["decision"] == "open"); recall.decide(demo, m["id"], "not_same", None); s = state(demo)
    out = recall.load_file(demo, "b.csv", data); assert out["added"] == out["failed"] == out["close"] == 0 and state(demo) == s
    more = sample("SEP-2026") + [{**sample()[0], "batch": "ZZ99881", "month": "OCT-2026"}]; out = recall.load_file(demo, "c.csv", as_csv(more)); assert (out["added"], out["failed"], out["close"]) == (1, 0, 0) and state(demo) == s

def test_one_new_month_never_forgets_the_old_ones(demo):
    out = recall.load_file(demo, "oct.csv", as_csv([{**sample()[0], "batch": "ZZ99881", "month": "OCT-2026"}])); i = out["list"]; assert (i["since"], i["up_to"], i["gaps"], i["sample"]) == ("Aug 2026", "Oct 2026", ["Sep 2026"], False)
    assert state(demo) == {"SST25006": "held", "25460922": "held"}

def test_looking_at_the_pack(demo):
    recall.load_file(demo, "sep.csv", as_csv(sample("SEP-2026"))); look = {m["lot"]["batch"]: m for m in recall.overview(demo)["matches"] if m["decision"] == "open"}
    with pytest.raises(Problem) as e: stock.issue(demo, look["S635081"]["lot_id"], 1, "Ward A", rid())
    assert e.value.code == "look"; recall.decide(demo, look["S635081"]["id"], "not_same", None); stock.issue(demo, look["S635081"]["lot_id"], 1, "Ward A", rid())
    assert recall.decide(demo, look["NON89"]["id"], "hold", None)["state"] == "held"

def test_releasing_a_failed_batch_needs_a_reason(demo):
    m = next(m for m in recall.overview(demo)["matches"] if m["kind"] == "failed")
    with pytest.raises(Problem) as e: recall.decide(demo, m["id"], "not_same", "  ")
    assert e.value.code == "need_note" and recall.decide(demo, m["id"], "not_same", "Different maker on the pack")["state"] is None

def test_close_match_that_becomes_exact_goes_on_hold(demo):
    row = next(r for r in sample("SEP-2026") if clean_batch(r["batch"]) == "NON09"); recall.load_file(demo, "a.csv", as_csv([{**row, "expiry": "Jan-2031"}])); m = next(m for m in recall.overview(demo)["matches"] if m["failed_batch"] == "NON09" and m["lot"]["batch"] == "NON09")
    assert m["kind"] == "close"; recall.decide(demo, m["id"], "not_same", None); recall.load_file(demo, "b.csv", as_csv([row])); assert state(demo)["NON09"] == "held"

def test_a_number_confirmed_on_the_bill_is_not_asked_again(db, page, key):
    from app.demo import answer; from app.pretend import HEAD
    b = answer(db, store.add_page(db, page("bill001_clean")), key["bill001_clean.png"], HEAD["bill001"]); store.save(db, b["id"]); assert state(db) == {}
    assert [(r["failed_batch"], r["decision"]) for r in db.execute("SELECT * FROM recall_matches")] == [("S635001", "not_same")]

@pytest.mark.parametrize("data", [b"", b"hello", b"a,b\n1,2\n", as_csv([]), as_csv([{**{c: "x" for c in lists.COLS}, "month": "soon"}]), as_csv([{**{c: "" for c in lists.COLS}, "month": "Oct-2026"}])])
def test_wrong_files_change_nothing(demo, data):
    before = lists.current(demo).info, state(demo)
    with pytest.raises(Problem) as e: recall.load_file(demo, "x.csv", data)
    assert e.value.code == "bad_file" and (lists.current(demo).info, state(demo)) == before

def test_a_crash_while_rechecking_changes_nothing(demo, monkeypatch):
    before = lists.current(demo).info, state(demo); real, n = lists.match_lot, [0]
    def boom(*a, **k):
        n[0] += 1
        if n[0] > 30: raise RuntimeError("power cut")
        return real(*a, **k)
    monkeypatch.setattr(lists, "match_lot", boom)
    with pytest.raises(RuntimeError): recall.load_file(demo, "sep.csv", as_csv(sample("SEP-2026")))
    assert (lists.current(demo).info, state(demo)) == before and lists.build(demo).info == before[0]
    monkeypatch.setattr(lists, "match_lot", real); assert recall.load_file(demo, "sep.csv", as_csv(sample("SEP-2026")))["failed"] == 4

def test_cdsco_button(demo, monkeypatch):
    rows = [{"str_product_name": r["product"], "str_brand_name": r["brand"], "str_batch_no": r["batch"], "dt_expiry_date": r["expiry"], "str_manufactured_by": r["maker"], "str_nsq_result": r["reason"]} for r in sample("SEP-2026")]
    site = {"reportingYears?tab=nsq": ["2026"], "publicReportingMonths?year=2026&tab=nsq": ["Sep"], "filteredNsqDrugTable?month=Sep-2026&source=All&tab=nsq": {"aaData": rows}}
    monkeypatch.setattr(recall.cdsco, "get", lambda p, tries=4, say=print: site.get(p)); recall.job.clear(); recall.job["running"] = True; recall._cdsco()
    assert recall.job["result"]["failed"] == 4 and recall.job["missed"] == [] and not recall.job["running"] and lists.current(demo).info["sample"] is False
    monkeypatch.setattr(recall.cdsco, "get", lambda p, tries=4, say=print: None); before = state(demo); recall._cdsco(); assert ("error" in recall.job or recall.job["missed"]) and state(demo) == before

def test_the_bundled_sample_keeps_its_label(demo): assert recall.load_file(demo, "x.csv", lists.SAMPLE.read_bytes())["list"]["sample"] is True

def test_a_version_1_store_is_upgraded_in_place(tmp_path, monkeypatch):
    monkeypatch.setattr(base, "DATA", tmp_path); monkeypatch.setattr(lists, "FULL", tmp_path / "none"); sql = (base.ROOT / "app/schema.sql").read_text(); c = sqlite3.connect(tmp_path / "dawarok.db", isolation_level=None)
    for s in base._statements(sql[:sql.index("CREATE TABLE IF NOT EXISTS lots")]): c.execute(s)
    c.executescript("""CREATE TABLE lots (id INTEGER PRIMARY KEY, product TEXT NOT NULL, batch TEXT NOT NULL, expiry TEXT NOT NULL, product_key TEXT NOT NULL, batch_key TEXT NOT NULL, held INTEGER NOT NULL DEFAULT 0, held_reason TEXT, UNIQUE (product_key, batch_key, expiry));
      CREATE TABLE movements (id INTEGER PRIMARY KEY, lot_id INTEGER NOT NULL REFERENCES lots(id), kind TEXT NOT NULL, qty INTEGER NOT NULL, bill_row_id INTEGER UNIQUE REFERENCES bill_rows(id), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
      INSERT INTO distributors VALUES (1,'D','D'); INSERT INTO page_reads (id,image_sha,image_file,source,prompt_sig,raw,complete) VALUES (1,'s','f','pretend','p','{}',1); INSERT INTO bills (id,page_read_id,distributor_id,bill_no,status) VALUES (1,1,1,'B1','saved');
      INSERT INTO bill_rows (id,bill_id,pos,sr) VALUES (1,1,1,'1'),(2,1,2,'2'); INSERT INTO lots VALUES (1,'Ondansetron Hydrochloride Injection IP','NON09','2028-06','ONDANSETRON HYDROCHLORIDE','NON09',1,'x'),(2,'Cetirizine','AB123','2028-01','CETIRIZINE','AB123',0,NULL);
      INSERT INTO movements (lot_id,kind,qty,bill_row_id) VALUES (1,'receive',20,1),(2,'receive',7,2);"""); c.close()
    for _ in range(2): d = base.connect(); s = {l["batch"]: (l["left"], l["state"], l["sources"][0]["bill_no"]) for l in stock.search(d)["lots"]}; assert s == {"NON09": (20, "held", "B1"), "AB123": (7, None, "B1")}; d.close()

def one(db, batch): return next(l for l in stock.search(db, finished=True)["lots"] if l["batch"] == batch)
def near(batch, **k): return {**next(r for r in sample() if r["batch"] == "T26H291"), "batch": batch, "month": "OCT-2026", **k}

def test_clearing_one_match_never_hides_another(demo):
    recall.load_file(demo, "a.csv", as_csv(sample("SEP-2026"))); a = next(m for m in recall.overview(demo)["matches"] if m["lot"]["batch"] == "T26H297"); recall.decide(demo, a["id"], "hold", None)
    recall.load_file(demo, "b.csv", as_csv([near("T26H296"), near("T26H298")])); assert {(m["failed_batch"], m["decision"]) for m in stock.trail(demo, a["lot_id"])["matches"]} == {("T26H291", "hold"), ("T26H296", "open"), ("T26H298", "open")}
    assert [m["failed_batch"] for m in recall.overview(demo)["matches"] if m["lot_id"] == a["lot_id"]] == ["T26H291"]                 # held already, so nothing more is asked
    x = next(m for m in stock.trail(demo, a["lot_id"])["matches"] if m["failed_batch"] == "T26H296"); recall.decide(demo, x["id"], "hold", None); recall.decide(demo, x["id"], "not_same", "read it wrong")
    assert one(demo, "T26H297")["state"] == "held"                                                                                    # the first hold still stands

def test_reading_the_pack_once_settles_every_close_number(demo):
    recall.load_file(demo, "a.csv", as_csv([near("T26H291"), near("T26H296")])); ms = [m for m in recall.overview(demo)["matches"] if m["lot"]["batch"] == "T26H297"]; assert len(ms) == 2
    assert recall.decide(demo, ms[0]["id"], "not_same", None)["state"] is None
    out = recall.load_file(demo, "b.csv", as_csv([near("T26H297")])); assert out["failed"] == 1 and one(demo, "T26H297")["state"] == "held"      # the exact number is still caught later

def test_a_released_number_that_is_listed_again_goes_back_on_hold(demo):
    row = next(r for r in sample("SEP-2026") if clean_batch(r["batch"]) == "NON09"); recall.load_file(demo, "a.csv", as_csv([row])); m = next(m for m in recall.overview(demo)["matches"] if m["failed_batch"] == "NON09" and m["kind"] == "failed")
    assert m["maker"] == "Par Pharmaceuticals Pvt. Ltd."; recall.decide(demo, m["id"], "not_same", "Different maker"); recall.load_file(demo, "b.csv", as_csv([near("QQ77123")])); assert one(demo, "NON09")["state"] is None
    out = recall.load_file(demo, "c.csv", as_csv([{**row, "maker": "Other Labs, Pune", "month": "OCT-2026"}])); l = one(demo, "NON09"); assert out["failed"] == 1 and l["state"] == "held" and "Different maker" in l["match"]["note"]
    recall.decide(demo, l["match"]["id"], "not_same", "Checked again"); recall.load_file(demo, "d.csv", as_csv([near("QQ77124")])); assert one(demo, "NON09")["state"] is None

def test_a_released_number_is_never_shown_as_not_listed(demo):
    l = one(demo, "SST25006"); assert l["cleared"] is None; recall.decide(demo, l["match"]["id"], "not_same", "Different maker"); assert one(demo, "SST25006")["cleared"] == "AUG-2026"
    recall.load_file(demo, "a.csv", as_csv([near("T26H291")])); m = next(m for m in recall.overview(demo)["matches"] if m["lot"]["batch"] == "T26H297"); recall.decide(demo, m["id"], "not_same", None)
    assert one(demo, "T26H297")["cleared"] is None                                       # only close to a failed number, so "not on the list" is true
