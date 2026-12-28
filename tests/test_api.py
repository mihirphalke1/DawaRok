from fastapi.testclient import TestClient
from app.main import app

def test_whole_flow_over_http(db, page):
    c = TestClient(app); assert c.get("/api/status").json()["patram"] is False and len(c.get("/api/samples").json()) == 12
    b = c.post("/api/bills", files={"photo": ("b.png", page("bill005_clean"), "image/png")}).json(); assert b["doubts"] == [] and len(b["rows"]) == 10
    assert c.get(b["image"]).status_code == 200 and c.get("/api/pages/..%2Fdawarok.db").status_code == 404
    assert c.post(f"/api/bills/{b['id']}/save", json={}).json()["status"] == "saved" and c.post(f"/api/bills/{b['id']}/save", json={}).status_code == 409
    s = c.get("/api/stock").json(); assert s["list"]["sample"] is True and all(x["bill_id"] == b["id"] for l in s["lots"] for x in l["sources"])
    assert c.get("/api/bills/999").json()["code"] == "missing" and c.post("/api/samples/nope").status_code == 404 and c.post("/api/bills", files={"photo": ("x", b"zz")}).status_code == 415

def test_issue_and_recall_over_http(demo):
    c = TestClient(app); s = c.get("/api/stock", params={"q": "bn54935"}).json(); l = s["lots"][0]; body = {"lot_id": l["id"], "qty": 30, "place": "Ward A", "request_id": "abcdefgh1"}
    assert c.post("/api/issues", json=body).json()["left"] == 70 and c.post("/api/issues", json=body).json()["left"] == 70
    for bad in ({"qty": 2.5}, {"qty": "5"}, {"qty": True}, {"qty": None}): assert c.post("/api/issues", json={**body, **bad, "request_id": "abcdefgh2"}).status_code == 422
    p = c.get("/api/places").json(); assert {"Ward A", "Emergency"} <= {x["name"] for x in p["places"]} and p["recent"][0]["qty"] == 30
    pid = next(x["id"] for x in p["places"] if x["name"] == "Ward A"); assert c.post("/api/returns", json={"lot_id": l["id"], "qty": 31, "place_id": pid, "request_id": "abcdefgh3"}).json()["code"] == "short"
    from app import lists
    r = c.post("/api/recall/file", files={"file": ("s.csv", lists.SAMPLE.read_bytes())}).json(); assert r["failed"] == 4 and len(c.get("/api/recall").json()["matches"]) >= 9 and c.get("/api/lots/999").status_code == 404

def test_requests_that_overlap(demo):
    """A browser asks for several things at once, so one request may move between server threads."""
    import asyncio, httpx
    async def go():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app, raise_app_exceptions=False), base_url="http://t") as c:
            return await asyncio.gather(*(c.get(f"/api/{p}") for p in ("status", "stock", "places", "recall", "bills") * 8))
    assert {r.status_code for r in asyncio.run(go())} == {200}

def test_sample_data_is_labelled(db):
    c = TestClient(app); assert c.get("/api/status").json()["synthetic"] is False
    c.post("/api/samples/bill001_clean"); assert c.get("/api/status").json()["synthetic"] is True
