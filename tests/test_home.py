from fastapi.testclient import TestClient
from app import home, lists, recall, stock
from app.main import app


def test_today_puts_failed_batches_first_and_adds_up(demo):
    t = home.today(demo); every = stock.lots(demo); assert t["held"] and all(l["state"] == "held" for l in t["held"])
    assert t["totals"]["packs"] == sum(l["left"] for l in every) and t["totals"]["at_wards"] == sum(l["out"] for l in every) == 110
    e = [l["expiry"] for l in t["expiring"]]; assert e == sorted(e) and not any(l["state"] or l["expired"] for l in t["expiring"])
    at = [x["at"] for x in t["latest"]]; assert at == sorted(at, reverse=True) and t["drafts"] == [] and t["bills"] == 5

def test_today_shows_a_new_recall_and_where_it_is(demo):
    before = {l["id"] for l in home.today(demo)["held"]}; recall.load_file(demo, "s.csv", lists.SAMPLE.read_bytes()); t = home.today(demo)
    outs = [l["out"] for l in t["held"]]; assert outs == sorted(outs, reverse=True) and outs[0] > 0
    l = next(l for l in t["held"] if l["batch_key"] == "NON09"); assert l["id"] not in before and {p["name"]: p["qty"] for p in l["at"]} == {"Ward A": 6, "Emergency": 4, "Ward B": 3}
    assert all(sum(p["qty"] for p in x["at"]) == x["out"] and x["left"] + x["out"] == x["received"] for x in stock.lots(demo))

def test_today_on_an_empty_store(db): t = home.today(db); assert t["totals"] == {"packs": 0, "batches": 0, "medicines": 0, "at_wards": 0} and t["held"] == t["latest"] == t["expiring"] == []

def test_find_looks_in_stock_and_on_the_failed_list(demo):
    f = home.find(demo, "non o9"); assert [l["batch"] for l in f["lots"]] == ["NON09"] and f["listed"] == []              # not listed yet, and O typed for 0
    recall.load_file(demo, "s.csv", lists.SAMPLE.read_bytes()); f = home.find(demo, "NON09"); assert f["listed"][0]["batch"] == "NON09" and f["listed"][0]["exact"] and f["listed"][0]["month"]
    other = next(r for r in lists.current(demo).rows if not stock.search(demo, r["key"], finished=True)["lots"] and len(r["key"]) > 5)
    f = home.find(demo, other["key"].lower()); assert f["lots"] == [] and f["listed"][0]["batch"] == other["key"]            # listed, never bought here
    assert home.find(demo, "  ")["lots"] == [] and home.find(demo, "amlodipine")["listed"] == [] and home.find(demo, "ZZ99999X") | {"list": 0} == {"lots": [], "more": 0, "listed": [], "list": 0, "batch_like": True}

def test_find_still_finds_a_batch_that_is_all_gone(demo): assert [l["left"] for l in home.find(demo, "LOP25014")["lots"]] == [0]

def test_the_trail_carries_the_line_on_the_paper(demo):
    for l in stock.lots(demo)[:6]:
        for s in stock.trail(demo, l["id"])["sources"]: assert s["image"].startswith("/api/pages/") and len(s["outline"]) == 4

def test_small_pictures(demo):
    c = TestClient(app); b = c.get("/api/bills").json()[0]; r = c.get(b["small"]); assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg" and len(r.content) < 60_000
    assert c.get("/api/samples/bill001_clean/small").status_code == 200 and c.get("/api/samples/..%2Fx/small").status_code == 404 and c.get("/api/pages/x.png/small").status_code == 404
    assert c.get("/api/today").status_code == c.get("/api/find", params={"q": "non09"}).status_code == 200

def test_the_practice_store_keeps_one_bill_nobody_has_added(demo):
    """Someone trying the app can take a new bill all the way: a misread failed batch, a wrong quantity and a skipped row."""
    c = TestClient(app); s = c.get("/api/samples").json(); assert {x["name"] for x in s if not x["in_stock"]} == {"practice_bill001_clean", "practice_bill001_dirty"}
    b = c.post("/api/samples/practice_bill001_clean").json(); url = f"/api/bills/{b['id']}"; assert b["synthetic"] and b["source"] == "pretend" and [d["key"].split(":", 1)[1] for d in b["doubts"]] == ["qty", "batch", "missing:9", "total"]
    say = lambda k, v: c.post(f"{url}/settle", json={"key": k, "values": v}).json(); q, n = b["doubts"][0]["key"], b["doubts"][1]["key"]
    say(q, {"qty": "20"}); say(n, {"batch": "APDS25002"}); b = c.post(f"{url}/rows", json={"sr": "9", "values": {"product": "Pantoprazole Tablets 40mg", "batch": "AC4306", "expiry": "09/2027", "qty": "10", "rate": "12.62", "amount": "126.20"}}).json()
    assert b["doubts"] == [] and next(r for r in b["rows"] if r["sr"] == "5")["list"]["status"] == "STOP" and c.post(f"{url}/save", json={}).json()["status"] == "saved"
    assert home.find(demo, "APDS25002")["lots"][0]["state"] == "held" and all(x["in_stock"] for x in c.get("/api/samples").json())
