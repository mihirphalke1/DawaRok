"""Bills, the questions about them, and saving them into stock."""
import datetime, functools, hashlib, io, json, re
from PIL import Image, UnidentifiedImageError
from common import clean_batch, clean_name, month_year
from . import base, evidence as ev, lists, names, reader, visitors
from .base import Problem, ROOT, tx
from .lines import row_outlines

CELLS = ("product", "batch", "expiry", "qty", "rate", "amount")
KINDS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}


@functools.lru_cache(1)
def samples():
    """The synthetic bills anyone can try. practice/ holds one bill that the practice store has never seen. A store may delete them all."""
    return {hashlib.sha256(p.read_bytes()).hexdigest(): p for d in ("practice", "eval_practice", "dev") if (ROOT / "bills" / d).is_dir() for p in sorted((ROOT / "bills" / d).iterdir()) if p.suffix in (".png", ".jpg")}


@functools.lru_cache(1)
def levels(): return {k: v["level"] for k, v in json.loads((ROOT / "bills/eval_practice/answers.json").read_text(encoding="utf-8")).items()}


def sample_name(p): return p.stem if p.parent.name == "dev" else f"{p.parent.name}_{p.stem}"


def list_samples(db):
    """Each sample with a saved reply, and whether that bill is in stock already. A clear scan and a poor photo of one bill count as the same bill.
    Pretend reads are offered only when there is no page that Patram has really read."""
    saved = {r[0] for r in db.execute("SELECT p.image_sha FROM bills b JOIN page_reads p ON p.id = b.page_read_id WHERE b.status = 'saved'")}
    bill = lambda p: sample_name(p) if p.parent.name == "eval_practice" else sample_name(p).rsplit("_", 1)[0]; done = {bill(p) for sha, p in samples().items() if sha in saved}
    look = lambda p: {"fair": "Phone photo", "poor": "Poor photo", "bad": "Very poor photo"}[levels()[p.name]] if p.parent.name == "eval_practice" else "Poor photo" if p.stem.endswith("_dirty") else "Clear scan"
    have = {sha: src for sha in samples() if (src := reader.saved(sha))}; best = "patram" if "patram" in have.values() else "pretend"
    return [{"name": sample_name(p), "bill": bill(p), "look": look(p), "source": best, "in_stock": bill(p) in done} for sha, p in sorted(samples().items(), key=lambda x: x[1].parent.name != "eval_practice") if have.get(sha) == best]      # phone photos first


# ---------- adding a page

def add_page(db, data):
    sha = hashlib.sha256(data).hexdigest()
    old = db.execute("SELECT b.id FROM bills b JOIN page_reads p ON p.id = b.page_read_id WHERE p.image_sha = ?", (sha,)).fetchone()
    if old: return view(db, old["id"]) | {"already": True}
    try:
        with Image.open(io.BytesIO(data)) as im: ext = KINDS.get(im.format); im.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError): ext = None
    if not ext: raise Problem(415, "This file is not a photo the app can open. Use a JPG or PNG.", "bad_file")
    f = base.data() / "pages" / f"{sha}.{ext}"; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(data)
    try: got = reader.read_page(f, sha)
    except reader.NotConnected:
        f.unlink(missing_ok=True)                                        # a photo that cannot be read is not kept
        raise Problem(503, "Patram is not connected, and there is no saved read for this page.", "not_connected")
    except reader.ReadFailed as e: raise Problem(502, f"Patram did not answer ({e}). Your photo is fine. Try again.", "read_failed")
    page = reader.parse_page(got["raw"])
    if not page["rows"]: raise Problem(422, "No medicine rows were found on this page. Take the photo again with the whole table in view.", "no_rows")
    nums = ev.serials(page["rows"]); outlines = visitors.once((sha, max(nums)), lambda: row_outlines(f, max(nums))) if nums else {}
    second = reader.saved_second(sha) if got["source"] == "patram" else None      # pretend reads never get a real second look
    state = "done" if second is not None else "waiting" if got["source"] == "patram" and outlines and reader.live() else "none"
    with tx(db):
        pid = db.execute("INSERT INTO page_reads (image_sha, image_file, source, model, prompt_sig, raw, complete, seconds, outlines, second, second_state) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                         (sha, f.name, got["source"], got.get("model"), reader.PROMPT_SIG, got["raw"], page["complete"], got.get("seconds"), json.dumps(outlines), json.dumps(second or {}, ensure_ascii=False), state)).lastrowid
        bid = db.execute("INSERT INTO bills (page_read_id, doc_type, distributor, bill_no, bill_date, total, synthetic) VALUES (?,?,?,?,?,?,?)",
                         (pid, page["doc_type"], page["distributor"], page["bill_no"], page["bill_date"], page["total"], sha in samples())).lastrowid
        for i, r in enumerate(page["rows"], 1):
            db.execute(f"INSERT INTO bill_rows (bill_id, pos, sr, {', '.join(CELLS)}, as_read) VALUES (?,?,?,?,?,?,?,?,?,?)",
                       (bid, i, r["sr"], *(r[c] for c in CELLS), json.dumps(r, ensure_ascii=False)))
        sync(db, bid)
    return view(db, bid)


def second_look(db, bid):
    """Read the rows again, enlarged. A difference becomes a question. No value changes by itself."""
    b, _ = load(db, bid)
    if b["status"] != "draft" or b["second_state"] in ("none", "done"): return view(db, bid)
    pid = b["page_read_id"]
    try: got, state = reader.second_look(base.data() / "pages" / b["image_file"], b["image_sha"], json.loads(b["outlines"])), "done"
    except (reader.NotConnected, reader.ReadFailed): got, state = {}, "failed"
    with tx(db):
        db.execute("UPDATE page_reads SET second = ?, second_state = ? WHERE id = ?", (json.dumps(got, ensure_ascii=False), state, pid))
        if db.execute("SELECT 1 FROM bills WHERE id = ? AND status = 'draft'", (bid,)).fetchone(): sync(db, bid)      # it may have been saved or dropped meanwhile
    return view(db, bid)


# ---------- reading back

def load(db, bid):
    b = db.execute("SELECT b.*, p.source, p.model, p.seconds, p.complete, p.outlines, p.image_file, p.image_sha, p.second, p.second_state FROM bills b JOIN page_reads p ON p.id = b.page_read_id WHERE b.id = ?", (bid,)).fetchone()
    if not b: raise Problem(404, "This bill does not exist.", "missing")
    b = dict(b); b["confirmed"] = json.loads(b["confirmed"]); b["second"] = {int(k): v for k, v in json.loads(b["second"]).items()}
    rows = [dict(r) for r in db.execute("SELECT * FROM bill_rows WHERE bill_id = ? ORDER BY pos, id", (bid,))]
    for r in rows: r["confirmed"] = json.loads(r["confirmed"])
    return b, rows


def seen_words(db):
    """Words of the medicine names already in stock. A person has accepted those, so they are not asked about again."""
    return frozenset(w for (p,) in db.execute("SELECT DISTINCT product FROM lots") for w in names.words(p))


def unseen(b): return b["source"] == "patram" and b["second_state"] in ("none", "done") and not b["second"]      # no second look was possible
def seller_key(name): return clean_name(name) or name.upper()


def new_seller(db, b):
    """When Patram gets the distributor wrong, it gives the buyer, whose name is on the bill too. Returns and recalls depend on this name,
    so the first bill from anyone is asked about, once. After that the register knows them."""
    if not b["distributor"] or db.execute("SELECT 1 FROM distributors WHERE name_key = ?", (seller_key(b["distributor"]),)).fetchone(): return []
    d = {"row_id": None, "sr": None, "grp": "distributor", "fields": ["distributor"], "sig": f"seller|{seller_key(b['distributor'])}",
         "reasons": [{"kind": "seller", "text": f"This is the first bill from “{b['distributor']}”. Make sure it is the seller, not the buyer"}]}
    return [d] if b["confirmed"].get("distributor") != d["sig"] else []


def doubts(db, b, rows): return ev.find_doubts(b, rows, b["complete"], lists.current(db).check, seen=seen_words(db), second=b["second"], unseen=unseen(b)) + new_seller(db, b)


def value_of(b, rows, d):
    src = b if d["row_id"] is None else next((r for r in rows if r["id"] == d["row_id"]), {})
    return json.dumps({f: src.get(f) for f in d["fields"]}, ensure_ascii=False)


def sync(db, bid):
    """Keep a record of every question raised. One that stops applying by itself is marked cleared."""
    b, rows = load(db, bid); now = doubts(db, b, rows)
    was = {(r["row_id"], r["grp"], r["sig"]): r["id"] for r in db.execute("SELECT * FROM doubts WHERE bill_id = ? AND outcome = 'open'", (bid,))}
    for d in now:
        if was.pop((d["row_id"], d["grp"], d["sig"]), None) is None:
            db.execute("INSERT INTO doubts (bill_id, row_id, grp, sig, kinds, reasons, before) VALUES (?,?,?,?,?,?,?)",
                       (bid, d["row_id"], d["grp"], d["sig"], ",".join(x["kind"] for x in d["reasons"]), " / ".join(x["text"] for x in d["reasons"]), value_of(b, rows, d)))
    for i in was.values(): db.execute("UPDATE doubts SET outcome = 'cleared', settled_at = CURRENT_TIMESTAMP WHERE id = ?", (i,))
    return b, rows, now


def view(db, bid):
    b, rows = load(db, bid); failed = lists.current(db); lines = json.loads(b["outlines"]); out = []
    lot_of = dict(db.execute("SELECT m.bill_row_id, m.lot_id FROM movements m JOIN bill_rows r ON r.id = m.bill_row_id WHERE r.bill_id = ?", (bid,)).fetchall())
    for r in rows:
        status, why, m = failed.check(r) if r["batch"] != "" else ("UNREAD", "No batch number is printed, so it cannot be checked", None)
        read = json.loads(r["as_read"]) if r["as_read"] else None
        out.append({"id": r["id"], "lot_id": lot_of.get(r["id"]), "sr": r["sr"], **{c: r[c] for c in CELLS}, "added": read is None,
                    "changed": [c for c in CELLS if read and read[c] != r[c]], "outline": lines.get((r["sr"] or "").strip(" .)")),
                    "list": {"status": status, "reason": why, "listed_as": m and {"product": m["product"], "batch": m["key"], "month": m["month"], "why": m["reason"]}}})
    ds = [] if b["status"] == "saved" else doubts(db, b, rows)
    for d in ds:
        n = d["sr"] if d["row_id"] else (d["grp"].split(":")[1] if ":" in d["grp"] else None)
        d["key"] = f"{d['row_id'] or 'bill'}:{d['grp']}"; d["outline"] = lines.get(str(n or "").strip(" .)")); del d["sig"]
    settled = db.execute("SELECT COUNT(*) FROM doubts WHERE bill_id = ? AND outcome <> 'open'", (bid,)).fetchone()[0]
    return {"id": b["id"], "status": b["status"], "source": b["source"], "second": b["second_state"], "model": b["model"], "seconds": b["seconds"], "synthetic": bool(b["synthetic"]),
            "image": f"/api/pages/{b['image_file']}", **{f: b[f] for f in ("distributor", "bill_no", "bill_date", "total", "saved_at", "created_at")},
            "rows": out, "doubts": ds, "settled": settled, "list": failed.info}


def recent(db):
    q = """SELECT b.id, b.status, b.distributor, b.bill_no, b.bill_date, b.total, b.synthetic, b.created_at, b.saved_at, p.source, '/api/pages/' || p.image_file || '/small' AS small, (SELECT COUNT(*) FROM bill_rows r WHERE r.bill_id = b.id) AS rows
           FROM bills b JOIN page_reads p ON p.id = b.page_read_id ORDER BY b.id DESC LIMIT 50"""
    out = [dict(r) for r in db.execute(q)]
    for r in out: r["open"] = 0 if r["status"] == "saved" else len(doubts(db, *load(db, r["id"])))
    return out


# ---------- the person's answers

def draft(db, bid):
    b, rows = load(db, bid)
    if b["status"] != "draft": raise Problem(409, "This bill is already saved to stock.", "saved")
    return b, rows


def clean(v):
    v = " ".join(str(v).split()) if v is not None else ""
    if len(v) > 200: raise Problem(422, "That value is too long.", "bad_value")
    return v


def check_values(vals, blank_ok=()):
    """Refuse only what stock cannot hold. Odd but possible values stay the person's choice."""
    for f, v in vals.items():
        if v == "" and f in blank_ok: continue
        bad = {"product": not v and "Type the medicine name.", "batch": not clean_batch(v) and "Type the batch number, or choose “Not printed”.",
               "expiry": month_year(v) is None and "Type the expiry as month and year, like 08/27.", "qty": ev.quantity(v) is None and "Type a whole quantity, like 20 or 10+1.",
               "rate": v != "" and ev.money(v) is None and "The rate must be a number.", "amount": v != "" and ev.money(v) is None and "The amount must be a number.",
               "total": v != "" and ev.money(v) is None and "The total must be a number.", "bill_date": ev.bill_date(v) is None and "Type the date like 23/11/2026.",
               "distributor": not v and "Type the distributor's name.", "bill_no": not v and "Type the bill number."}[f]
        if bad: raise Problem(422, bad, "bad_value")


def _confirm(db, bid, row_id, grps, before):
    """Mark these groups as looked at, for the values they hold now. If the values change later, the question can return.
    A value a person has just typed can hold a slip too. If it still looks wrong, it is asked about once more, not accepted in silence."""
    b, rows = load(db, bid); r = next((r for r in rows if r["id"] == row_id), None); target = b if row_id is None else r
    t = {**target, "confirmed": {}}; today = datetime.date.today()
    found = ev.bill_doubts(t, rows, b["complete"], today, b["second"], unseen(b)) + new_seller(db, t) if row_id is None else ev.row_doubts(t, lists.current(db).check, today, seen_words(db), b["second"])
    slip = lambda d: any(x["kind"] not in ("unread", "seller") for x in d["reasons"]) and any(before.get(f) != target[f] for f in d["fields"])
    c = {**target["confirmed"], **{d["grp"]: d["sig"] for d in found if d["grp"] in grps and not slip(d)}}
    db.execute(f"UPDATE {'bills' if row_id is None else 'bill_rows'} SET confirmed = ? WHERE id = ?", (json.dumps(c, ensure_ascii=False), target["id"]))


def settle(db, bid, key, values=None):
    """Answer one question: keep what was read (values is None) or replace it."""
    with tx(db):
        b, rows = draft(db, bid)
        d = next((d for d in doubts(db, b, rows) if f"{d['row_id'] or 'bill'}:{d['grp']}" == key), None)
        if not d: raise Problem(409, "This question is already settled.", "settled")
        src = b if d["row_id"] is None else next(r for r in rows if r["id"] == d["row_id"])
        new = {f: clean(values[f]) if values and f in values else src[f] for f in d["fields"]}
        check_values({f: v if v is not None else "" for f, v in new.items()}, ("batch", "expiry") if values else ())
        changed = any((new[f] or None) != src[f] or (new[f] == "" and src[f] is None and f in ("batch", "expiry")) for f in d["fields"])
        if changed:
            table = "bills" if d["row_id"] is None else "bill_rows"
            for f, v in new.items(): db.execute(f"UPDATE {table} SET {f} = ? WHERE id = ?", (v if v != "" or f in ("batch", "expiry") else None, src["id"]))
        db.execute("UPDATE doubts SET outcome = ?, after = ?, settled_at = CURRENT_TIMESTAMP WHERE bill_id = ? AND row_id IS ? AND grp = ? AND outcome = 'open'",
                   ("changed" if changed else "kept", json.dumps(new, ensure_ascii=False), bid, d["row_id"], d["grp"]))
        _confirm(db, bid, d["row_id"], [d["grp"]], src); sync(db, bid)
    return view(db, bid)


def edit_row(db, bid, row_id, values):
    with tx(db):
        b, rows = draft(db, bid); r = next((r for r in rows if r["id"] == row_id), None)
        if not r: raise Problem(404, "This row does not exist.", "missing")
        new = {f: clean(v) for f, v in values.items() if f in CELLS}; check_values(new, ("batch", "expiry"))
        for f, v in new.items(): db.execute(f"UPDATE bill_rows SET {f} = ? WHERE id = ?", (v if v != "" or f in ("batch", "expiry") else None, row_id))
        _confirm(db, bid, row_id, [g for g, fs in ev.ROW_GROUPS.items() if set(fs) & set(new)], r); sync(db, bid)
    return view(db, bid)


def edit_header(db, bid, values):
    with tx(db):
        b, _ = draft(db, bid); new = {f: clean(v) for f, v in values.items() if f in (*ev.HEADER, "total")}; check_values(new)
        for f, v in new.items(): db.execute(f"UPDATE bills SET {f} = ? WHERE id = ?", (v or None, bid))
        _confirm(db, bid, None, list(new), b); sync(db, bid)
    return view(db, bid)


def add_row(db, bid, sr, values):
    with tx(db):
        _, rows = draft(db, bid); new = {f: clean(values.get(f)) for f in CELLS}; check_values(new, ("batch", "expiry")); sr = clean(sr) or None
        nums = [(int(m[0]), r["pos"]) for r in rows if (m := re.match(r"\d+", r["sr"] or ""))]; n = int(sr) if sr and sr.isdigit() else None
        pos = max((p for s, p in nums if n and s < n), default=0 if n else max((r["pos"] for r in rows), default=0)) + 0.5
        rid = db.execute(f"INSERT INTO bill_rows (bill_id, pos, sr, {', '.join(CELLS)}) VALUES (?,?,?,?,?,?,?,?,?)",
                         (bid, pos, sr, *(new[c] if new[c] != "" or c in ("batch", "expiry") else None for c in CELLS))).lastrowid
        db.execute("UPDATE doubts SET outcome = 'changed', after = ?, settled_at = CURRENT_TIMESTAMP WHERE bill_id = ? AND grp = ? AND outcome = 'open'",
                   (json.dumps(new, ensure_ascii=False), bid, f"missing:{sr}"))
        _confirm(db, bid, rid, list(ev.ROW_GROUPS), {}); sync(db, bid)
    return view(db, bid)


def remove_row(db, bid, row_id):
    with tx(db):
        _, rows = draft(db, bid)
        if not any(r["id"] == row_id for r in rows): raise Problem(404, "This row does not exist.", "missing")
        if len(rows) == 1: raise Problem(409, "A bill needs at least one row. Discard the bill instead.", "last_row")
        db.execute("DELETE FROM bill_rows WHERE id = ?", (row_id,)); sync(db, bid)
    return view(db, bid)


def discard(db, bid):
    """Drop an unsaved draft. The photo and the reply stay on disk, so adding it again costs no new read."""
    with tx(db): draft(db, bid); db.execute("DELETE FROM bills WHERE id = ?", (bid,))


# ---------- into stock

def save(db, bid, another_page=False, without_second=False):
    with tx(db):
        b, rows = draft(db, bid)
        if b["second_state"] in ("waiting", "failed") and not without_second: raise Problem(409, "Patram has not finished its second look at the rows.", "second_look")
        left = doubts(db, b, rows)
        if left: raise Problem(409, f"{len(left)} question{'s are' if len(left) > 1 else ' is'} still open.", "open")
        key = seller_key(b["distributor"])
        db.execute("INSERT OR IGNORE INTO distributors (name, name_key) VALUES (?,?)", (b["distributor"], key))
        did = db.execute("SELECT id FROM distributors WHERE name_key = ?", (key,)).fetchone()["id"]
        twin = db.execute("SELECT id FROM bills WHERE status = 'saved' AND distributor_id = ? AND UPPER(bill_no) = UPPER(?)", (did, b["bill_no"])).fetchone()
        if twin and not another_page: raise Problem(409, f"Bill {b['bill_no']} from {b['distributor']} is already in stock. Saving it again would count the medicines twice.", "same_bill")
        for r in rows:
            check_values({f: r[f] if r[f] is not None else "" for f in CELLS}, ("batch", "expiry"))
            ym = month_year(r["expiry"]) if r["expiry"] else None; exp = f"{ym[0]}-{ym[1]:02d}" if ym else ""
            keys = (clean_name(r["product"]) or r["product"].upper(), clean_batch(r["batch"]), exp)
            db.execute("INSERT OR IGNORE INTO lots (product, batch, expiry, product_key, batch_key) VALUES (?,?,?,?,?)", (r["product"], r["batch"], exp, keys[0], keys[1]))
            lot = db.execute("SELECT id FROM lots WHERE product_key = ? AND batch_key = ? AND expiry = ?", keys).fetchone()["id"]
            db.execute("INSERT INTO movements (lot_id, kind, qty, bill_row_id) VALUES (?, 'receive', ?, ?)", (lot, sum(ev.quantity(r["qty"])), r["id"]))
            lists.match_lot(db, lot, seen_on_bill=True)
        db.execute("UPDATE bills SET status = 'saved', distributor_id = ?, saved_at = CURRENT_TIMESTAMP WHERE id = ?", (did, bid))
    return view(db, bid)

