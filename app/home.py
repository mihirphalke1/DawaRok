"""The Today screen, the search box, and small pictures of bills."""
import io
from PIL import Image, ImageOps
from common import LOOKALIKE, clean_batch, month_year
from . import base, lists, returns, stock, store


def today(db):
    """What needs a person now, then what is coming, then what just happened."""
    every = [l for l in stock.lots(db)]; have = [l for l in every if l["left"] > 0]
    held = sorted((l for l in every if l["state"] == "held" and (l["left"] or l["out"])), key=lambda l: -l["out"])      # what is already at a ward is the most urgent
    soon = sorted((l for l in have if l["expiry"] and not l["state"]), key=lambda l: (l["expiry"], l["product"]))
    bills = store.recent(db)
    last = dict(db.execute("SELECT 'b' || r.bill_id, MAX(m.id) FROM movements m JOIN bill_rows r ON r.id = m.bill_row_id GROUP BY 1").fetchall()); last |= dict(db.execute("SELECT 'n' || x.note_id, MAX(m.id) FROM movements m JOIN return_lines x ON x.id = m.return_line_id WHERE m.kind = 'sent' GROUP BY 1").fetchall())
    moved = [{"n": r["id"], "what": r["kind"], "at": r["created_at"], "qty": r["qty"], "title": r["product"], "batch": r["batch"], "place": r["place"], "lot_id": r["lot_id"]} for r in stock.recent_issues(db)]
    came = [{"n": last.get(f"b{b['id']}", 0), "what": "bill", "at": b["saved_at"], "qty": b["rows"], "title": b["distributor"], "batch": b["bill_no"], "place": None, "bill_id": b["id"]} for b in bills if b["status"] == "saved"]
    gone = [{"n": last.get(f"n{n['id']}", 0), "what": "note", "at": n["sent_at"], "qty": n["packs"], "title": n["distributor"], "batch": None, "place": None, "note_id": n["id"]} for n in returns.notes(db) if n["status"] == "sent"]
    return {"held": held, "look": [l for l in have if l["state"] == "look"], "drafts": [b for b in bills if b["status"] == "draft"], "expired": sum(l["expired"] for l in have),
            "expiring": [l for l in soon if not l["expired"]][:7], "latest": sorted(moved + came + gone, key=lambda x: x["n"], reverse=True)[:8], "list": lists.current(db).info, "bills": len(bills),
            "totals": {"packs": sum(l["left"] for l in have), "batches": len(have), "medicines": len({l["product"].upper() for l in have}), "at_wards": sum(l["out"] for l in every)}}


def find(db, q):
    """Search stock, finished batches included, and the failed list by batch number. A batch need not be in stock to be looked up."""
    q = " ".join(q.split()); info = lists.current(db).info; key = clean_batch(q); look = key.translate(LOOKALIKE); listed = {}
    if not q: return {"lots": [], "more": 0, "listed": [], "list": info, "batch_like": False}
    lots = stock.search(db, q, finished=True)["lots"]; batch_like = len(key) >= 3 and any(c.isdigit() for c in key)
    if batch_like:
        for r in lists.current(db).rows:
            if look in r["look"]:
                rank = (r["key"] != key, r["look"] != look, not r["key"].startswith(key), len(r["key"])); old = listed.get((r["key"], r["product"]))
                if not old or (month_year(r["month"]) or (0, 0)) > old["when"]: listed[r["key"], r["product"]] = {"batch": r["key"], "product": r["product"], "maker": r["maker"].split(",")[0].strip(), "month": r["month"], "reason": r["reason"],
                                                                                                                "exact": r["key"] == key, "rank": rank, "when": month_year(r["month"]) or (0, 0)}
    top = sorted(listed.values(), key=lambda r: r["rank"])[:6]
    return {"lots": lots[:7], "more": max(0, len(lots) - 7), "listed": [{k: v for k, v in r.items() if k not in ("rank", "when")} for r in top], "list": info, "batch_like": batch_like}


def thumb(path, name):
    """A small copy for lists. A phone photo is several megabytes, and a list may show fifty."""
    f = base.data() / "pages/small" / f"{name}.jpg"
    if not f.exists():
        out = io.BytesIO()
        with Image.open(path) as im: im = ImageOps.exif_transpose(im).convert("RGB"); im.thumbnail((360, 480)); im.save(out, "JPEG", quality=82)
        f.parent.mkdir(parents=True, exist_ok=True); part = f.with_suffix(f".{id(out)}.part"); part.write_bytes(out.getvalue()); part.replace(f)
    return f
