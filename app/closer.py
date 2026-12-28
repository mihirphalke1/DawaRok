"""The second look. The table rows are cut out of the photo, straightened and enlarged, and Patram reads them once more.
It is never told what the first read said. If the two reads differ, a person is shown the paper. Neither read wins by itself."""
import hashlib, json, re
from common import clean_batch, month_year

PROMPT = """This is part of the item table of a medicine bill, enlarged. The column headings are at the top.
Return only a JSON array with one object for each complete row that you can see, top to bottom, with these keys:
"sr", "product", "batch", "expiry".
Copy the text exactly as printed. Do not correct or complete anything.
If a value is missing or you cannot read it clearly, use null. Do not guess."""
SIG = hashlib.sha256(PROMPT.encode()).hexdigest()[:16]
FIELDS = ("product", "batch", "expiry")


def number(sr): m = re.match(r"\d{1,3}", str(sr or "").strip()); return int(m[0]) if m else None
def _text(v): return " ".join(str(v).split()) or None if isinstance(v, (str, int, float)) and not isinstance(v, bool) else None


def parse(raws):
    """{row number: {product, batch, expiry}} from the replies, one per strip of rows. A number seen twice is dropped, as nobody can say which is which."""
    out, twice = {}, set()
    for raw in raws:
        try: got = json.loads(re.search(r"\[.*\]", raw or "", re.S)[0])
        except (TypeError, ValueError):
            got = []
            for m in re.findall(r"\{[^{}]*\}", raw or ""):
                try: got.append(json.loads(m))
                except ValueError: pass
        for r in got:
            n = number(r.get("sr")) if isinstance(r, dict) else None
            if n is None: continue
            if n in out: twice.add(n)
            out[n] = {f: _text(r.get(f)) for f in FIELDS}
    return {n: r for n, r in out.items() if n not in twice}


def same(f, a, b):
    if f == "batch": return clean_batch(a) == clean_batch(b)
    if f == "expiry" and (month_year(a) or month_year(b)): return month_year(a) == month_year(b)
    k = lambda s: re.sub(r"[^a-z0-9.+]", "", str(s).lower()); return k(a) == k(b)


def reasons(row, f, seen):
    """Why this value needs a look, if the enlarged read of the same row says something else. A blank second look proves nothing."""
    other = (seen.get(number(row["sr"])) or {}).get(f)
    return [("closer", f"Enlarged, it reads “{other}”")] if row[f] not in (None, "") and other and not same(f, row[f], other) else []
