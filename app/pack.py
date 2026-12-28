"""What the code printed on a medicine pack says, and what the register and the failed list say about that batch.

The rule (G.S.R. 823(E), 2022) says which facts a pack code must hold. It sets no layout, and each maker chooses its own product code.
So this reads GS1 codes, GS1 web links and labelled text. It never guesses: if the batch number is not marked as one, it says so.
It never opens a web link."""
import re
from urllib.parse import parse_qsl, unquote, urlsplit
from common import JUNK, LOOKALIKE, clean_batch, month_year
from rapidfuzz.distance import OSA
from . import lists, stock

FIXED = {"00": 18, "01": 14, "02": 14, "11": 6, "12": 6, "13": 6, "15": 6, "16": 6, "17": 6, "20": 2, "410": 13, "414": 13, "422": 3, "7003": 10}
FREE = {"10", "21", "22", "30", "37", "90", "91", "92", "93", "94", "95", "96", "97", "98", "99", "235", "240", "241", "250", "251", "400", "710", "711", "712", "713", "714", "715", "716", "8200"}
FIELD = {"01": "code", "02": "code", "10": "batch", "11": "made", "17": "expiry", "21": "serial"}
READ_PACK = "Read the batch number printed on the pack."
RUN_ON = f"The parts of this code run together, so the app cannot tell where the batch number ends. {READ_PACK}"

SURE = r"\"?\s*(?:[:=#]|\.\s|-\s|\s)\s*"; COLON = r"\s*\"?\s*[:=]\s*"      # a plain word like "brand" only counts as a label when a colon follows it
LABELS = [
    ("licence", r"(?:(?:mfg|manufacturing|drug)\.?\s*)?lic(?:en[cs]e)?\.?\s*(?:no|number)\.?" + SURE + r"|m\.?\s?l\.?\s*no\.?" + SURE),
    ("maker", r"(?:name\s*(?:and|&)\s*address\s*of\s*(?:the\s*)?manufacturer|manufacturer(?:'?s)?(?:\s*(?:name|details|address))*|manufactured\s*by|mfd\.?\s*by|mfg\.?\s*by|marketed\s*by|mktd\.?\s*by)" + SURE),
    ("made", r"(?:date\s*of\s*manufactur(?:e|ing)|(?:manufacturing|manufactured|mfg|mfd)\.?\s*(?:date|dt|on)?\.?)" + SURE),
    ("expiry", r"(?:date\s*of\s*expiry|(?:expiry|expiration|expires|exp)\.?\s*_?(?:date|dt|on)?\.?|use\s*before)" + r"(?:" + COLON + r"|\s+|(?=\d))"),
    ("batch", r"(?:(?:batch|lot)\s*_?(?:no|number|num|code)\.?|b\.?\s?no\.?)" + SURE + r"|(?:batch|lot)" + COLON + r"|(?:^|(?<=[\n,|;]))(?:batch|lot)\s+(?=\S*\d)"),
    ("code", r"(?:unique\s*product\s*(?:identification\s*)?code|upic|gtin|product\s*code|serial(?:\s*(?:no|number))?\.?|s\.?\s?no\.?)" + COLON),
    ("product", r"(?:brand\s*name|product\s*name|drug\s*name|medicine\s*name|name\s*of\s*(?:the\s*)?(?:drug|product|medicine)|brand|product|medicine|drug)" + COLON),
    ("generic", r"(?:proper\s*(?:and|&)\s*generic\s*name(?:\s*of\s*(?:the\s*)?drug)?|generic\s*name|generic|composition)" + COLON)]
LABEL = re.compile("|".join(f"(?P<{n}>(?<![a-z0-9])\"?(?:{p}))" for n, p in LABELS), re.I)


def _digit_ok(code):
    """The last digit of a GS1 number checks the others, so a random run of digits is not taken for one."""
    d = [int(c) for c in code]; return d[-1] == -sum(n * (3 if i % 2 == 0 else 1) for i, n in enumerate(reversed(d[:-1]))) % 10


def _yymm(v): return f"20{v[:2]}-{v[2:4]}" if re.fullmatch(r"\d{6}", v or "") and 1 <= int(v[2:4]) <= 12 else None


def _from_ais(pairs):
    out = {}
    for ai, v in pairs:
        f = FIELD.get(ai)
        if f in ("made", "expiry"): v = _yymm(v)
        if f and v: out.setdefault(f, v.strip())
    return out


def _gs1(text):
    """'(01)0890...(17)270200(10)NON09', or the same with no brackets, as some makers print it. Returns (fields, problem) or None."""
    text = re.sub(r"^\](?:d2|Q3|C1|e0|J1)", "", text)
    pairs = re.findall(r"\((\d{2,4})\)(.*?)(?=\(\d{2,4}\)|$)", text.replace("\x1d", ""), re.S)
    if pairs and text.lstrip().startswith("("):
        return (_from_ais(pairs), None) if all(a in FIXED or a in FREE or len(a) > 2 for a, _ in pairs) else None
    m = re.match(r"\x1d?01(\d{14})", text)
    if not m or not _digit_ok(m[1]): return None
    i, pairs, marked = (1 if text[0] == "\x1d" else 0), [], "\x1d" in text[1:]
    while i < len(text):
        if text[i] == "\x1d": i += 1; continue
        ai = next((text[i:i+n] for n in (2, 3, 4) if text[i:i+n] in FIXED or text[i:i+n] in FREE), None)
        if not ai: return _from_ais(pairs), RUN_ON
        i += len(ai)
        if ai in FIXED: pairs.append((ai, text[i:i+FIXED[ai]])); i += FIXED[ai]
        else:
            end = text.find("\x1d", i); end = len(text) if end < 0 else end; v = text[i:end]; i = end
            if ai == "10" and not marked and re.search(r".(?:(?:11|17)\d{6}|21.)", v): return _from_ais(pairs), RUN_ON      # another field may be hiding inside
            pairs.append((ai, v))
    return _from_ais(pairs), None


def _link(text):
    """A web address can carry the batch itself, as GS1 links do. Returns its fields, or {} when it holds only an address."""
    try: u = urlsplit(text)
    except ValueError: return {}                           # a damaged address holds nothing we can use
    parts = [unquote(p) for p in u.path.split("/")]; q = {k.lower(): v for k, v in parse_qsl(u.query)}
    if "01" in parts and re.fullmatch(r"\d{8}|\d{12,14}", parts[parts.index("01") + 1] if parts.index("01") + 1 < len(parts) else "") :
        i = parts.index("01"); return _from_ais([*zip(parts[i::2], parts[i+1::2]), *q.items()])
    named = {re.sub(r"[^a-z]", "", k): v for k, v in q.items()}; first = lambda *ks: next((named[k] for k in ks if named.get(k)), None)
    b = first("batch", "batchno", "batchnumber", "bno", "lot", "lotno", "lotnumber")
    return {"batch": b, **{k: v for k, v in (("expiry", first("exp", "expiry", "expirydate", "expdate")), ("product", first("product", "brand", "name", "productname", "brandname"))) if v}} if b else {}


def _labelled(text):
    """'Brand Name: X, Batch No. Y, Exp Date 02/2027'. A value runs from its label to the next label or line."""
    marks = [(m.lastgroup, m.start(), m.end()) for m in LABEL.finditer(text)]; got, trouble = {}, None
    for i, (f, _, end) in enumerate(marks):
        v = text[end:marks[i+1][1] if i + 1 < len(marks) else len(text)]; v = re.split(r"[\n\r|;]", v.lstrip(" \"'"), maxsplit=1)[0]
        if f == "batch":
            v = re.split(r"[,\"'}]", v)[0].strip(" .,-")
            if not v: continue
            if len(v.split()) > 1 or len(clean_batch(v)) > 20 or ("batch" in got and clean_batch(got["batch"]) != clean_batch(v)): trouble = f"The app cannot tell which part of this code is the batch number. {READ_PACK}"; continue
        got.setdefault(f, v.strip(" \"',.{}-"))
    if trouble: got.pop("batch", None)
    return {k: v for k, v in got.items() if v}, trouble


def read(text):
    """What the code itself says. kind: label (one of ours), gs1, text, link, product_code, unknown."""
    t = text.strip(" \t\r\n"); blank = dict.fromkeys(("product", "batch", "expiry", "made", "maker", "code", "serial")); say = lambda kind, got=None, problem=None, **k: {"kind": kind, **blank, **(got or {}), "problem": problem, **k}
    if m := re.search(r"^https?://\S*#/lot/(\d{1,9})(?:/([A-Za-z0-9]*))?$", t): return say("label", {"batch": m[2] or None}, lot_id=int(m[1]))
    if re.fullmatch(r"\d{8}|\d{12,14}", t) and _digit_ok(t): return say("product_code", {"code": t}, f"This barcode names the product only. It holds no batch number. {READ_PACK}")
    if g := _gs1(t): kind, (got, problem) = "gs1", g
    elif re.fullmatch(r"(?:https?://|www\.)\S+", t, re.I): kind, got, problem = "link", _link(t if "://" in t else "https://" + t), None
    else: kind, (got, problem) = "text", _labelled(t)
    got["product"] = got.get("product") or got.get("generic"); got.pop("generic", None); got.pop("licence", None)
    for f in ("expiry", "made"):
        ym = month_year(got.get(f)) or month_year(re.sub(r"^\d{1,2}[\-/.](?=\d{1,2}[\-/.]\d{2,4}$)", "", got.get(f) or "")); got[f] = f"{ym[0]}-{ym[1]:02d}" if ym else None      # 31/01/2028 is read as Jan 2028
    if got.get("batch") and clean_batch(got["batch"]) in JUNK: got["batch"] = None
    if not got.get("batch") and not problem:
        if kind == "link": problem = f"This code only holds a web link, so it cannot help here. {READ_PACK}"
        elif kind == "gs1": problem = f"This code holds no batch number. {READ_PACK}"
        else: kind, problem = ("text" if any(got.values()) else "unknown"), f"The app cannot tell which part of this code is the batch number. {READ_PACK}"
    return say(kind, got, problem)


def look(db, text):
    """Read a scanned code, then compare its batch with the register and the failed list. Same matching rules as everywhere else."""
    p = read(text); failed = lists.current(db); key = clean_batch(p["batch"]); out = {**p, "key": key, "text": text.strip()[:300], "lot_id": None, "lots": [], "near": [], "status": None, "reason": None, "listed": [], "expired": stock.expired(p["expiry"]), "list": failed.info}
    every = stock.lots(db)
    if p["kind"] == "label":
        l = next((l for l in every if l["id"] == p["lot_id"]), None)
        if l and (not p["batch"] or l["batch_key"] == key): return {**out, "lot_id": l["id"], "lots": [l]}
        out["problem"] = "This label was printed for another register, so it does not open a batch here."      # never open a different batch because it has the same number
    if not key: return out
    out["lots"] = [{**l, "clash": bool(p["expiry"] and l["expiry"] and p["expiry"] != l["expiry"])} for l in every if l["batch_key"] == key]
    if not out["lots"]: out["near"] = [l for l in every if l["batch_key"] and min(len(key), len(l["batch_key"])) >= 4 and OSA.distance(key.translate(LOOKALIKE), l["batch_key"].translate(LOOKALIKE), score_cutoff=1) <= 1 and not (p["expiry"] and l["expiry"] and p["expiry"] != l["expiry"])][:5]
    same = {(r["key"], r["product"]): r for r in failed.rows if r["key"] == key}; row = lambda r: {"batch": r["key"], "product": r["product"], "maker": r["maker"].split(",")[0].strip(), "month": r["month"], "reason": r["reason"]}
    if p["product"]:
        status, why, m = failed.check({"product": p["product"], "batch": key, "expiry": p["expiry"]}); out.update(status=status, reason=None if status == "NOT_LISTED" else why, listed=[row(m)] if m else [])
    elif same: out.update(status="CHECK", reason="This batch number is on the failed list. Compare the medicine name and the maker with the pack", listed=[row(r) for r in same.values()][:5])
    else: out["status"] = "NOT_LISTED"
    return out
