"""Decide which cells a person must look at. Patram only reads. Every decision here is plain Python.

A doubt is one question about one group of cells. It always carries the evidence that raised it.
Nothing here rejects a bill: discounts, GST and free strips can break the sums, so a person may keep any value."""
import datetime, re
from decimal import Decimal, InvalidOperation
from common import clean_batch, month_year
from . import closer
from .names import near_known

ROW_GROUPS = {"product": ("product",), "batch": ("batch",), "expiry": ("expiry",), "qty": ("qty", "rate", "amount")}
HEADER = {"distributor": "Distributor", "bill_no": "Bill number", "bill_date": "Bill date"}
FAR_YEARS = 6
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def money(s):
    s = re.sub(r"(?i)rs\.?|inr|₹|,|\s", "", str(s or "")).rstrip("/-")
    try: v = Decimal(s) if s else None
    except InvalidOperation: return None
    return v if v is not None and v.is_finite() else None


def quantity(s):
    """'10' -> (10, 0). '10+1' -> (10, 1): ten billed, one free. Anything else -> None."""
    m = re.fullmatch(r"\s*(\d{1,6})(?:\.0+)?\s*(?:\+\s*(\d{1,6})(?:\.0+)?)?\s*", str(s if s is not None else ""))
    return (int(m[1]), int(m[2] or 0)) if m and int(m[1]) + int(m[2] or 0) > 0 else None


def bill_date(s):
    for f in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y", "%Y-%m-%d", "%d-%b-%Y", "%d-%b-%y", "%d %b %Y"):
        try: return datetime.datetime.strptime(str(s or "").strip(), f).date()
        except ValueError: pass
    return None


def show_month(ym): return f"{MON[ym[1]-1]} {ym[0]}"
def rupees(d): return f"{d:,.2f}"


def _d(row, grp, reasons, fields, sig):
    return {"row_id": row and row["id"], "sr": row and row["sr"], "grp": grp, "fields": list(fields), "reasons": [{"kind": k, "text": t} for k, t in reasons], "sig": sig}


def row_doubts(r, check, today, seen=frozenset(), second={}):
    """check(row) compares one row with the failed list, using the rules in common.py. `seen` is the words of names already in stock.
    second is the enlarged read of the rows, from closer.parse."""
    out = []
    def add(grp, *reasons):
        if reasons: out.append(_d(r, grp, reasons, ROW_GROUPS[grp], "|".join([str(r[f]) for f in ROW_GROUPS[grp]] + [t for _, t in reasons])))
    if not r["product"]: add("product", ("unread", "Medicine name could not be read"))
    else: add("product", *(("name", f"“{w.capitalize()}” is close to “{k.capitalize()}”, but not the same") for w, k in near_known(r["product"], seen)), *closer.reasons(r, "product", second))
    if r["batch"] != "":                                    # '' means a person said none is printed
        status, why, _ = check(r)
        if status == "UNREAD": add("batch", ("unread", "Batch number could not be read"))
        else: add("batch", *([("list", why)] if status == "CHECK" else []), *([("nodigit", f"“{r['batch']}” has no digit in it. Batch numbers nearly always do, so this may be the maker's code")] if not re.search(r"\d", clean_batch(r["batch"])) else []), *closer.reasons(r, "batch", second))
    if r["expiry"] != "":
        ym = month_year(r["expiry"])
        if r["expiry"] is None: add("expiry", ("unread", "Expiry could not be read"))
        else:
            odd = f"“{r['expiry']}” is not a month and year" if ym is None else f"This reads as already expired ({show_month(ym)})" if ym < (today.year, today.month) else f"{show_month(ym)} is unusually far away" if ym[0] > today.year + FAR_YEARS else None
            add("expiry", *([("expiry", odd)] if odd else []), *closer.reasons(r, "expiry", second))
    q, rate, amt = quantity(r["qty"]), money(r["rate"]), money(r["amount"])
    names = {"qty": "Quantity", "rate": "Rate", "amount": "Amount"}
    why = [("unread", f"{names[f]} could not be read") if r[f] in (None, "") else ("maths", f"{names[f]} “{r[f]}” is not a usable number")
           for f, v in (("qty", q), ("rate", rate), ("amount", amt)) if v is None]
    if not why and abs(q[0] * rate - amt) > max(Decimal("0.05"), q[0] * Decimal("0.005")):
        why = [("maths", f"{q[0]} × {rupees(rate)} = {rupees(q[0]*rate)}, but the amount reads {rupees(amt)}")]
    add("qty", *why)
    return out


def serials(rows): return [int(m[0]) for r in rows if (m := re.fullmatch(r"\d{1,3}", str(r["sr"] or "").strip(" .)")))]


def missing_serials(rows):
    s = serials(rows)
    if len(s) < 2: return []
    return [n for n in range(1 if min(s) <= 3 else min(s), max(s) + 1) if n not in s]


def bill_doubts(bill, rows, complete, today, second={}, unseen=False):
    """unseen: Patram read the page, but its rows could not be found and enlarged, so nothing stands behind the first read."""
    out = []
    def add(grp, kind, text, fields=(), sig=""): out.append(_d(None, grp, [(kind, text)], fields, f"{sig}|{text}"))
    if bill["doc_type"] not in (None, "", "purchase_bill"): add("doc_type", "type", "This page does not look like a purchase bill")
    for f, name in HEADER.items():
        if not bill[f]: add(f, "unread", f"{name} could not be read", (f,))
    if bill["bill_date"]:
        d = bill_date(bill["bill_date"])
        if d is None: add("bill_date", "expiry", f"“{bill['bill_date']}” is not a date", ("bill_date",))
        elif d > today: add("bill_date", "expiry", "The bill date is in the future", ("bill_date",))
    if not complete: add("incomplete", "unread", "The reply was cut off. Rows at the end may be missing")
    if unseen: add("unseen", "unseen", "The app could not find the rows to enlarge them, so there was no second look at this page. Compare every batch number with the paper")
    for n in missing_serials(rows): add(f"missing:{n}", "serial", f"Row {n} was not read. The numbering skips it")
    s = serials(rows)
    for n in sorted(n for n in second if s and n > max(s)): add(f"missing:{n}", "closer", f"Row {n} was not read at first. It shows in the enlarged rows")
    for n in sorted({n for n in s if s.count(n) > 1}): add(f"repeat:{n}", "serial", f"Two rows are numbered {n}")
    total, amounts = money(bill["total"]), [money(r["amount"]) for r in rows]
    if bill["total"] in (None, ""): add("total", "unread", "The bill total could not be read", ("total",))
    elif total is None: add("total", "maths", f"Total “{bill['total']}” is not a usable number", ("total",))
    elif None not in amounts and abs(sum(amounts) - total) > 1:      # many bills round to the rupee
        add("total", "maths", f"The rows add up to {rupees(sum(amounts))}, but the bill total reads {rupees(total)}", ("total",))
    return out


def find_doubts(bill, rows, complete, check, today=None, seen=frozenset(), second={}, unseen=False):
    """All doubts still open, rows first, then questions about the whole bill."""
    today = today or datetime.date.today(); out = []
    for r in rows: out += [d for d in row_doubts(r, check, today, seen, second) if r["confirmed"].get(d["grp"]) != d["sig"]]
    return out + [d for d in bill_doubts(bill, rows, complete, today, second, unseen) if bill["confirmed"].get(d["grp"]) != d["sig"]]
