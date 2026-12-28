import datetime, random, sqlite3, threading, uuid
import pytest
from fastapi.testclient import TestClient
from app import base, home, recall, returns, stock, store
from app.base import Problem
from app.main import app

def rid(): return uuid.uuid4().hex
def by(db, batch): return next(l for l in stock.search(db, finished=True)["lots"] if l["batch"] == batch)
def code(f, *a):
    with pytest.raises(Problem) as e: f(*a)
    return e.value.code
def dist(l): return l["sources"][0]["distributor_id"]

@pytest.fixture(autouse=True)
def now(monkeypatch): monkeypatch.setattr(stock, "today", lambda: datetime.date(2026, 12, 25))

def test_the_window_is_the_users_and_every_batch_is_under_its_distributor(demo):
    raw = [l for l in stock.lots(demo) if l["left"] or l["out"]]
    for m, until in ((0, "2026-12"), (3, "2027-03"), (12, "2027-12"), (60, "2031-12")):
        o = returns.overview(demo, m); got = {(g["id"], l["id"]) for g in o["groups"] for l in g["lots"]}
        assert o["until"] == until and got == {(dist(l), l["id"]) for l in raw if l["expiry"] <= until}
        for g in o["groups"]: assert g["packs"] == sum(by(demo, l["batch"])["left"] for l in g["lots"]) and [l["expiry"] for l in g["lots"]] == sorted(l["expiry"] for l in g["lots"])

def test_worth_is_the_bill_rate_times_what_can_go_back(demo, key):
    truth = {t["batch"]: t for i in range(1, 6) for t in key[f"bill{i:03d}_clean.png"]}; o = returns.overview(demo, 60)
    for g in o["groups"]:
        assert g["worth"] == f"{sum(round(float(truth[l['batch']]['rate']) * 100) * l['can'] for l in g['lots']) / 100:.2f}" and g["unpriced"] == 0

@pytest.mark.parametrize("seed", range(3))
def test_random_notes_match_an_independent_tally(demo, seed):
    """Send, refuse, issue and take back at random. Nothing may appear, vanish or go back twice."""
    db, R = demo, random.Random(seed); lots = [l for l in stock.search(db)["lots"] if l["state"] is None][:12]; left = {l["id"]: l["left"] for l in lots}; sent = {i: 0 for i in left}; did = {l["id"]: dist(l) for l in lots}; got = {l["id"]: l["received"] for l in lots}; out = {l["id"]: l["out"] for l in lots}; open_, tried = [], 0
    for _ in range(60):
        i = R.choice(list(left)); n = R.choice([1, 5, 20, 60])
        if R.random() < .4:
            if n <= left[i]: stock.issue(db, i, n, "Ward A", rid()); left[i] -= n; out[i] += n
            else: assert code(stock.issue, db, i, n, "Ward A", rid()) == "short"
        elif open_ and R.random() < .4:
            nid, i, n = open_.pop(R.randrange(len(open_))); returns.refused(db, nid, i); returns.refused(db, nid, i); left[i] += n; sent[i] -= n       # twice counts once
        else:
            if left[i] == 0: assert code(returns.start, db, did[i], [i]) == "empty"; continue
            nid = returns.start(db, did[i], [i])["id"]
            if n > left[i]: assert code(returns.put_line, db, nid, i, n) == "short"; returns.discard(db, nid); tried += 1; continue
            returns.put_line(db, nid, i, n); returns.send(db, nid); returns.send(db, nid); left[i] -= n; sent[i] += n; open_.append((nid, i, n))
        for k in left: t = stock.lot(db, k); assert (t["left"], t["sent"], t["out"]) == (left[k], sent[k], out[k]) and t["received"] == got[k] == t["left"] + t["out"] + t["sent"]
    assert tried and any(sent.values())

def test_a_draft_moves_nothing_until_it_is_sent(demo):
    l = by(demo, "BN54935"); n = returns.start(demo, dist(l), [l["id"]]); assert n["lines"][0]["qty"] == 100 and by(demo, "BN54935")["left"] == 100
    stock.issue(demo, l["id"], 30, "Ward A", rid()); n = returns.note(demo, n["id"]); assert n["lines"][0]["short"] and n["lines"][0]["can"] == 70
    other = next(x for x in n["more"]); returns.put_line(demo, n["id"], other["id"], 1); assert code(returns.send, demo, n["id"]) == "short" and stock.lot(demo, other["id"])["sent"] == 0      # all or nothing
    returns.put_line(demo, n["id"], l["id"], 70); returns.send(demo, n["id"]); assert by(demo, "BN54935")["left"] == 0 and by(demo, "BN54935")["sent"] == 70

def test_a_sent_note_never_changes(demo):
    l = by(demo, "BN54935"); nid = returns.start(demo, dist(l), [l["id"]])["id"]; returns.send(demo, nid)
    assert [code(f, demo, nid, *a) for f, a in ((returns.edit, ({"remarks": "x"},)), (returns.put_line, (l["id"], 1)), (returns.drop_line, (l["id"],)), (returns.discard, ()))] == ["sent"] * 4
    for sql in ("UPDATE return_lines SET qty = 1", "DELETE FROM return_lines", "UPDATE return_notes SET remarks = 'x'", "DELETE FROM return_notes", f"INSERT INTO return_lines (note_id, lot_id, qty, reason) VALUES ({nid}, 1, 1, 'x')"):
        with pytest.raises(sqlite3.IntegrityError): demo.execute(sql)

def test_the_database_itself_refuses_a_wrong_return(demo):
    a = by(demo, "BN54935"); wrong = next(l for l in stock.lots(demo) if dist(l) != dist(a) and l["left"] >= 5); nid = returns.start(demo, dist(a), [a["id"]])["id"]
    line = demo.execute("INSERT INTO return_lines (note_id, lot_id, qty, reason) VALUES (?,?,5,'x')", (nid, wrong["id"])).lastrowid; mine = demo.execute("SELECT id FROM return_lines WHERE lot_id = ?", (a["id"],)).fetchone()[0]
    for lot, kind, qty, ln in ((wrong["id"], "sent", -5, line), (a["id"], "sent", -99, mine), (a["id"], "refused", 100, mine), (wrong["id"], "sent", -100, mine), (a["id"], "sent", -100, None)):      # not theirs, not the quantity on the note, never sent, another batch, no note
        with pytest.raises(sqlite3.IntegrityError): demo.execute("INSERT INTO movements (lot_id, kind, qty, return_line_id) VALUES (?,?,?,?)", (lot, kind, qty, ln))
    assert by(demo, "BN54935")["left"] == 100

def test_two_people_sending_the_same_note_send_it_once(demo):
    l = by(demo, "BN54935"); nid = returns.start(demo, dist(l), [l["id"]])["id"]; res = []
    def go():
        c = base.connect()
        try: res.append(returns.send(c, nid)["status"])
        finally: c.close()
    ts = [threading.Thread(target=go) for _ in range(6)]; [t.start() for t in ts]; [t.join() for t in ts]
    assert res == ["sent"] * 6 and by(demo, "BN54935")["sent"] == 100

def test_one_batch_from_two_distributors_goes_back_to_each_only_what_they_supplied(db):
    def bill(who, no, qty):
        pid = db.execute("INSERT INTO page_reads (image_sha, image_file, source, prompt_sig, raw, complete) VALUES (?, 'f', 'pretend', 'p', '{}', 1)", (no,)).lastrowid
        bid = db.execute("INSERT INTO bills (page_read_id, distributor, bill_no, bill_date, total) VALUES (?,?,?, '01/11/2026', ?)", (pid, who, no, f"{qty * 2}.00")).lastrowid
        db.execute("INSERT INTO bill_rows (bill_id, pos, sr, product, batch, expiry, qty, rate, amount) VALUES (?,1,'1','Cetirizine Tablets 10mg','AB1234','01/2027',?,'2.00',?)", (bid, str(qty), f"{qty * 2}.00")); store.settle(db, bid, "bill:distributor"); store.save(db, bid)
    bill("ALPHA", "A1", 10); bill("BETA", "B1", 30); l = by(db, "AB1234"); ds = {s["distributor"]: s["distributor_id"] for s in l["sources"]}; assert l["left"] == 40
    a, b = returns.start(db, ds["ALPHA"], [l["id"]]), returns.start(db, ds["BETA"], [l["id"]]); assert (a["lines"][0]["qty"], b["lines"][0]["qty"], a["worth"], b["worth"]) == (10, 30, "20.00", "60.00")
    returns.send(db, a["id"]); returns.send(db, b["id"]); assert by(db, "AB1234")["left"] == 0 and code(returns.start, db, ds["ALPHA"], [l["id"]]) == "empty"

def test_a_failed_batch_goes_back_with_the_reason_and_leaves_the_hold_list(demo):
    l = by(demo, "SST25006"); assert l["state"] == "held"; n = returns.start(demo, dist(l), [l["id"]]); assert n["lines"][0]["reason"] == "On the CDSCO failed list, Aug 2026"
    returns.send(demo, n["id"]); d = home.today(demo); assert "SST25006" not in {x["batch"] for x in d["held"]} and d["latest"][0]["what"] == "note" and by(demo, "SST25006")["state"] == "held"
    t = returns.refused(demo, n["id"], l["id"]); assert t["packs"] == 0 and "SST25006" in {x["batch"] for x in home.today(demo)["held"]}
    assert [m["kind"] for m in stock.trail(demo, l["id"])["moves"]] == ["receive", "sent", "refused"] and stock.trail(demo, l["id"])["returned"] == []

def test_what_is_all_at_a_ward_must_come_back_first(demo):
    l = by(demo, "LOP25014"); assert (l["left"], l["out"]) == (0, 10) and code(returns.start, demo, dist(l), [l["id"]]) == "empty"
    g = next(x for g in returns.overview(demo, 60)["groups"] for x in g["lots"] if x["batch"] == "LOP25014"); assert g["can"] == 0 and g["at"][0]["name"] == "Front counter"
    stock.give_back(demo, l["id"], 10, stock.trail(demo, l["id"])["places"][0]["id"], rid()); assert returns.start(demo, dist(l), [l["id"]])["lines"][0]["qty"] == 10

def test_adding_to_a_draft_keeps_what_was_typed(demo):
    g = returns.overview(demo, 60)["groups"][0]; ids = [l["id"] for l in g["lots"] if l["can"] > 1][:3]; n = returns.start(demo, g["id"], ids[:1]); returns.put_line(demo, n["id"], ids[0], 1, "Broken strip")
    returns.edit(demo, n["id"], {"from_name": "  City   Hospital ", "remarks": "By van"}); n2 = returns.start(demo, g["id"], ids); assert n2["id"] == n["id"] and len(n2["lines"]) == 3 and (n2["lines"][0]["qty"], n2["lines"][0]["reason"]) == (1, "Broken strip")
    returns.send(demo, n["id"]); n3 = returns.start(demo, g["id"], ids[1:]) if any(returns._share(demo)[i, g["id"]] and stock.lot(demo, i)["left"] for i in ids[1:]) else returns.start(demo, g["id"], ids[:1]); assert n3["id"] != n["id"] and n3["from_name"] == "City Hospital"

def test_over_the_web(demo):
    c = TestClient(app); assert c.get("/api/expiry?months=99").status_code == 422 and c.get("/api/notes/77").status_code == 404 and c.post("/api/notes", json={"distributor_id": 99}).status_code == 404
    g = c.get("/api/expiry?months=60").json()["groups"][0]; n = c.post("/api/notes", json={"distributor_id": g["id"], "lots": [l["id"] for l in g["lots"]]}).json(); u = f"/api/notes/{n['id']}"; lot = n["lines"][0]["lot_id"]
    assert [c.put(f"{u}/lines/{lot}", json={"qty": q}).status_code for q in (0, -1, "3", 10**9)] == [422] * 4 and c.put(f"{u}/lines/{lot}", json={"qty": 1}).json()["lines"][0]["qty"] == 1
    assert c.delete(f"{u}/lines/{lot}").json()["lines"][0]["lot_id"] != lot and c.patch(u, json={"remarks": "x"}).json()["remarks"] == "x" and c.post(f"{u}/send").json()["status"] == "sent" and c.delete(u).status_code == 409

def test_a_version_2_store_is_upgraded_in_place(demo):
    before = [{k: v for k, v in l.items()} for l in stock.lots(demo)]; moves = [tuple(r) for r in demo.execute("SELECT id, lot_id, kind, qty, bill_row_id, place_id, request_id, created_at FROM movements ORDER BY id")]; lists = demo.execute("SELECT COUNT(*) FROM list_versions").fetchone()[0]
    demo.execute("PRAGMA foreign_keys = OFF")
    for r in demo.execute("SELECT type, name FROM sqlite_master WHERE type IN ('trigger', 'view')").fetchall(): demo.execute(f"DROP {r[0]} {r[1]}")
    demo.executescript("""ALTER TABLE movements RENAME TO m3; DROP INDEX movements_by_lot; DROP TABLE return_lines; DROP TABLE return_notes;
      CREATE TABLE movements (id INTEGER PRIMARY KEY, lot_id INTEGER NOT NULL REFERENCES lots(id), kind TEXT NOT NULL CHECK (kind IN ('receive', 'issue', 'return')), qty INTEGER NOT NULL,
        bill_row_id INTEGER UNIQUE REFERENCES bill_rows(id), place_id INTEGER REFERENCES places(id), request_id TEXT UNIQUE, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
      INSERT INTO movements SELECT id, lot_id, kind, qty, bill_row_id, place_id, request_id, created_at FROM m3; DROP TABLE m3; CREATE INDEX movements_by_lot ON movements (lot_id, place_id);
      CREATE TRIGGER movements_not_deleted BEFORE DELETE ON movements BEGIN SELECT RAISE(ABORT, 'movements are never deleted'); END; PRAGMA user_version = 2;""")
    c = base.connect(); assert c.execute("PRAGMA user_version").fetchone()[0] == base.VERSION and stock.lots(c) == before
    assert [tuple(r) for r in c.execute("SELECT id, lot_id, kind, qty, bill_row_id, place_id, request_id, created_at FROM movements ORDER BY id")] == moves and c.execute("SELECT COUNT(*) FROM list_versions").fetchone()[0] == lists
    l = by(c, "BN54935"); returns.send(c, returns.start(c, dist(l), [l["id"]])["id"]); assert by(c, "BN54935")["left"] == 0 and c.execute("SELECT COUNT(*) FROM sqlite_master WHERE type = 'trigger'").fetchone()[0] == 11
    with pytest.raises(sqlite3.IntegrityError): c.execute("DELETE FROM movements")
    c.close()
