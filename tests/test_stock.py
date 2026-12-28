import datetime, random, sqlite3, threading, uuid
import pytest
from app import base, stock
from app.base import Problem

def rid(): return uuid.uuid4().hex
def by(db, batch): return next(l for l in stock.search(db, finished=True)["lots"] if l["batch"] == batch)
def code(f, *a):
    with pytest.raises(Problem) as e: f(*a)
    return e.value.code

@pytest.mark.parametrize("seed", range(4))
def test_random_issues_and_returns_match_an_independent_tally(demo, seed):
    """Hundreds of random moves, many of them impossible. The app must accept exactly those that a hand-kept tally allows."""
    db, R = demo, random.Random(seed); lots = [l for l in stock.search(db)["lots"] if l["state"] is None][:4]; names = ["Ward A", "Ward B", "Emergency"]
    left = {l["id"]: l["left"] for l in lots}; got = {l["id"]: l["received"] for l in lots}
    held = {l["id"]: {p["name"]: p["net"] for p in stock.trail(db, l["id"])["places"]} for l in lots}; done = refused = 0
    for _ in range(150):
        i, n, w = R.choice(list(left)), R.choice([1, 2, 5, 10, 30, 80]), R.choice(names)
        if R.random() < .55: ok = n <= left[i]; act = lambda: stock.issue(db, i, n, w, rid()); d = n
        else:
            pid = next((p["id"] for p in stock.places(db) if p["name"] == w), -1); ok = n <= held[i].get(w, 0); act = lambda: stock.give_back(db, i, n, pid, rid()); d = -n
        if ok: act(); left[i] -= d; held[i][w] = held[i].get(w, 0) + d; done += 1
        else: assert code(act) == "short"; refused += 1
        t = stock.trail(db, i); assert t["left"] == left[i] >= 0 and {p["name"]: p["net"] for p in t["places"] if p["net"]} == {k: v for k, v in held[i].items() if v}
        assert t["received"] == got[i] == t["left"] + sum(p["net"] for p in t["places"])                     # nothing appears or vanishes
    assert done > 30 and refused > 30

def test_the_last_strips_go_to_one_person_only(demo):
    l = by(demo, "BN54935"); res = []                                            # 100 in stock, eight people each want 30
    def go():
        c = base.connect()
        try: stock.issue(c, l["id"], 30, "Ward A", rid()); res.append("ok")
        except Problem as e: res.append(e.code)
        finally: c.close()
    ts = [threading.Thread(target=go) for _ in range(8)]; [t.start() for t in ts]; [t.join() for t in ts]
    assert sorted(res) == ["ok"] * 3 + ["short"] * 5 and by(demo, "BN54935")["left"] == 10

def test_a_double_tap_counts_once(demo):
    l, r = by(demo, "BN54935"), rid(); stock.issue(demo, l["id"], 30, "Ward A", r); t = stock.issue(demo, l["id"], 30, "Ward A", r); assert t["left"] == 70
    b = rid(); p = t["places"][0]["id"]; stock.give_back(demo, l["id"], 10, p, b); assert stock.give_back(demo, l["id"], 10, p, b)["left"] == 80

def test_the_database_itself_refuses_wrong_numbers(demo):
    l = by(demo, "NON09"); ward = stock.trail(demo, l["id"])["places"][0]; ins = "INSERT INTO movements (lot_id, kind, qty, place_id) VALUES (?,?,?,?)"
    for bad in [(l["id"], "issue", -(l["left"] + 1), ward["id"]), (l["id"], "return", ward["net"] + 1, ward["id"]), (l["id"], "issue", 5, ward["id"]), (l["id"], "issue", -1, None), (l["id"], "receive", 5, None)]:
        with pytest.raises(sqlite3.IntegrityError): demo.execute(ins, bad)
    for sql in ("UPDATE movements SET qty = 1", "DELETE FROM movements"):
        with pytest.raises(sqlite3.IntegrityError): demo.execute(sql)
    assert by(demo, "NON09")["left"] == l["left"]

def test_what_cannot_be_issued(demo, monkeypatch):
    held = next(l for l in stock.search(demo)["lots"] if l["state"] == "held"); assert code(stock.issue, demo, held["id"], 1, "Ward A", rid()) == "held"
    l = by(demo, "BN54935"); assert [code(stock.issue, demo, l["id"], q, p, rid()) for q, p in ((0, "Ward A"), (-5, "Ward A"), (1, "  "), (101, "Ward A"))] == ["bad_value", "bad_value", "bad_value", "short"]
    assert code(stock.issue, demo, 9999, 1, "Ward A", rid()) == "missing" and by(demo, "BN54935")["left"] == 100
    y, m = map(int, l["expiry"].split("-"))
    monkeypatch.setattr(stock, "today", lambda: datetime.date(y, m, 28)); stock.issue(demo, l["id"], 1, "Ward A", rid())          # good to the end of its month
    monkeypatch.setattr(stock, "today", lambda: datetime.date(y + m // 12, m % 12 + 1, 1)); assert code(stock.issue, demo, l["id"], 1, "Ward A", rid()) == "expired"

def test_ward_names_do_not_split(demo):
    l = by(demo, "BN54935"); stock.issue(demo, l["id"], 1, "ward  a", rid()); assert [p["name"] for p in stock.trail(demo, l["id"])["places"]] == ["Ward A"]

def test_search(demo, monkeypatch):
    monkeypatch.setattr(stock, "today", lambda: datetime.date(2026, 12, 25)); f = lambda *a, **k: {l["batch"] for l in stock.search(demo, *a, **k)["lots"]}; every = f(finished=True)
    assert f("non09") == f("NON-O9") == f("ondansetron non0") == {"NON09"} and f("zzz") == set() and "TAK851306" not in f() and "TAK851306" in every        # all of TAK851306 was issued
    raw = [(l["batch"], l["expiry"], {s["distributor"] for s in l["sources"]}) for l in stock.search(demo, finished=True)["lots"]]
    for d in stock.search(demo)["distributors"]: assert f("", d["id"], finished=True) == {b for b, _, s in raw if d["name"] in s} != set()
    assert f("", None, "6", finished=True) == {b for b, e, _ in raw if "2026-12" <= e <= "2027-06"} != set() and f("", None, "expired") == f("", None, "none") == set()
    monkeypatch.setattr(stock, "today", lambda: datetime.date(2028, 1, 5)); assert f("", None, "expired", finished=True) == {b for b, e, _ in raw if e < "2028-01"} != set()

def test_every_number_opens_its_bill(demo):
    for l in stock.search(demo, finished=True)["lots"]: assert l["received"] == sum(s["qty"] for s in l["sources"]) and l["received"] == l["left"] + l["out"] + l["sent"]
