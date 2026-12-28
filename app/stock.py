"""What is in the store, what went to each ward, and the trail of one batch. Every number is a sum of movements."""
import datetime, json
from common import LOOKALIKE, clean_batch, month_year
from . import lists
from .base import Problem, tx

STATE = """(SELECT CASE WHEN SUM(decision = 'hold') > 0 THEN 'held' WHEN SUM(decision = 'open') > 0 THEN 'look' END FROM recall_matches r WHERE r.lot_id = l.id)"""


def today(): return datetime.date.today()
def expired(ym): return bool(ym) and tuple(map(int, ym.split("-"))) < (today().year, today().month)      # usable to the end of the printed month


def _lots(db, where="", args=()):
    q = f"""SELECT l.id, l.product, l.batch, l.batch_key, l.expiry, {STATE} AS state,
              COALESCE(SUM(m.qty), 0) AS left, COALESCE(SUM(CASE WHEN m.kind = 'receive' THEN m.qty END), 0) AS received,
              -COALESCE(SUM(CASE WHEN m.kind IN ('issue', 'return') THEN m.qty END), 0) AS out, -COALESCE(SUM(CASE WHEN m.kind IN ('sent', 'refused') THEN m.qty END), 0) AS sent
            FROM lots l JOIN movements m ON m.lot_id = l.id {where} GROUP BY l.id ORDER BY l.product COLLATE NOCASE, l.expiry = '', l.expiry, l.id"""
    out = {r["id"]: {**dict(r), "expired": expired(r["expiry"]), "sources": [], "at": [], "match": None, "cleared": None} for r in db.execute(q, args)}
    for r in db.execute(f"""SELECT m.lot_id, m.qty, b.id AS bill_id, b.bill_no, b.bill_date, p.source, d.id AS distributor_id, d.name AS distributor, r.id AS row_id
                           FROM movements m JOIN lots l ON l.id = m.lot_id JOIN bill_rows r ON r.id = m.bill_row_id JOIN bills b ON b.id = r.bill_id
                           JOIN page_reads p ON p.id = b.page_read_id JOIN distributors d ON d.id = b.distributor_id {where} ORDER BY m.id""", args):
        out[r["lot_id"]]["sources"].append({k: r[k] for k in r.keys() if k != "lot_id"})
    for r in db.execute(f"""SELECT m.lot_id, p.id, p.name, -SUM(m.qty) AS qty FROM movements m JOIN lots l ON l.id = m.lot_id JOIN places p ON p.id = m.place_id {where}
                           GROUP BY m.lot_id, p.id HAVING SUM(m.qty) < 0 ORDER BY SUM(m.qty), p.name""", args): out[r["lot_id"]]["at"].append({"id": r["id"], "name": r["name"], "qty": r["qty"]})
    for r in db.execute(f"SELECT x.* FROM recall_matches x JOIN lots l ON l.id = x.lot_id {where} ORDER BY x.decision <> 'hold', x.id DESC", args):
        l = out.get(r["lot_id"])
        if l and l["match"] is None and r["decision"] != "not_same": l["match"] = dict(r)
        if l and r["decision"] == "not_same" and r["failed_batch"] == l["batch_key"]: l["cleared"] = r["month"]      # this number is on the list, but a person said it is another batch
    return out


def lots(db): return list(_lots(db).values())


def _finds(lot, words):
    """Every word must be in the medicine name or the batch number. O and 0, or I and 1, count as the same in a batch."""
    name, look = lot["product"].upper(), lot["batch_key"].translate(LOOKALIKE)
    return all(w in name or ((b := clean_batch(w).translate(LOOKALIKE)) and b in look) for w in words)


def _months_on(n): t = today(); y, m = divmod(t.year * 12 + t.month - 1 + n, 12); return f"{y}-{m+1:02d}"


def _finished(l):
    """None left in the store. A failed batch, or one in question, is never finished while a ward still has some."""
    return l["left"] == 0 and not (l["out"] and l["state"] in ("held", "look"))

def search(db, q="", distributor=None, expiry="", finished=False):
    """expiry: '' any, 'expired', 'none' (not printed), or a number of months from now."""
    every = list(_lots(db).values()); words = q.upper().split(); out = []
    for l in every:
        if not finished and _finished(l): continue
        if words and not _finds(l, words): continue
        if distributor and all(s["distributor_id"] != distributor for s in l["sources"]): continue
        if expiry == "expired" and not l["expired"]: continue
        if expiry == "none" and l["expiry"]: continue
        if expiry.isdigit() and (not l["expiry"] or l["expired"] or l["expiry"] > _months_on(int(expiry))): continue
        out.append(l)
    out.sort(key=lambda l: (l["state"] is None, l["state"] != "held"))                            # held first, then ones to look at
    return {"lots": out, "total": sum(not _finished(l) for l in every), "finished": sum(_finished(l) for l in every), "list": lists.current(db).info,
            "distributors": [dict(r) for r in db.execute("SELECT id, name FROM distributors ORDER BY name COLLATE NOCASE")]}


def lot(db, lot_id):
    l = _lots(db, "WHERE l.id = ?", (lot_id,)).get(lot_id)
    if not l: raise Problem(404, "This batch does not exist.", "missing")
    return l


def trail(db, lot_id):
    l = lot(db, lot_id)
    l["places"] = [dict(r) for r in db.execute("""SELECT p.id, p.name, -SUM(CASE WHEN m.kind = 'issue' THEN m.qty ELSE 0 END) AS issued, SUM(CASE WHEN m.kind = 'return' THEN m.qty ELSE 0 END) AS returned,
                     -SUM(m.qty) AS net FROM movements m JOIN places p ON p.id = m.place_id WHERE m.lot_id = ? GROUP BY p.id ORDER BY net DESC, p.name""", (lot_id,))]
    l["returned"] = [dict(r) for r in db.execute("""SELECT n.id AS note_id, d.name AS distributor, -SUM(m.qty) AS qty FROM movements m JOIN return_lines x ON x.id = m.return_line_id JOIN return_notes n ON n.id = x.note_id
                     JOIN distributors d ON d.id = n.distributor_id WHERE m.lot_id = ? GROUP BY n.id HAVING SUM(m.qty) < 0 ORDER BY n.id""", (lot_id,))]
    l["moves"] = [dict(r) for r in db.execute("""SELECT m.id, m.kind, ABS(m.qty) AS qty, m.created_at, p.id AS place_id, p.name AS place, b.id AS bill_id, b.bill_no, b.bill_date, d.name AS distributor, r.id AS row_id, n.id AS note_id
                     FROM movements m LEFT JOIN places p ON p.id = m.place_id LEFT JOIN bill_rows r ON r.id = m.bill_row_id LEFT JOIN bills b ON b.id = r.bill_id
                     LEFT JOIN return_lines x ON x.id = m.return_line_id LEFT JOIN return_notes n ON n.id = x.note_id LEFT JOIN distributors d ON d.id = COALESCE(b.distributor_id, n.distributor_id)
                     WHERE m.lot_id = ? ORDER BY m.id""", (lot_id,))]
    for s in l["sources"]:                                                                       # the line on the paper, so the screen can show it
        p = db.execute("SELECT p.image_file, p.outlines, r.sr FROM bill_rows r JOIN bills b ON b.id = r.bill_id JOIN page_reads p ON p.id = b.page_read_id WHERE r.id = ?", (s["row_id"],)).fetchone()
        s["image"], s["outline"] = f"/api/pages/{p['image_file']}", json.loads(p["outlines"]).get((p["sr"] or "").strip(" .)"))
    l["matches"] = [dict(r) for r in db.execute("SELECT * FROM recall_matches WHERE lot_id = ? ORDER BY id DESC", (lot_id,))]; l["list"] = lists.current(db).info
    return l


def places(db): return [dict(r) for r in db.execute("""SELECT p.id, p.name, MAX(m.id) AS last FROM places p LEFT JOIN movements m ON m.place_id = p.id GROUP BY p.id ORDER BY last DESC, p.name""")]


def recent_issues(db):
    return [dict(r) for r in db.execute("""SELECT m.id, m.kind, ABS(m.qty) AS qty, m.created_at, p.name AS place, l.id AS lot_id, l.product, l.batch FROM movements m
              JOIN places p ON p.id = m.place_id JOIN lots l ON l.id = m.lot_id ORDER BY m.id DESC LIMIT 12""")]


def _whole(qty):
    if not 1 <= qty <= 999_999: raise Problem(422, "Type a whole quantity of 1 or more.", "bad_value")
    return qty


def issue(db, lot_id, qty, place, request_id):
    """Send stock to a ward or counter."""
    with tx(db):
        if not db.execute("SELECT 1 FROM movements WHERE request_id = ?", (request_id,)).fetchone():       # a repeat of the same request changes nothing
            l = lot(db, lot_id); _whole(qty); name = " ".join(place.split())
            if not name or len(name) > 60: raise Problem(422, "Choose a ward or counter.", "bad_value")
            if l["state"] == "held": raise Problem(409, "This batch is on hold and cannot be issued.", "held")
            if l["state"] == "look": raise Problem(409, "This batch is close to a failed one. Look at the pack in Recall first.", "look")
            if l["expired"]: raise Problem(409, "This batch has expired and cannot be issued.", "expired")
            if qty > l["left"]: raise Problem(409, f"Only {l['left']} left in this batch.", "short")
            db.execute("INSERT OR IGNORE INTO places (name, name_key) VALUES (?,?)", (name, name.casefold()))
            pid = db.execute("SELECT id FROM places WHERE name_key = ?", (name.casefold(),)).fetchone()["id"]
            db.execute("INSERT INTO movements (lot_id, kind, qty, place_id, request_id) VALUES (?, 'issue', ?, ?, ?)", (lot_id, -qty, pid, request_id))
    return trail(db, lot_id)


def give_back(db, lot_id, qty, place_id, request_id):
    """A ward sends stock back to the store. Allowed on held and expired batches, because that is how they are collected."""
    with tx(db):
        if not db.execute("SELECT 1 FROM movements WHERE request_id = ?", (request_id,)).fetchone():
            p = next((p for p in trail(db, lot_id)["places"] if p["id"] == place_id), None); _whole(qty)
            if not p or qty > p["net"]: raise Problem(409, f"{p['name'] if p else 'This place'} holds only {p['net'] if p else 0} of this batch.", "short")
            db.execute("INSERT INTO movements (lot_id, kind, qty, place_id, request_id) VALUES (?, 'return', ?, ?, ?)", (lot_id, qty, place_id, request_id))
    return trail(db, lot_id)
