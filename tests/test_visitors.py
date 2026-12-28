import os, time
from fastapi.testclient import TestClient
import pytest
from app import base, demo, lists, reader, store, visitors
from app.main import app


@pytest.fixture
def public(demo_files, tmp_path, monkeypatch):
    """The public demo, with a practice store that is already built."""
    import shutil
    monkeypatch.setattr(base, "DATA", tmp_path); monkeypatch.setattr(lists, "FULL", lists.SAMPLE); monkeypatch.setattr(reader, "REAL", tmp_path / "real"); monkeypatch.setattr(reader, "live", lambda: False)
    monkeypatch.setattr(visitors, "ON", True); shutil.copytree(demo_files, tmp_path / "seed"); (tmp_path / "seed/ready").touch(); lists._cache.clear(); visitors._sent.clear(); visitors._done.clear()
    yield lambda **k: TestClient(visitors.PerVisitor(app), **k)
    lists._cache.clear()


def test_visitors_never_share_a_store(public):
    a, b = public(), public(); before = b.get("/api/today").json()["totals"]
    assert a.post("/api/samples/practice_bill001_clean").status_code == 200 and len(a.get("/api/bills").json()) == 6 and len(b.get("/api/bills").json()) == 5
    assert a.post("/api/recall/cdsco").json()["result"]["failed"] > 0 and a.get("/api/recall").json()["list"]["up_to"] != b.get("/api/recall").json()["list"]["up_to"] and b.get("/api/today").json()["totals"] == before
    assert a.post("/api/demo/start-again").status_code == 204 and len(a.get("/api/bills").json()) == 5

def test_a_list_file_of_ones_own_is_never_shared(public):
    a, b = public(), public(); a.get("/api/status"); b.get("/api/status")
    f = "product,brand,batch,expiry,maker,reason,month\nLoperamide Hydrochloride Tablets IP 2 mg,,ZZ99881,01/2029,X,Assay,DEC-2026\n"
    assert a.post("/api/recall/file", files={"file": ("mine.csv", f)}).json()["added"] == 1 and a.get("/api/status").json()["list"]["up_to"] == "Dec 2026" != b.get("/api/status").json()["list"]["up_to"]
    b.post("/api/recall/cdsco"); assert b.get("/api/find", params={"q": "ZZ99881"}).json()["listed"] == [] and len(a.get("/api/find", params={"q": "ZZ99881"}).json()["listed"]) == 1

def test_a_shared_list_gives_the_same_answers(public):
    c = base.connect(); own = lists._build(c); both = visitors.shared(c, lambda: lists._build(c)); assert type(both).__name__ == "SharedList" and both.info == own.info
    for _ in range(2):
        for r in own.rows[::9]:
            for row in ({"batch": r["key"], "product": r["product"], "expiry": r["expiry"]}, {"batch": r["key"][:-1] + "Z", "product": r["product"], "expiry": ""}, {"batch": r["key"], "product": "Paracetamol", "expiry": None}):
                assert both.check(row) == own.check(row) and both.matches(row) == own.matches(row)
    c.close()

def test_what_is_worked_out_once_survives_a_restart(public, tmp_path):
    visitors.prepare(); n = len(visitors._done); assert n > 3 and (tmp_path / "done.pickle").exists() and not (tmp_path / "trial").exists()
    visitors._done.clear(); lists._cache.clear(); visitors.prepare(); assert len(visitors._done) == n
    a = public(); assert len(a.get("/api/bills").json()) == 5 and a.post("/api/samples/practice_bill001_clean").status_code == 200 and a.post("/api/recall/cdsco").json()["result"]["failed"] > 0 and len(visitors._done) == n

def test_the_cookie(public):
    r = public().get("/api/status"); c = r.headers["set-cookie"]; assert r.json()["demo"] and "HttpOnly" in c and "SameSite=Lax" in c
    assert "SameSite=None; Partitioned" in public(base_url="https://x.example").get("/api/status").headers["set-cookie"]
    a = public(); a.cookies.set(visitors.NAME, "../../etc"); assert "set-cookie" in a.get("/api/status").headers and not (base.DATA.parent / "etc").exists()

def test_old_copies_go_and_the_number_is_limited(public, monkeypatch):
    public().get("/api/status"); d = base.DATA / "visitors"; first = next(d.iterdir()); old = time.time() - visitors.KEEP - 60; os.utime(first, (old, old)); public().get("/api/status"); assert not first.exists()
    monkeypatch.setattr(visitors, "MOST", 3)
    for _ in range(5): public().get("/api/status")
    assert len(list(d.iterdir())) == 3

def test_new_pages_are_limited_in_the_public_demo_only(public, page, monkeypatch):
    monkeypatch.setattr(reader, "live", lambda: True); monkeypatch.setattr(visitors, "PAGES", 1); calls = []
    monkeypatch.setattr(reader.rb, "ask", lambda p, q: (calls.append(p), ('{"doc_type": "purchase_bill", "rows": [{"sr": "1", "product": "Losartan", "batch": "AB12", "expiry": "01/2029", "qty": "2", "rate": "1", "amount": "2"}]}', 1.0))[1])
    up = lambda c, n: c.post("/api/bills", files={"photo": (n, page(n))}); assert up(public(), "bill001_dirty").status_code == 200 and up(public(), "bill002_dirty").json()["code"] == "limit" and len(calls) == 1
    monkeypatch.setattr(visitors, "ON", False); assert visitors.may_read() and visitors.may_read()

def test_a_photo_that_cannot_be_read_is_not_kept(db):
    import io
    from PIL import Image
    f = io.BytesIO(); Image.new("RGB", (50, 50), "white").save(f, "PNG")
    with pytest.raises(base.Problem): store.add_page(db, f.getvalue())
    assert list((base.DATA / "pages").glob("*.*")) == []

def test_saved_patram_reads_come_before_pretend_ones(db, monkeypatch):
    assert {s["source"] for s in store.list_samples(db)} == {"pretend"}
    monkeypatch.setattr(reader, "REAL", base.ROOT / "reads/app"); s = store.list_samples(db); assert {x["source"] for x in s} == {"patram"} and len(s) >= 8
    b = store.add_page(db, next(p for p in store.samples().values() if p.name == "practice_005.jpg").read_bytes()); assert b["source"] == "patram" and b["second"] == "done" and b["synthetic"] and b["doubts"]

def test_small_pictures_are_made_once_for_everybody(public, monkeypatch):
    """A free server needs over ten seconds to make them all."""
    import shutil
    from app import home
    shutil.rmtree(visitors.seed()); visitors.prepare(); monkeypatch.setattr(home.Image, "open", lambda *a, **k: pytest.fail("a small picture was made again")); a = public(); s = a.get("/api/samples").json()
    assert len(s) > 9 and all(a.get(f"/api/samples/{x['name']}/small").status_code == 200 for x in s) and all(a.get(b["small"]).status_code == 200 for b in a.get("/api/bills").json())
