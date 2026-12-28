import csv, datetime, io, re, uuid
import openpyxl, pytest
from fastapi.testclient import TestClient
from app import base, pack, papers, recall, returns, stock
from app.base import Problem
from app.main import app
from common import clean_batch
G = "08901234567890"      # a made-up product number with a correct check digit

@pytest.fixture(autouse=True)
def now(monkeypatch): monkeypatch.setattr(stock, "today", lambda: datetime.date(2026, 12, 25))
def by(db, batch): return next(l for l in stock.search(db, finished=True)["lots"] if l["batch"] == batch)
def got(t): r = pack.read(t); return r["kind"], r["batch"], r["expiry"]

@pytest.mark.parametrize("text, want", [
    (f"(01){G}(17)280600(10)NON09(21)SER1", ("gs1", "NON09", "2028-06")), (f"(01){G}(10)NON09(17)280630", ("gs1", "NON09", "2028-06")), (f"01{G}1728060010NON09", ("gs1", "NON09", "2028-06")),
    (f"01{G}10NON09\x1d17280600", ("gs1", "NON09", "2028-06")), (f"\x1d01{G}1728060010NON09\x1d21ABC", ("gs1", "NON09", "2028-06")), (f"]d201{G}1728060010NON09", ("gs1", "NON09", "2028-06")),
    (f"https://id.gs1.org/01/{G}/10/NON09?17=280600", ("link", "NON09", "2028-06")), (f"https://x.in/a/01/{G}/10/NO%2FN09/21/7?17=280600", ("link", "NO/N09", "2028-06")), ("https://x.in/v?batchNo=NON09&exp=06/2028", ("link", "NON09", "2028-06")),
    ("Unique Product Identification Code: 8901 Proper and Generic Name of the Drug: Ondansetron Injection IP Brand Name: ONDX Name and address of the manufacturer: X Labs, Plot 1, Pune Batch No: NON09 Date of Manufacturing: 07/2026 Date of Expiry: 06/2028 Manufacturing Licence No: MH/12/34", ("text", "NON09", "2028-06")),
    ("Brand:ONDX|Batch:NON09|Exp:30/06/2028|Mfg:JUL 2026", ("text", "NON09", "2028-06")), ("B.No. NON09 EXP 06/28 MFD 07/26", ("text", "NON09", "2028-06")), ('{"batchNo":"NON09","expiryDate":"2028-06","productName":"Ondansetron"}', ("text", "NON09", "2028-06")),
    ("LOT NON09\nEXP 2028-06", ("text", "NON09", "2028-06")), ("Batch Number : A-12/34\r\nExpiry Date : Jun.2028", ("text", "A-12/34", "2028-06")), ("EXP JUN 2028, BATCH NO NON09, MRP 45.00", ("text", "NON09", "2028-06"))])
def test_codes_that_mark_their_batch_number(text, want): assert got(text) == want

@pytest.mark.parametrize("text, kind, words", [
    ("https://verify.maker.in/x/AB1234", "link", "only holds a web link"), ("www.maker.in/AB1234", "link", "only holds a web link"), ("http://maker.in/?id=99", "link", "only holds a web link"),
    (G, "product_code", "names the product only"), ("8901234567890", "product_code", "names the product only"), (f"(01){G}(17)280600", "gs1", "holds no batch number"),
    ("NON09 ONDX 4MG", "unknown", "cannot tell which part"), ("8901234567891", "unknown", "cannot tell which part"), ("Batch No: NON09 Some Pharma Ltd", "text", "cannot tell which part"), ("Batch No: NON09, Lot No: NON10", "text", "cannot tell which part"),
    (f"01{G}10NON0917280600", "gs1", "run together"), (f"01{G}10NON0921ABC", "gs1", "run together"), ("Batch No: NA Exp: 06/28", "text", "cannot tell which part"), ("Exp 06/28 Brand: X", "text", "cannot tell which part")])
def test_codes_that_do_not_are_never_guessed(text, kind, words): r = pack.read(text); assert r["kind"] == kind and r["batch"] is None and words in r["problem"]

def test_odd_input_never_breaks_it(demo):
    for t in ["", " ", "\x00", "(", "(10)", "()()", "01", "01" + "9" * 14, "https://", "http://[bad", "https://x/01", "batch", "Batch No:", "Batch No:\n", "ब" * 500, "#/lot/1/X", "]d2", "a" * 4000, "(99999)x", "http://x/#/lot/99999/ABC", "https://x/?batch=%00"]:
        r = pack.look(demo, t); assert not r["batch"] or r["key"], t

def test_a_failed_batch_is_caught_from_the_pack(demo):
    from app import lists
    recall.load_file(demo, "sep.csv", ("product,brand,batch,expiry,maker,reason,month\n" + "\n".join(",".join(f'"{r[c]}"' for c in lists.COLS) for r in lists.read_csv(lists.SAMPLE) if r["month"] == "SEP-2026")).encode())
    r = pack.look(demo, "Brand Name: Ondansetron Hydrochloride Injection IP Batch No: NON09 Exp: 06/2028"); assert r["status"] == "STOP" and r["lots"][0]["state"] == "held" and not r["lots"][0]["clash"] and r["listed"][0]["month"] == "SEP-2026"
    r = pack.look(demo, f"(01){G}(17)280600(10)NON09"); assert r["status"] == "CHECK" and "Compare the medicine name" in r["reason"] and r["listed"]                # no name in the code, so a person compares it
    r = pack.look(demo, f"(01){G}(17)270200(10)NON09"); assert r["lots"][0]["clash"]                                                                               # the bill and the pack disagree about the expiry
    r = pack.look(demo, "Brand Name: Cetirizine Tablets Batch No: NON09 Exp: 01/2030"); assert r["status"] == "NOT_LISTED"                                         # same number, another medicine
    r = pack.look(demo, "Batch No: QQ1122 Exp 01/2025"); assert (r["status"], r["lots"], r["near"], r["expired"]) == ("NOT_LISTED", [], [], True)
    r = pack.look(demo, "Batch No: BN54936"); assert r["lots"] == [] and [l["batch"] for l in r["near"]] == ["BN54935"]                                              # one character off what the bill said

def test_a_label_opens_only_its_own_batch(demo):
    for l in stock.lots(demo)[:8]:
        x = papers.label(demo, l["id"], "http://192.168.1.5:8000"); assert x["url"] == f"http://192.168.1.5:8000/#/lot/{l['id']}/{l['batch_key']}" and pack.look(demo, x["url"])["lot_id"] == l["id"] and x["svg"].startswith("<svg")
    a, b = stock.lots(demo)[:2]; r = pack.look(demo, f"http://x/#/lot/{a['id']}/{b['batch_key']}"); assert r["lot_id"] is None and "another register" in r["problem"] and [l["id"] for l in r["lots"]] == [b["id"]]
    for bad in ("javascript:alert(1)", "http://x/<script>", 'http://x"', "ftp://x", ""):
        with pytest.raises(Problem): papers.label(demo, a["id"], bad)

def test_the_printed_code_can_be_read_back(demo):
    """Draw the code as a printer would, and read it with a separate QR reader."""
    cv = pytest.importorskip("zxingcpp"); from PIL import Image; import segno
    l = stock.lots(demo)[0]; url = papers.label(demo, l["id"], "http://192.168.1.5:8000")["url"]; b = io.BytesIO(); segno.make(url, error="m", micro=False).save(b, kind="png", scale=4, border=4); assert cv.read_barcodes(Image.open(b))[0].text == url

def test_hold_notices_name_the_right_places_and_say_when_they_are_practice(demo):
    l = by(demo, "SST25006"); n = papers.notices(demo, l["id"])["notices"]; assert [x["id"][0] for x in n] == ["d"] and n[0]["text"].startswith("PRACTICE MESSAGE, not a real notice") and "We have 20 in store." in n[0]["text"]
    ok = by(demo, "BN54935")
    with pytest.raises(Problem) as e: papers.notices(demo, ok["id"])
    assert e.value.code == "not_held"
    stock.issue(demo, ok["id"], 5, "Ward A", uuid.uuid4().hex); stock.issue(demo, ok["id"], 7, "Ward B", uuid.uuid4().hex); v = demo.execute("SELECT MAX(id) FROM list_versions").fetchone()[0]
    demo.execute("INSERT INTO recall_matches (lot_id, failed_batch, kind, why, product, maker, month, reason, version_id, decision) VALUES (?, 'BN54935', 'failed', 'x', 'X', 'Y', 'OCT-2026', 'Assay.', ?, 'hold')", (ok["id"], v))
    n = {x["name"]: x["text"] for x in papers.notices(demo, ok["id"])["notices"]}; assert len(n) == 4 and "Ward B: 7\nWard A: 5" in n["All wards that have it"] and "Ward A" not in n["Ward B"] and "Ward B: 7" in n["Ward B"] and "failed list for Oct 2026. Reason given: Assay." in n["Ward A"]
    demo.execute("UPDATE bills SET synthetic = 0"); assert "PRACTICE" not in papers.notices(demo, ok["id"])["notices"][0]["text"] and not any("safe" in t.lower() for t in n.values())

def sheet(data): ws = openpyxl.load_workbook(io.BytesIO(data)); rows = list(ws.worksheets[0].iter_rows(values_only=True)); return rows[0], rows[1:], ws

def test_every_file_agrees_with_the_register(demo):
    c = TestClient(app); g = lambda u: c.get(f"/api/export/{u}"); every = stock.lots(demo)
    h, rows, wb = sheet(g("stock.xlsx?finished=true").content); i = {n: k for k, n in enumerate(h)}; assert len(rows) == len(every) and sum(r[i["In store"]] for r in rows) == sum(l["left"] for l in every) and all(isinstance(r[i["Batch"]], str) for r in rows)
    assert {r[i["Batch"]] for r in rows} == {l["batch"] for l in every} and any(str(b.value).startswith("All bills and stock") for b in wb["About this file"]["B"])
    h, rows, _ = sheet(g("movements.xlsx").content); i = {n: k for k, n in enumerate(h)}; tot = {}
    for r in rows: tot[r[i["Batch"]]] = tot.get(r[i["Batch"]], 0) + r[i["Quantity"]]
    assert tot == {b: sum(l["left"] for l in every if l["batch"] == b) for b in {l["batch"] for l in every}}
    text = g("stock.csv?expiry=6").content.decode("utf-8-sig"); lines = list(csv.reader(io.StringIO(text))); assert len(lines) - 1 == len(stock.search(demo, expiry="6")["lots"]) and re.fullmatch(r"\d\d/20\d\d", lines[1][2])
    h, rows, _ = sheet(g("expiry.xlsx?months=60").content); assert sum(r[5] for r in rows) == sum(x["packs"] for x in returns.overview(demo, 60)["groups"]); assert len(sheet(g("recall.xlsx").content)[1]) == len(recall.overview(demo)["matches"])
    l = by(demo, "SST25006"); n = returns.start(demo, l["sources"][0]["distributor_id"], [l["id"]]); h, rows, wb = sheet(g(f"note/{n['id']}.xlsx").content); assert rows[0][2] == "SST25006" and rows[0][4] == 20 and f"{rows[0][6]:.2f}" == n["worth"]
    assert g("nothing.xlsx").status_code == 422 and g("stock.pdf").status_code in (404, 422) and g("note/99.xlsx").status_code == 404 and "attachment" in g("recall.csv").headers["content-disposition"]

def test_text_from_a_bill_never_runs_as_a_formula(demo):
    demo.execute("UPDATE lots SET product = '=HYPERLINK(\"http://x\",\"y\")', batch = '00123' WHERE id = 1"); _, data = papers.export(demo, "stock", "xlsx", finished=True); ws = openpyxl.load_workbook(io.BytesIO(data)).worksheets[0]
    c = next(r for r in ws.iter_rows() if r[1].value == "00123"); assert c[0].data_type == "s" and c[0].value.startswith("=HYPERLINK") and c[1].data_type == "s"
    assert "'=HYPERLINK" in papers.export(demo, "stock", "csv", finished=True)[1].decode("utf-8-sig")
