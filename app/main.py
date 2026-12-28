"""Dawa Rok server.   uvicorn app.main:app --port 8000"""
import asyncio, contextlib, re, sys, pathlib
from typing import Annotated, Literal
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))      # common.py lives at the top level
from fastapi import Depends, FastAPI, File, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StrictInt, StringConstraints
from . import base, home, lists, pack, papers, reader, recall, returns, stock, store, visitors


@contextlib.asynccontextmanager
async def start(_):
    if visitors.ON: await asyncio.to_thread(visitors.prepare)
    yield


app = FastAPI(title="Dawa Rok", lifespan=start); MAX_BYTES = 20 * 1024 * 1024
if visitors.ON: app.add_middleware(visitors.PerVisitor)
Values = dict[str, str | None]
RequestId = Annotated[str, StringConstraints(min_length=8, max_length=64)]


class Settle(BaseModel): key: str; values: Values | None = None
class NewRow(BaseModel): sr: str | None = None; values: Values
class Save(BaseModel): another_page: bool = False; without_second: bool = False
class Issue(BaseModel): lot_id: int; qty: StrictInt; place: str; request_id: RequestId
class Return(BaseModel): lot_id: int; qty: StrictInt; place_id: int; request_id: RequestId
class Code(BaseModel): text: Annotated[str, StringConstraints(min_length=1, max_length=4000)]
class NewNote(BaseModel): distributor_id: int; lots: list[int] = []
class NoteText(BaseModel): from_name: str | None = None; remarks: str | None = None
class Line(BaseModel): qty: StrictInt; reason: str | None = None
class Decision(BaseModel): decision: Literal["hold", "not_same"]; note: str | None = None


def db():
    c = base.connect()
    try: yield c
    finally: c.close()


@app.exception_handler(base.Problem)
def problem(_: Request, e: base.Problem): return JSONResponse({"message": e.message, "code": e.code}, e.status)

@app.exception_handler(RequestValidationError)
def bad_request(_: Request, e): return JSONResponse({"message": "Type a whole quantity of 1 or more." if any("qty" in x["loc"] for x in e.errors()) else "Something in this form is not filled in correctly.", "code": "bad_value"}, 422)

@app.get("/api/status")
def status(c=Depends(db)): return {"patram": reader.live(), "list": lists.current(c).info, "synthetic": c.execute("SELECT 1 FROM bills WHERE synthetic LIMIT 1").fetchone() is not None, "demo": visitors.ON}

@app.post("/api/demo/start-again", status_code=204)
def start_again():
    if not visitors.ON: raise base.Problem(404, "This is not the public demo.", "missing")
    visitors.start_again()

@app.get("/api/today")
def today(c=Depends(db)): return home.today(c)

@app.get("/api/find")
def find(q: str = "", c=Depends(db)): return home.find(c, q[:100])

@app.get("/api/samples")
def samples(c=Depends(db)): return store.list_samples(c)

def _sample(name):
    p = next((p for p in store.samples().values() if store.sample_name(p) == name), None)
    if not p: raise base.Problem(404, "This sample does not exist.", "missing")
    return p

@app.get("/api/samples/{name}/small")
def sample_small(name: str): return FileResponse(home.thumb(_sample(name), name), headers={"Cache-Control": "private, max-age=86400"})
@app.post("/api/samples/{name}")
def add_sample(name: str, c=Depends(db)): return store.add_page(c, _sample(name).read_bytes())

@app.post("/api/bills")
def add_bill(photo: UploadFile = File(...), c=Depends(db)):
    data = photo.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES: raise base.Problem(413, "This photo is larger than 20 MB.", "too_big")
    return store.add_page(c, data)

@app.get("/api/bills")
def bills(c=Depends(db)): return store.recent(c)
@app.get("/api/bills/{bid}")
def bill(bid: int, c=Depends(db)): return store.view(c, bid)
@app.patch("/api/bills/{bid}")
def edit_header(bid: int, a: Values, c=Depends(db)): return store.edit_header(c, bid, a)
@app.delete("/api/bills/{bid}", status_code=204)
def discard(bid: int, c=Depends(db)): store.discard(c, bid)
@app.post("/api/bills/{bid}/second")
def second(bid: int, c=Depends(db)): return store.second_look(c, bid)
@app.post("/api/bills/{bid}/settle")
def settle(bid: int, a: Settle, c=Depends(db)): return store.settle(c, bid, a.key, a.values)
@app.post("/api/bills/{bid}/rows")
def add_row(bid: int, a: NewRow, c=Depends(db)): return store.add_row(c, bid, a.sr, a.values)
@app.patch("/api/bills/{bid}/rows/{rid}")
def edit_row(bid: int, rid: int, a: Values, c=Depends(db)): return store.edit_row(c, bid, rid, a)
@app.delete("/api/bills/{bid}/rows/{rid}")
def remove_row(bid: int, rid: int, c=Depends(db)): return store.remove_row(c, bid, rid)
@app.post("/api/bills/{bid}/save")
def save(bid: int, a: Save, c=Depends(db)): return store.save(c, bid, a.another_page, a.without_second)

@app.get("/api/stock")
def search(q: str = "", distributor: int | None = None, expiry: str = "", finished: bool = False, c=Depends(db)): return stock.search(c, q[:100], distributor, expiry, finished)
@app.get("/api/lots/{lot_id}")
def trail(lot_id: int, c=Depends(db)): return stock.trail(c, lot_id)
@app.get("/api/places")
def places(c=Depends(db)): return {"places": stock.places(c), "recent": stock.recent_issues(c)}
@app.post("/api/issues")
def issue(a: Issue, c=Depends(db)): return stock.issue(c, a.lot_id, a.qty, a.place, a.request_id)
@app.post("/api/returns")
def give_back(a: Return, c=Depends(db)): return stock.give_back(c, a.lot_id, a.qty, a.place_id, a.request_id)

@app.get("/api/lots/{lot_id}/notices")
def notices(lot_id: int, c=Depends(db)): return papers.notices(c, lot_id)
@app.get("/api/lots/{lot_id}/label")
def label(lot_id: int, at: str, c=Depends(db)): return papers.label(c, lot_id, at[:200])
@app.post("/api/pack")
def scan(a: Code, c=Depends(db)): return pack.look(c, a.text)

TYPES = {"xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "csv": "text/csv; charset=utf-8"}
def _file(got, kind): return Response(got[1], media_type=TYPES[kind], headers={"Content-Disposition": f'attachment; filename="{got[0]}"', "Cache-Control": "no-store"})
@app.get("/api/export/stock.{kind}")
def export_stock(kind: Literal["xlsx", "csv"], q: str = "", distributor: int | None = None, expiry: str = "", finished: bool = False, c=Depends(db)): return _file(papers.export(c, "stock", kind, q=q[:100], distributor=distributor, expiry=expiry, finished=finished), kind)
@app.get("/api/export/note/{nid}.{kind}")
def export_note(nid: int, kind: Literal["xlsx", "csv"], c=Depends(db)): return _file(papers.export(c, "note", kind, note_id=nid), kind)
@app.get("/api/export/{what}.{kind}")
def export(what: Literal["movements", "recall", "expiry"], kind: Literal["xlsx", "csv"], months: Annotated[int, Query(ge=0, le=60)] = 3, c=Depends(db)): return _file(papers.export(c, what, kind, months=months), kind)

@app.get("/api/expiry")
def expiry(months: Annotated[int, Query(ge=0, le=60)] = 3, c=Depends(db)): return returns.overview(c, months)
@app.post("/api/notes")
def start_note(a: NewNote, c=Depends(db)): return returns.start(c, a.distributor_id, a.lots)
@app.get("/api/notes/{nid}")
def note(nid: int, c=Depends(db)): return returns.note(c, nid)
@app.patch("/api/notes/{nid}")
def edit_note(nid: int, a: NoteText, c=Depends(db)): return returns.edit(c, nid, a.model_dump())
@app.delete("/api/notes/{nid}", status_code=204)
def discard_note(nid: int, c=Depends(db)): returns.discard(c, nid)
@app.put("/api/notes/{nid}/lines/{lot_id}")
def put_line(nid: int, lot_id: int, a: Line, c=Depends(db)): return returns.put_line(c, nid, lot_id, a.qty, a.reason)
@app.delete("/api/notes/{nid}/lines/{lot_id}")
def drop_line(nid: int, lot_id: int, c=Depends(db)): return returns.drop_line(c, nid, lot_id)
@app.post("/api/notes/{nid}/lines/{lot_id}/refused")
def refused(nid: int, lot_id: int, c=Depends(db)): return returns.refused(c, nid, lot_id)
@app.post("/api/notes/{nid}/send")
def send_note(nid: int, c=Depends(db)): return returns.send(c, nid)

@app.get("/api/recall")
def recall_overview(c=Depends(db)): return recall.overview(c)
@app.post("/api/recall/file")
def recall_file(file: UploadFile = File(...), c=Depends(db)):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES: raise base.Problem(413, "This file is larger than 20 MB.", "too_big")
    return recall.load_file(c, file.filename or "list file", data)
@app.post("/api/recall/cdsco")
def recall_cdsco(c=Depends(db)): return recall.saved_cdsco(c) if visitors.ON else recall.start_cdsco()
@app.get("/api/recall/cdsco")
def recall_progress(): return recall.job
@app.post("/api/recall/matches/{mid}")
def decide(mid: int, a: Decision, c=Depends(db)): return recall.decide(c, mid, a.decision, a.note)

def _page(name):
    f = base.data() / "pages" / name
    if not re.fullmatch(r"[0-9a-f]{64}\.(jpg|png|webp)", name) or not f.exists(): raise base.Problem(404, "This page image is missing.", "missing")
    return f

KEEP = {"Cache-Control": "private, max-age=31536000, immutable"}
@app.get("/api/pages/{name}")
def page(name: str): return FileResponse(_page(name), headers=KEEP)
@app.get("/api/pages/{name}/small")
def page_small(name: str): return FileResponse(home.thumb(_page(name), name.split(".")[0]), headers=KEEP)


if (reader.ROOT / "web/dist").exists(): app.mount("/", StaticFiles(directory=reader.ROOT / "web/dist", html=True))
