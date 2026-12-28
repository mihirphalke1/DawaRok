"""Get one reply per page: a saved Patram reply, a live Patram reply, or a labelled pretend reply. Never a silent mix."""
import hashlib, importlib.util, json, os, pathlib, re, tempfile, threading
from PIL import Image, ImageOps
from . import base, closer, visitors
from .lines import strips

ROOT = pathlib.Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("read_bills", ROOT / "3_read_bills.py")
rb = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(rb)

PROMPT = """Read this page.
Return only a JSON object with these keys:
"doc_type": "purchase_bill" if this is a supplier's bill or invoice for medicines, otherwise "other".
"distributor": the name of the supplier printed at the top.
"bill_no": the bill or invoice number.
"bill_date": the bill date.
"rows": an array with one object per row of the item table, top to bottom, with these keys:
"sr", "product", "batch", "expiry", "qty", "rate", "amount".
"total": the final total of the bill printed below the table, after any tax.
Copy the text exactly as printed. Do not correct, complete or calculate anything.
If a value is missing or you cannot read it clearly, use null. Do not guess."""
PROMPT_SIG = hashlib.sha256(PROMPT.encode()).hexdigest()[:16]
REAL, PRETEND = ROOT / "reads" / "app", ROOT / "reads" / "pretend"      # REAL holds the replies that come with this project. New ones are kept with the store, which is never committed
FIELDS = ("sr", "product", "batch", "expiry", "qty", "rate", "amount")


class NotConnected(Exception): pass
class ReadFailed(Exception): pass


def live():
    rb.load_env(); return bool(os.environ.get("PATRAM_API_URL"))


def text(v):
    """Keep what was printed. Empty and null both mean: not read."""
    v = " ".join(str(v).split()) if isinstance(v, (str, int, float)) and not isinstance(v, bool) else ""
    return v or None


def parse_page(raw):
    rows, total, complete = rb.parse(raw)
    head = {}
    try: head = json.loads(re.search(r"\{.*\}", raw or "", re.S)[0])
    except (TypeError, ValueError): pass
    page = {k: text(head.get(k)) for k in ("doc_type", "distributor", "bill_no", "bill_date")}
    return {**page, "total": text(total), "rows": [{f: text(r.get(f)) for f in FIELDS} for r in rows], "complete": complete}


def _kept(sha, sig): return next((f for d in (base.data() / "reads", REAL) if (f := d / f"{sha[:16]}_{sig}.json").exists()), None)
def _keep(sha, sig, d): f = base.data() / "reads" / f"{sha[:16]}_{sig}.json"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
def saved(sha): return "patram" if _kept(sha, PROMPT_SIG) else "pretend" if (PRETEND / f"{sha[:16]}.json").exists() else None


def read_page(path, sha):
    """Returns {source, model, raw, seconds}. A page is sent to Patram at most once per prompt."""
    if f := _kept(sha, PROMPT_SIG): return json.loads(f.read_text(encoding="utf-8"))
    if live():
        if not visitors.may_read(): raise base.Problem(429, "The public demo has read all the new pages it can today. The sample bills still work.", "limit")
        try: raw, sec = rb.ask(path, PROMPT)
        except Exception as e: raise ReadFailed(type(e).__name__) from e
        d = {"source": "patram", "model": os.environ.get("PATRAM_MODEL", "patram"), "raw": raw, "seconds": round(sec, 2)}
        _keep(sha, PROMPT_SIG, d); return d
    p = PRETEND / f"{sha[:16]}.json"
    if p.exists(): return json.loads(p.read_text(encoding="utf-8"))
    raise NotConnected()


_busy = threading.Lock()                                                 # two open screens must not send the same rows twice


def saved_second(sha):
    """The enlarged second look at this page, if it was read before."""
    return closer.parse(p["raw"] for p in json.loads(f.read_text(encoding="utf-8"))["parts"]) if (f := _kept(sha, closer.SIG)) else None


def second_look(path, sha, outlines):
    """Send the enlarged rows to Patram, once per page, and save every reply. Returns {row number: values}."""
    with _busy:
        if (got := saved_second(sha)) is not None: return got
        if not live(): raise NotConnected()
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGB"); parts = []
        try:
            with tempfile.TemporaryDirectory() as d:
                for i, s in enumerate(strips(im, {int(k): v for k, v in outlines.items()})):
                    f = pathlib.Path(d) / f"{i}.png"; s.save(f); raw, sec = rb.ask(f, closer.PROMPT); parts.append({"raw": raw, "seconds": round(sec, 2)})
        except Exception as e: raise ReadFailed(type(e).__name__) from e
        _keep(sha, closer.SIG, {"source": "patram", "model": os.environ.get("PATRAM_MODEL", "patram"), "parts": parts})
        return closer.parse(p["raw"] for p in parts)
