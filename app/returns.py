"""What expires soon, grouped by the distributor it came from, and the return notes that send stock back.
A draft reserves nothing. Stock leaves the store only when a person marks the note as sent."""
from . import evidence as ev, lists, stock
from .base import Problem, tx
from common import month_year


def _share(db):
    """How much of each lot each distributor supplied and has not been given back: {(lot, distributor): qty}."""
    return {(r[0], r[1]): r[2] for r in db.execute("SELECT lot_id, distributor_id, SUM(qty) FROM supplied GROUP BY lot_id, distributor_id")}


def _paper(db, where="", args=()):
    """The newest bill line for each lot from each distributor: its rate, bill number and date."""
    q = f"""SELECT m.lot_id, b.distributor_id, r.rate, b.id AS bill_id, b.bill_no, b.bill_date, r.id AS row_id FROM movements m JOIN bill_rows r ON r.id = m.bill_row_id JOIN bills b ON b.id = r.bill_id {where} ORDER BY m.id"""
    return {(r["lot_id"], r["distributor_id"]): dict(r) for r in db.execute(q, args)}


def _worth(qty, rate): r = ev.money(rate); return None if r is None else r * qty
def _text(d): return None if d is None else f"{d:.2f}"
def _sum(xs): xs = [x for x in xs if x is not None]; return sum(xs) if xs else None


def why(l):
    if l["state"] == "held" and l["match"]: return f"On the CDSCO failed list, {ev.show_month(month_year(l['match']['month']))}"
    return "Expired" if l["expired"] else "Near expiry" if l["expiry"] and l["expiry"] <= stock._months_on(12) else "Return"


def overview(db, months):
    """Everything still in the store or at a ward that has expired, or will within this many months."""
    until = stock._months_on(months); share, paper = _share(db), _paper(db); names = dict(db.execute("SELECT id, name FROM distributors").fetchall())
    drafts = {r["distributor_id"]: r["id"] for r in db.execute("SELECT id, distributor_id FROM return_notes WHERE status = 'draft'")}
    noted = {(r["lot_id"], r["distributor_id"]): r["qty"] for r in db.execute("SELECT x.lot_id, n.distributor_id, x.qty FROM return_lines x JOIN return_notes n ON n.id = x.note_id WHERE n.status = 'draft'")}
    groups, blank, seen = {}, 0, set()
    for l in stock.lots(db):
        if not (l["left"] or l["out"]): continue
        if not l["expiry"]: blank += 1; continue
        if l["expiry"] > until: continue
        for did in dict.fromkeys(s["distributor_id"] for s in l["sources"]):
            here = share.get((l["id"], did), 0)
            if here <= 0: continue
            can = min(l["left"], here); p = paper[l["id"], did]; seen.add(l["id"])
            groups.setdefault(did, []).append({**{k: l[k] for k in ("id", "product", "batch", "expiry", "expired", "state", "left", "out", "at")}, "can": can, "on_note": noted.get((l["id"], did), 0),
                                               "bill_id": p["bill_id"], "bill_no": p["bill_no"], "row_id": p["row_id"], "rate": p["rate"], "worth": _worth(can, p["rate"])})
    out = [{"id": d, "name": names[d], "lots": sorted(ls, key=lambda l: (l["expiry"], l["product"].upper())), "packs": sum(l["can"] for l in ls), "expired": sum(l["expired"] for l in ls),
            "worth": _text(_sum(l["worth"] for l in ls)), "unpriced": sum(l["worth"] is None and l["can"] > 0 for l in ls), "draft": drafts.get(d)} for d, ls in groups.items()]
    for g in out:
        for l in g["lots"]: l["worth"] = _text(l["worth"])
    return {"months": months, "until": until, "batches": len(seen), "no_expiry": blank, "groups": sorted(out, key=lambda g: (g["lots"][0]["expiry"], g["name"].upper())), "notes": notes(db), "list": lists.current(db).info}


def notes(db):
    return [dict(r) for r in db.execute("""SELECT n.id, n.status, d.name AS distributor, n.created_at, n.sent_at, COUNT(x.id) AS lines, COALESCE(SUM(x.qty), 0) AS packs,
              (SELECT COUNT(*) FROM movements m JOIN return_lines y ON y.id = m.return_line_id WHERE y.note_id = n.id AND m.kind = 'refused') AS refused
              FROM return_notes n JOIN distributors d ON d.id = n.distributor_id LEFT JOIN return_lines x ON x.note_id = n.id GROUP BY n.id ORDER BY n.status = 'sent', n.id DESC LIMIT 50""")]


def note(db, nid):
    n = db.execute("SELECT n.*, d.name AS distributor FROM return_notes n JOIN distributors d ON d.id = n.distributor_id WHERE n.id = ?", (nid,)).fetchone()
    if not n: raise Problem(404, "This return note does not exist.", "missing")
    n = dict(n); did, draft = n["distributor_id"], n["status"] == "draft"; share, paper = _share(db), _paper(db, "WHERE b.distributor_id = ?", (did,))
    lots = {l["id"]: l for l in stock.lots(db)}; can = {i: min(l["left"], share.get((i, did), 0)) for i, l in lots.items()}; back = {r[0] for r in db.execute("SELECT return_line_id FROM movements WHERE kind = 'refused'")}
    lines = []
    for r in db.execute("SELECT * FROM return_lines WHERE note_id = ? ORDER BY id", (nid,)):
        l, p, w = lots[r["lot_id"]], paper[r["lot_id"], did], None; w = _worth(r["qty"], p["rate"])
        lines.append({"lot_id": l["id"], "product": l["product"], "batch": l["batch"], "expiry": l["expiry"], "state": l["state"], "qty": r["qty"], "reason": r["reason"], "rate": _text(ev.money(p["rate"])), "worth": w,
                      "bill_id": p["bill_id"], "bill_no": p["bill_no"], "bill_date": p["bill_date"], "row_id": p["row_id"], "out": l["out"], "can": can[l["id"]] if draft else None,
                      "short": draft and r["qty"] > can[l["id"]], "refused": r["id"] in back})
    live = [x for x in lines if not x["refused"]]; have = {x["lot_id"] for x in lines}
    more = [{"id": i, "product": l["product"], "batch": l["batch"], "expiry": l["expiry"], "state": l["state"], "can": can[i], "why": why(l)} for i, l in lots.items() if draft and can[i] > 0 and i not in have]
    more.sort(key=lambda l: (l["state"] != "held", l["expiry"] == "", l["expiry"], l["product"].upper()))
    n.update(packs=sum(x["qty"] for x in live), worth=_text(_sum(x["worth"] for x in live)), unpriced=sum(x["worth"] is None for x in live), more=more,
             synthetic=db.execute("SELECT 1 FROM bills WHERE distributor_id = ? AND synthetic LIMIT 1", (did,)).fetchone() is not None)
    for x in lines: x["worth"] = _text(x["worth"])
    return {**n, "lines": lines}


def _draft(db, nid):
    n = note(db, nid)
    if n["status"] != "draft": raise Problem(409, "This note has been sent, so it cannot be changed.", "sent")
    return n


def start(db, distributor_id, lot_ids):
    """Open this distributor's draft, or begin one, with these batches on it at the most that can go back."""
    with tx(db):
        if not db.execute("SELECT 1 FROM distributors WHERE id = ?", (distributor_id,)).fetchone(): raise Problem(404, "This distributor does not exist.", "missing")
        share, lots = _share(db), {l["id"]: l for l in stock.lots(db)}
        put = [(i, min(lots[i]["left"], share.get((i, distributor_id), 0)), why(lots[i])) for i in dict.fromkeys(lot_ids) if i in lots]; put = [x for x in put if x[1] > 0]
        old = db.execute("SELECT id FROM return_notes WHERE distributor_id = ? AND status = 'draft'", (distributor_id,)).fetchone()
        if not put and not old: raise Problem(409, "None of this is in the store. Take it back from the wards first.", "empty")
        if old: nid = old["id"]
        else:
            last = db.execute("SELECT from_name FROM return_notes WHERE from_name <> '' ORDER BY id DESC LIMIT 1").fetchone()
            nid = db.execute("INSERT INTO return_notes (distributor_id, from_name) VALUES (?,?)", (distributor_id, last["from_name"] if last else "")).lastrowid
        db.executemany("INSERT OR IGNORE INTO return_lines (note_id, lot_id, qty, reason) VALUES (?,?,?,?)", [(nid, *x) for x in put])      # a line already on the draft keeps what the person typed
    return note(db, nid)


def edit(db, nid, values):
    with tx(db):
        _draft(db, nid)
        for f, most in (("from_name", 80), ("remarks", 300)):
            if values.get(f) is not None: db.execute(f"UPDATE return_notes SET {f} = ? WHERE id = ?", (" ".join(values[f].split())[:most], nid))
    return note(db, nid)


def put_line(db, nid, lot_id, qty, reason=None):
    with tx(db):
        n = _draft(db, nid); old = next((x for x in n["lines"] if x["lot_id"] == lot_id), None); new = next((x for x in n["more"] if x["id"] == lot_id), None)
        if not old and not new: raise Problem(409, f"None of this batch from {n['distributor']} is in the store.", "short")
        most = (old or new)["can"]; stock._whole(qty); reason = " ".join((reason or "").split())[:120] or (old["reason"] if old else new["why"])
        if qty > most: raise Problem(409, f"Only {most} of batch {(old or new)['batch'] or 'without a number'} can go back to {n['distributor']}.", "short")
        db.execute("INSERT INTO return_lines (note_id, lot_id, qty, reason) VALUES (?,?,?,?) ON CONFLICT (note_id, lot_id) DO UPDATE SET qty = excluded.qty, reason = excluded.reason", (nid, lot_id, qty, reason))
    return note(db, nid)


def drop_line(db, nid, lot_id):
    with tx(db): _draft(db, nid); db.execute("DELETE FROM return_lines WHERE note_id = ? AND lot_id = ?", (nid, lot_id))
    return note(db, nid)


def discard(db, nid):
    with tx(db): _draft(db, nid); db.execute("DELETE FROM return_notes WHERE id = ?", (nid,))


def send(db, nid):
    """The goods have left. Every line is checked again, and either all of them leave the store or none do."""
    with tx(db):
        n = note(db, nid)
        if n["status"] == "draft":                       # a second tap changes nothing
            if not n["lines"]: raise Problem(409, "This note has no medicines on it.", "empty")
            bad = next((x for x in n["lines"] if x["short"]), None)
            if bad: raise Problem(409, f"Only {bad['can']} of {bad['product']}, batch {bad['batch'] or 'without a number'}, can go back now. Correct that line first.", "short")
            for r in db.execute("SELECT id, lot_id, qty FROM return_lines WHERE note_id = ? ORDER BY id", (nid,)).fetchall():
                db.execute("INSERT INTO movements (lot_id, kind, qty, return_line_id) VALUES (?, 'sent', ?, ?)", (r["lot_id"], -r["qty"], r["id"]))
            db.execute("UPDATE return_notes SET status = 'sent', sent_at = CURRENT_TIMESTAMP WHERE id = ?", (nid,))
    return note(db, nid)


def refused(db, nid, lot_id):
    """The distributor did not take this line, or it was marked sent by mistake. It goes back into the store."""
    with tx(db):
        r = db.execute("SELECT x.id, x.qty, n.status FROM return_lines x JOIN return_notes n ON n.id = x.note_id WHERE n.id = ? AND x.lot_id = ?", (nid, lot_id)).fetchone()
        if not r or r["status"] != "sent": raise Problem(409, "This line has not been sent.", "not_sent")
        if not db.execute("SELECT 1 FROM movements WHERE return_line_id = ? AND kind = 'refused'", (r["id"],)).fetchone():
            db.execute("INSERT INTO movements (lot_id, kind, qty, return_line_id) VALUES (?, 'refused', ?, ?)", (lot_id, r["qty"], r["id"]))
    return note(db, nid)
