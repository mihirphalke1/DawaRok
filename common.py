"""Shared helpers: cleaning batch numbers and matching a bill row to the failed list."""
import csv, re
from rapidfuzz import fuzz
from rapidfuzz.distance import OSA

MONTHS = {m: i for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split(), 1)}
# Characters that look alike on a printed bill map to one shared symbol.
LOOKALIKE = str.maketrans({"O": "0", "Q": "0", "D": "0", "I": "1", "L": "1", "Z": "2", "S": "5", "B": "8", "G": "6"})
JUNK = {"", "NA", "NIL", "NONE", "NOTAPPLICABLE", "NOTMENTIONED", "NOTGIVEN"}


def clean_batch(s):
    return re.sub(r"[^A-Z0-9]", "", str(s or "").upper())


def split_batches(s):
    """One government row can hold several batches: 'MVRW25002, MVAR25002'."""
    s = re.sub(r"\([^)]{3,}\)", " ", str(s or ""))          # drop long notes in brackets
    s = re.sub(r"\([a-d]\)|B\.?\s*NO\.?\s*:?", ",", s, flags=re.I)
    if re.fullmatch(r"\s*\d(\.\d+)?E\+\d+\s*", s, flags=re.I):   # spreadsheet damage: 2.4E+29
        return []
    return [b for b in (clean_batch(p) for p in re.split(r"[,;&]|\band\b", s)) if b not in JUNK]


def month_year(s):
    """Return (year, month) from 'Jan-2028', '01/28', '01/2028', '2028-01' or None."""
    s = str(s or "").upper().strip()
    m = re.search(r"([A-Z]{3})[A-Z]*[\s\-/.']*(\d{4}|\d{2})\b", s)
    if m and m[1] in MONTHS:
        y, mo = int(m[2]), MONTHS[m[1]]
    elif m := re.fullmatch(r"(\d{4})[\-/.](\d{1,2})", s):
        y, mo = int(m[1]), int(m[2])
    elif m := re.search(r"(?:^|\D)(\d{1,2})[\-/.](\d{4}|\d{2})$", s):
        y, mo = int(m[2]), int(m[1])
    else:
        return None
    return (y + 2000 if y < 100 else y, mo) if 1 <= mo <= 12 else None


def load_failed(path):
    out = []
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            for b in split_batches(r["batch"]):
                out.append({**r, "key": b, "look": b.translate(LOOKALIKE), "exp": month_year(r["expiry"])})
    return out


STOP = r"\b(TABLETS?|TABS?|CAPSULES?|CAPS?|INJECTIONS?|INJ|SYRUP|SYP|IP|I\.P\.?|BP|USP|FOR|AND|THE|OF)\b"


def clean_name(s):
    s = re.sub(STOP, " ", str(s or "").upper())
    return " ".join(re.findall(r"[A-Z]+|\d+(?:\.\d+)?", s))


def name_score(a, r):
    a = clean_name(a)
    if not a:
        return 0
    names = [clean_name(r["product"]), clean_name(r["brand"])]
    return max((fuzz.token_set_ratio(a, n) for n in names if len(n) > 2), default=0)


NAME_OK = 70


def check_row(row, failed):
    """Decide one bill row. Returns (status, reason, matching list row or None).

    STOP      same batch, same medicine, expiry does not disagree
    CHECK     close enough that a person must look at the pack
    UNREAD    Patram could not read the batch number
    NOT_LISTED  no match. This never means "safe".
    """
    key = clean_batch(row.get("batch"))
    if key in JUNK:
        return "UNREAD", "Batch number could not be read", None
    look, exp = key.translate(LOOKALIKE), month_year(row.get("expiry"))
    best = None
    for r in failed:
        exact, alike = r["key"] == key, r["look"] == look
        near = not alike and min(len(key), len(r["key"])) >= 5 and OSA.distance(look, r["look"], score_cutoff=1) <= 1
        if not (exact or alike or near):
            continue
        ns = name_score(row.get("product"), r)
        same_exp = exp is not None and exp == r["exp"]
        clash = exp is not None and r["exp"] is not None and exp != r["exp"]
        if exact and ns >= NAME_OK and not clash:
            cand = (3, "STOP", "Batch and medicine match a failed batch")
        elif exact and (ns >= NAME_OK or same_exp):
            cand = (2, "CHECK", "Batch matches, but the " + ("expiry" if clash else "medicine name") + " differs")
        elif not exact and ns >= NAME_OK and not clash:
            cand = (2 if alike else 1, "CHECK", f"Batch is one character away from failed batch {r['key']}")
        else:
            continue
        if best is None or cand[0] > best[0][0]:
            best = (cand, r)
    if best:
        return best[0][1], best[0][2], best[1]
    return "NOT_LISTED", "Not on the failed list. This does not mean it is safe", None
