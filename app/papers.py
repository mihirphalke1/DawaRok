"""Things that leave the app: a hold notice to send, a label to print, and Excel or CSV files."""
import csv, datetime, io, re
from decimal import Decimal
from zoneinfo import ZoneInfo
import segno
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter
from common import month_year
from . import evidence as ev, lists, recall, returns, stock
from .base import Problem

IST = ZoneInfo("Asia/Kolkata")
def _month(ym): return ev.show_month(tuple(map(int, ym.split("-")))) if ym else "not printed"
def _is_practice(db, lot_id=None):
    return db.execute("SELECT 1 FROM bills b" + (" JOIN bill_rows r ON r.bill_id = b.id JOIN movements m ON m.bill_row_id = r.id WHERE m.lot_id = ? AND b.synthetic" if lot_id else " WHERE b.synthetic") + " LIMIT 1", (lot_id,) if lot_id else ()).fetchone() is not None


# ---------- hold notice

def notices(db, lot_id):
    """One message for all wards that hold the batch, one for each of them, and one for each distributor. A person edits and sends it."""
    l = stock.trail(db, lot_id)
    if l["state"] != "held": raise Problem(409, "This batch is not on hold, so there is nothing to tell anyone.", "not_held")
    m = l["match"]; name = [l["product"], f"Batch {l['batch']}, expiry {_month(l['expiry'])}"]; head = ["PRACTICE MESSAGE, not a real notice. All data in it is synthetic.", ""] if _is_practice(db, lot_id) else []
    listed = f"This batch matches the CDSCO failed list for {ev.show_month(month_year(m['month']))}." + (f" Reason given: {m['reason'].strip().rstrip('.')}." if m["reason"].strip() else ""); at = l["at"]
    def ward(ps): return "\n".join([*head, "*Stop using this batch*", *name, "", listed, "", "Our register shows:", *(f"{p['name']}: {p['qty']}" for p in ps), "", "Please check the batch number on each pack, keep these aside, and send them back to the store."])
    def dist(d):
        ss = [s for s in l["sources"] if s["distributor_id"] == d]
        return "\n".join([*head, "*Failed batch, held for return*", *name, "", listed, "", *(f"You supplied {s['qty']} on bill {s['bill_no']}, dated {s['bill_date']}." for s in ss), f"We have {l['left']} in store" + (f" and are collecting {l['out']} from our wards." if l["out"] else "."), "", "Please confirm how you will take this batch back."])
    out = ([{"id": "wards", "name": "All wards that have it", "text": ward(at)}] if len(at) > 1 else []) + [{"id": f"p{p['id']}", "name": p["name"], "text": ward([p])} for p in at]
    return {"notices": out + [{"id": f"d{d}", "name": n, "text": dist(d)} for d, n in dict.fromkeys((s["distributor_id"], s["distributor"]) for s in l["sources"])]}


# ---------- label

def label(db, lot_id, at):
    """A QR code that opens this batch's trail. The batch number is inside it, so a label can never open a different batch."""
    if not re.fullmatch(r"https?://[A-Za-z0-9.\-]+(?::\d{1,5})?|https?://\[[0-9A-Fa-f:]+\](?::\d{1,5})?", at): raise Problem(422, "This address cannot be printed on a label.", "bad_value")
    l = stock.lot(db, lot_id); url = f"{at}/#/lot/{l['id']}/{l['batch_key']}"
    return {"url": url, "svg": segno.make(url, error="m", micro=False).svg_inline(border=4, omitsize=True), "lot": l, "practice": _is_practice(db, lot_id), "list": lists.current(db).info}


# ---------- Excel and CSV

def _status(l, info):
    if l["state"] == "held": return f"On hold, listed {ev.show_month(month_year(l['match']['month']))}" if l["match"] else "On hold"
    if l["state"] == "look": return f"Close to failed batch {l['match']['failed_batch']}. Look at the pack"
    if l["cleared"]: return f"Number is on the list ({ev.show_month(month_year(l['cleared']))}). Marked as a different batch"
    return f"Not on the {'sample ' if info['sample'] else ''}list up to {info['up_to']}" if l["batch"] else "Cannot be checked without a batch number"


def _when(utc): return datetime.datetime.fromisoformat(utc).replace(tzinfo=datetime.timezone.utc).astimezone(IST).replace(tzinfo=None)
def _expiry(ym): return datetime.date(*map(int, ym.split("-")), 1) if ym else None
def _money(s): return Decimal(s) if s is not None else None


def table(db, what, months=3, note_id=None, **filters):
    """Returns (file name, title, columns, rows, facts about the file)."""
    info = lists.current(db).info; facts = []
    if what == "stock":
        ls = stock.search(db, **filters)["lots"]
        cols = ["Medicine", "Batch", "Expiry", "In store", "At wards", "Where at wards", "Sent back", "Received", "Failed list", "Distributor", "Bills"]
        rows = [[l["product"], l["batch"], _expiry(l["expiry"]), l["left"], l["out"], ", ".join(f"{p['name']} {p['qty']}" for p in l["at"]), l["sent"], l["received"], _status(l, info), ", ".join(dict.fromkeys(s["distributor"] for s in l["sources"])), ", ".join(dict.fromkeys(s["bill_no"] for s in l["sources"]))] for l in ls]
        if any(filters.values()): facts.append(("Filters", "Only the batches that matched the filters on the Stock screen"))
        return "stock", "Stock register", cols, rows, facts
    if what == "movements":
        cols = ["Date and time (IST)", "What", "Medicine", "Batch", "Expiry", "Quantity", "From or to", "Bill or note"]; say = {"receive": "Received", "issue": "Issued", "return": "Back from ward", "sent": "Sent back to distributor", "refused": "Not taken by distributor"}
        rows = [[_when(r["created_at"]), say[r["kind"]], r["product"], r["batch"], _expiry(r["expiry"]), r["qty"], r["place"] or r["distributor"], r["bill_no"] or (f"Return note {r['note_id']}" if r["note_id"] else "")] for r in db.execute("""
            SELECT m.*, l.product, l.batch, l.expiry, p.name AS place, b.bill_no, n.id AS note_id, d.name AS distributor FROM movements m JOIN lots l ON l.id = m.lot_id LEFT JOIN places p ON p.id = m.place_id LEFT JOIN bill_rows r ON r.id = m.bill_row_id
            LEFT JOIN bills b ON b.id = r.bill_id LEFT JOIN return_lines x ON x.id = m.return_line_id LEFT JOIN return_notes n ON n.id = x.note_id LEFT JOIN distributors d ON d.id = COALESCE(b.distributor_id, n.distributor_id) ORDER BY m.id""")]
        return "movements", "Every movement", cols, rows, [("Quantity", "Plus is into the store, minus is out of it. The sum for a batch is what is in the store")]
    if what == "recall":
        cols = ["Medicine", "Batch", "Expiry", "Result", "Failed batch", "Listed", "Reason given", "Maker on the list", "Received", "In store", "At wards", "Where at wards", "Sent back", "Distributor", "Note"]
        say = {"hold": "On hold", "open": "Close match, look at the pack", "not_same": "Marked as a different batch"}
        rows = [[m["lot"]["product"], m["lot"]["batch"], _expiry(m["lot"]["expiry"]), say[m["decision"]], m["failed_batch"], _expiry("%d-%02d" % month_year(m["month"])), m["reason"], m["maker"], m["lot"]["received"], m["lot"]["left"], m["lot"]["out"],
                 ", ".join(f"{p['name']} {p['qty']}" for p in m["lot"]["at"]), m["lot"]["sent"], ", ".join(m["from"]), m["note"] or ""] for m in sorted(recall.overview(db)["matches"], key=lambda m: ("hold", "open", "not_same").index(m["decision"]))]      # on paper, what must be stopped comes first
        return "recall", "Failed list matches", cols, rows, facts
    if what == "expiry":
        o = returns.overview(db, months); cols = ["Distributor", "Medicine", "Batch", "Expiry", "Expired", "In store, can go back", "At wards", "Bill rate", "Value at bill rate", "Bill"]
        rows = [[g["name"], l["product"], l["batch"], _expiry(l["expiry"]), "Yes" if l["expired"] else "No", l["can"], l["out"], ev.money(l["rate"]), _money(l["worth"]), l["bill_no"]] for g in o["groups"] for l in g["lots"]]
        return "expiry", f"Expired, or expires by {_month(o['until'])}", cols, rows, [("Value", "Rate on your bill times quantity. Discount and GST are not worked out")]
    n = returns.note(db, note_id); cols = ["No.", "Medicine", "Batch", "Expiry", "Quantity", "Rate", "Amount", "Reason", "Bill", "Bill date"] + (["Taken back"] if any(x["refused"] for x in n["lines"]) else [])
    rows = [[i, x["product"], x["batch"], _expiry(x["expiry"]), x["qty"], _money(x["rate"]), _money(x["worth"]), x["reason"], x["bill_no"], x["bill_date"]] + (["Not taken by the distributor" if x["refused"] else ""] if len(cols) > 10 else []) for i, x in enumerate(n["lines"], 1)]
    facts = [("To", n["distributor"]), ("From", n["from_name"]), ("Note number", n["id"]), ("State", "Sent " + _when(n["sent_at"]).strftime("%d %b %Y") if n["sent_at"] else "Draft, not sent"), ("Remarks", n["remarks"]), ("Amount", "Rate on your bill times quantity. Discount and GST are not worked out")]
    return f"return-note-{n['id']}", f"Return note {n['id']}", cols, rows, facts


def export(db, what, kind, **k):
    name, title, cols, rows, facts = table(db, what, **k); info = lists.current(db).info; now = datetime.datetime.now(IST); out = io.BytesIO()
    facts = [("File", title), ("Made on", now.strftime("%d %b %Y, %H:%M IST")), *facts, ("Failed list", f"{'Sample list' if info['sample'] else 'CDSCO list'}, {info['batches']} batches, up to {info['up_to']}"),
             ("Not on the list", "Means only that this batch number was not on that list. It does not say anything about quality"), *([("Practice data", "All bills and stock in this file are synthetic")] if _is_practice(db) else [])]
    if kind == "csv":
        def cell(v):
            if isinstance(v, datetime.datetime): return v.strftime("%Y-%m-%d %H:%M")
            if isinstance(v, datetime.date): return v.strftime("%m/%Y")
            return "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r") else v      # text from a bill must never run as a formula
        t = io.StringIO(newline=""); w = csv.writer(t); w.writerow(cols); w.writerows([cell(v) for v in r] for r in rows); out.write(t.getvalue().encode("utf-8-sig"))
    else:
        wb = Workbook(); ws = wb.active; ws.title = title[:31].replace("/", " ")
        for y, r in enumerate([cols, *rows], 1):
            for x, v in enumerate(r, 1):
                c = ws.cell(y, x)
                if isinstance(v, str): c.value = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", v); c.data_type = "s"; c.number_format = "@"      # stays text: 00123 keeps its zeros, =1+1 never runs
                else: c.value = v
                if isinstance(v, datetime.datetime): c.number_format = "dd mmm yyyy hh:mm"
                elif isinstance(v, datetime.date): c.number_format = "mmm yyyy"
                elif isinstance(v, Decimal): c.number_format = "#,##0.00"
                if y == 1: c.font = Font(bold=True)
                if y == 1 or len(str(v or "")) > 60: c.alignment = Alignment(wrap_text=True, vertical="top")
        for x, h in enumerate(cols, 1): ws.column_dimensions[get_column_letter(x)].width = min(60, max(11, len(h) + 2, *(len(str(r[x-1] if not isinstance(r[x-1], datetime.date) else "mmm yyyy") or "") + 2 for r in rows))) if rows else len(h) + 4
        ws.freeze_panes = "A2"; ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(rows) + 1}"; ab = wb.create_sheet("About this file")
        for y, (a, b) in enumerate(facts, 1): ab.cell(y, 1, a).font = Font(bold=True); c = ab.cell(y, 2); c.value = str(b); c.data_type = "s"; c.alignment = Alignment(wrap_text=True, vertical="top")
        ab.column_dimensions["A"].width, ab.column_dimensions["B"].width = 18, 80; wb.save(out)
    return f"dawa-rok-{name}-{now:%Y-%m-%d}.{kind}", out.getvalue()
