"""Send each bill to Patram once and save the answer. Saved pages are never sent again.
  python 3_read_bills.py --set dev --limit 1     try one page first
  python 3_read_bills.py --folder my_photos      read your own photos
  python 3_read_bills.py --set dev --fake        no API: pretend reads with planted mistakes"""
import argparse, base64, hashlib, io, json, os, pathlib, random, re, time
from PIL import Image, ImageOps

PROMPT = """Read every medicine row in the item table of this bill, and the bill total.
Return only a JSON object with two keys:
"rows": an array with one object per row, top to bottom, with these keys:
"sr", "product", "batch", "expiry", "qty", "rate", "amount".
"total": the bill total printed below the table.
Copy the text exactly as printed. Do not correct, complete or calculate anything.
If a value is missing or you cannot read it clearly, use null. Do not guess."""


def load_env():
    p = pathlib.Path(".env")
    for line in p.read_text(encoding="utf-8").splitlines() if p.exists() else []:
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.strip().strip('"'))


def parse(text):
    """Pull rows and total out of the reply. Keep complete rows if the reply was cut off.
    Returns (rows, total, complete). A bare array of rows is accepted, with no total."""
    for pat in (r"\{.*\}", r"\[.*\]"):
        m = re.search(pat, text or "", re.S)
        try: v = json.loads(m[0]) if m else None
        except ValueError: continue
        if isinstance(v, dict) and isinstance(v.get("rows"), list): return [r for r in v["rows"] if isinstance(r, dict)], v.get("total"), True
        if isinstance(v, list): return [r for r in v if isinstance(r, dict)], None, '"rows"' not in text   # cut off before the total
    rows = []
    for o in re.findall(r"\{[^{}]*\}", text or ""):
        try: rows.append(json.loads(o))
        except ValueError: pass
    return rows, None, False


def ask(path, prompt=PROMPT):
    from openai import OpenAI
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB"); im.thumbnail((1800, 1800))
    buf = io.BytesIO(); im.save(buf, "PNG")
    url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    c = OpenAI(base_url=os.environ["PATRAM_API_URL"], api_key=os.environ.get("PATRAM_API_KEY") or "none", timeout=300, max_retries=1)
    t = time.time()
    r = c.chat.completions.create(model=os.environ.get("PATRAM_MODEL", "patram"), temperature=0, max_tokens=3000,
        messages=[{"role": "user", "content": [{"type": "image_url", "image_url": {"url": url}}, {"type": "text", "text": prompt}]}])
    return r.choices[0].message.content or "", time.time() - t


def fake(rows, rnd):
    total = f"{sum(float(r['amount']) for r in rows):.2f}"
    out, sw = [], {"0": "O", "8": "B", "1": "7", "5": "S", "3": "8", "6": "8"}
    for r in rows:
        r = {k: r[k] for k in ("sr", "product", "batch", "expiry", "qty", "rate", "amount")}
        x = rnd.random(); pos = [i for i, c in enumerate(r["batch"]) if c in sw]
        if x < .08 and pos: i = rnd.choice(pos); r["batch"] = r["batch"][:i] + sw[r["batch"][i]] + r["batch"][i+1:]
        elif x < .10: r["batch"] = None
        out.append(r)
    return "```json\n" + json.dumps({"rows": out, "total": total}) + "\n```", 0.0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="dev"); ap.add_argument("--folder")
    ap.add_argument("--limit", type=int); ap.add_argument("--fake", action="store_true"); a = ap.parse_args(); load_env()
    src = pathlib.Path(a.folder) if a.folder else pathlib.Path("bills") / a.set
    out = pathlib.Path("reads") / (src.name + ("_fake" if a.fake else "")); out.mkdir(parents=True, exist_ok=True)
    if not a.fake and not os.environ.get("PATRAM_API_URL"): raise SystemExit("Set PATRAM_API_URL in .env first (copy .env.example).")
    key = json.loads((src / "answers.json").read_text(encoding="utf-8")) if a.fake else {}
    pages = sorted(p for p in src.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg"))[:a.limit]
    sent = 0
    for p in pages:
        sig = hashlib.sha256(p.read_bytes() + PROMPT.encode()).hexdigest()[:16]; f = out / (p.stem + ".json")
        if f.exists() and json.loads(f.read_text(encoding="utf-8"))["sig"] == sig: continue
        try: text, sec = fake(key[p.name], random.Random(p.name)) if a.fake else ask(p)
        except Exception as e: raise SystemExit(f"Stopped at {p.name}: {type(e).__name__}: {e}\nPages already read are saved. Run again to continue.")
        rows, total, ok = parse(text); sent += 1
        f.write_text(json.dumps({"page": p.name, "sig": sig, "seconds": round(sec, 2), "complete": ok, "rows": rows, "total": total, "raw": text}, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{p.name}: {len(rows)} rows, {sec:.1f}s" + ("" if ok else "  WARNING: reply was not complete JSON"))
    print(f"{sent} pages sent, {len(pages)-sent} already saved")
