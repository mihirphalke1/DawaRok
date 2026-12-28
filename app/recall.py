"""Load a new failed list, recheck everything ever received, and record what a person decides."""
import csv, importlib.util, io, threading
from common import month_year, split_batches
from . import base, lists, stock, visitors
from .base import Problem, tx

_spec = importlib.util.spec_from_file_location("get_list", base.ROOT / "1_get_list.py")
cdsco = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(cdsco)
job, _lock = {"running": False}, threading.Lock()


def load_rows(db, name, source, rows):
    with tx(db):
        added = lists.add_rows(db, name, source, rows)
        if not added: return {"added": 0, "rechecked": 0, "failed": 0, "close": 0, "list": lists.current(db).info}
        new = lists.build(db); out = {"added": added, **lists.recheck(db, new), "list": new.info}
    return out


def load_file(db, name, data):
    try: text = data.decode("utf-8-sig")
    except UnicodeDecodeError: text = data.decode("latin-1")
    try: rows = [{(k or "").strip().lower(): v for k, v in r.items() if isinstance(v, str)} for r in csv.DictReader(io.StringIO(text, newline=""))]
    except csv.Error: rows = []
    if not rows or not {"product", "batch", "expiry", "month"} <= set(rows[0]): raise Problem(422, "This is not a failed list. It needs the columns product, batch, expiry and month.", "bad_file")
    bad = next((i for i, r in enumerate(rows, 2) if not month_year(r.get("month"))), None)
    if bad: raise Problem(422, f"Line {bad} has no usable month, so nothing was loaded. Write it like Nov-2026.", "bad_file")
    if not any(split_batches(r.get("batch")) for r in rows): raise Problem(422, "No batch numbers were found in this list, so nothing was loaded.", "bad_file")
    key = lambda r: tuple(" ".join((r.get(c) or "").split()) for c in ("product", "batch", "month"))
    sample = {key(r) for r in rows} <= {key(r) for r in lists.read_csv(lists.SAMPLE)}      # the bundled sample must keep its label
    return load_rows(db, name[:80], "sample" if sample else "file", rows)


def start_cdsco():
    """Fetch from the CDSCO site in the background. Months already saved are not asked for again, except the newest two."""
    with _lock:
        if job["running"]: return job
        job.clear(); job.update(running=True, done=0, total=0)
    threading.Thread(target=_cdsco, daemon=True).start(); return job


def saved_cdsco(db):
    """The public demo does not send visitors to the CDSCO site. It loads the copy of the full list that is saved in this project."""
    return {"running": False, "result": load_rows(db, "CDSCO list, saved copy", "cdsco", visitors.once("saved list", lambda: lists.read_csv(lists.FULL))), "missed": []}


def _cdsco():
    end = {}
    try:
        db = base.connect()
        try:
            info = lists.current(db).info; raw = base.data() / "cdsco"; up = month_year(info["up_to"])
            years = None if info["sample"] or not up else [str(y) for y in range(up[0], stock.today().year + 1)]
            missed = cdsco.download(raw, years, newest=2, say=lambda s: None, step=lambda d, t: job.update(done=d, total=t))
            if missed is None: end = {"error": "The CDSCO site did not answer. Your list and stock are unchanged. Try again later, or load a list file."}
            else:
                rows = [r for r in cdsco.rows_from(raw) if month_year(r["month"])]
                if rows and sum(not r["batch"] for r in rows) > len(rows) / 10: end = {"error": "The CDSCO site has changed its format, so nothing was loaded."}
                else: end = {"result": load_rows(db, "CDSCO website", "cdsco", rows) if rows else None, "missed": missed}
        finally: db.close()
    except Exception as e: end = {"error": f"The list could not be loaded ({type(e).__name__}). Your list and stock are unchanged."}
    job.update(**end); job["running"] = False


def overview(db):
    out = []
    for m in db.execute("SELECT * FROM recall_matches ORDER BY decision = 'not_same', decision = 'hold', id DESC"):
        l = stock.lot(db, m["lot_id"])
        if m["decision"] == "open" and l["state"] == "held": continue      # already stopped. It is asked if that hold is ever released
        out.append({**dict(m), "lot": {k: l[k] for k in ("id", "product", "batch", "expiry", "left", "received", "out", "sent", "state", "at")}, "from": sorted({s["distributor"] for s in l["sources"]})})
    return {"list": lists.current(db).info, "matches": out, "lots": db.execute("SELECT COUNT(*) FROM lots").fetchone()[0], "job": dict(job),
            "versions": [dict(r) for r in db.execute("SELECT * FROM list_versions ORDER BY id DESC LIMIT 10")]}


def decide(db, match_id, decision, note):
    with tx(db):
        m = db.execute("SELECT * FROM recall_matches WHERE id = ?", (match_id,)).fetchone(); note = " ".join((note or "").split())[:300] or None
        if not m: raise Problem(404, "This match does not exist.", "missing")
        if decision == "not_same" and m["kind"] == "failed" and not note: raise Problem(422, "Batch and medicine match a failed batch. Write why this is not the same one before releasing it.", "need_note")
        ids = [match_id]
        if decision == "not_same":        # the person has read the number on the pack, which also settles every other number that is only close to it
            key = db.execute("SELECT batch_key FROM lots WHERE id = ?", (m["lot_id"],)).fetchone()[0]
            if m["failed_batch"] != key: ids += [r[0] for r in db.execute("SELECT id FROM recall_matches WHERE lot_id = ? AND decision = 'open' AND failed_batch <> ? AND id <> ?", (m["lot_id"], key, match_id))]
        for i in ids: db.execute("UPDATE recall_matches SET decision = ?, decided_by = 'person', note = ?, version_id = ?, decided_at = CURRENT_TIMESTAMP WHERE id = ?", (decision, note, lists.newest(db), i))
    return stock.trail(db, m["lot_id"])
