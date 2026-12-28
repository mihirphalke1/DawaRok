"""Make fake medicine purchase bills with a known answer key.
  python 2_make_bills.py --set dev  --bills 5  --seed 1
  python 2_make_bills.py --set test --bills 20 --seed 99     (make once, do not tune on it)
Each bill is saved twice: clean, and dirty (tilted, blurred, shadowed)."""
import argparse, json, pathlib, random, io
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from common import load_failed

ap = argparse.ArgumentParser()
ap.add_argument("--set", default="dev"); ap.add_argument("--bills", type=int, default=5)
ap.add_argument("--seed", type=int, default=1); ap.add_argument("--list", default="data/failed_batches.csv")
a = ap.parse_args(); R = random.Random(a.seed)
path = a.list if pathlib.Path(a.list).exists() else "data/sample_failed_batches.csv"
failed = [r for r in load_failed(path) if r["exp"] and 4 <= len(r["key"]) <= 14 and 5 < len(r["product"]) < 45 and r["key"].isalnum()]
print(f"Using {path}: {len(failed)} usable failed batches")
OK_MEDS = ["Cetirizine Tablets 10mg", "Ibuprofen Tablets 400mg", "Amlodipine Tablets 5mg", "Losartan Tablets 50mg", "Omeprazole Capsules 20mg",
           "Paracetamol Syrup 60ml", "Metformin Tablets 500mg", "Atorvastatin Tablets 10mg", "Azithromycin Tablets 500mg", "Pantoprazole Tablets 40mg",
           "Domperidone Tablets 10mg", "Folic Acid Tablets 5mg", "Ranitidine Tablets 150mg", "Doxycycline Capsules 100mg", "ORS Powder 21g"]
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
SWAP = {"0": "8", "8": "3", "1": "7", "5": "6", "6": "5", "3": "8", "2": "7", "4": "9", "7": "1", "9": "4"}


def font(size, bold=False):
    for n in (["DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf"] if bold else ["DejaVuSans.ttf", "arial.ttf", "Arial.ttf"]):
        try: return ImageFont.truetype(n, size)
        except OSError: pass
    return ImageFont.load_default(size)


def exp_text(e, style): y, m = e; return [f"{m:02d}/{y%100:02d}", f"{m:02d}/{y}", f"{MON[m-1]}-{y%100:02d}"][style]


def fake_batch(): return "".join(R.choices("ABCDEFGHKLMNPRSTUVWX", k=R.randint(1, 3))) + "".join(R.choices("0123456789", k=R.randint(4, 6)))


def make(n):
    style, rows = R.randrange(3), []
    kinds = ["ok"] * R.randint(7, 11) + ["failed"] * R.choice([0, 1, 1, 2]) + ["decoy"] * R.choice([0, 1])
    R.shuffle(kinds)
    for i, k in enumerate(kinds, 1):
        if k == "ok":
            p, b, e = R.choice(OK_MEDS), fake_batch(), (R.randint(2027, 2029), R.randint(1, 12))
        else:
            r = R.choice(failed); p, b, e = r["product"], r["key"], r["exp"]
            if k == "decoy":                       # a different, good batch that looks almost the same
                pos = [j for j, c in enumerate(b) if c in SWAP]
                if not pos: k, p, b = "ok", R.choice(OK_MEDS), fake_batch()
                else: j = R.choice(pos); b = b[:j] + SWAP[b[j]] + b[j+1:]
        q, rate = R.choice([10, 20, 30, 50, 100]), round(R.uniform(8, 190), 2)
        rows.append({"sr": i, "product": p, "batch": b, "expiry": exp_text(e, style), "qty": q, "rate": f"{rate:.2f}", "amount": f"{q*rate:.2f}", "failed": k == "failed", "kind": k})
    return style, rows


def draw(n, style, rows):
    W, H = 1240, 360 + 46 * len(rows) + 190
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im); f, b = font(19), font(20, True)
    d.text((40, 30), ["SAMPLE PHARMA DISTRIBUTORS", "DEMO MEDICAL AGENCIES", "TEST SURGICALS AND DRUGS"][style], font=font(32, True), fill="black")
    d.text((40, 78), "Synthetic test bill. Not a real transaction.", font=f, fill="#444")
    d.text((40, 120), f"Bill No: T{a.seed}-{n:03d}     Date: {R.randint(1,28):02d}/11/2026     To: Sample Hospital Store", font=f, fill="black")
    cols = [[("sr", 40, "Sr"), ("product", 90, "Product"), ("batch", 560, "Batch No"), ("expiry", 760, "Expiry"), ("qty", 880, "Qty"), ("rate", 965, "Rate"), ("amount", 1085, "Amount")],
            [("sr", 40, "S.No"), ("qty", 110, "Qty"), ("product", 190, "Item Description"), ("batch", 670, "Batch"), ("expiry", 860, "Exp"), ("rate", 970, "Rate"), ("amount", 1085, "Amt")],
            [("sr", 40, "#"), ("batch", 90, "B.No"), ("product", 290, "Particulars"), ("expiry", 780, "Exp.Dt"), ("qty", 895, "Qty"), ("rate", 970, "PTR"), ("amount", 1085, "Value")]][style]
    y = 180; d.rectangle((30, y, W-30, y+44), fill="#e8e8e8", outline="black")
    for k, x, t in cols: d.text((x, y+10), t, font=b, fill="black")
    for r in rows:
        y += 46
        if style != 1: d.line((30, y+44, W-30, y+44), fill="#999")
        for k, x, _ in cols: d.text((x, y+10), str(r[k]), font=f, fill="black")
    if style == 0:
        for k, x, _ in cols[1:]: d.line((x-10, 180, x-10, y+44), fill="#999")
    d.text((880, y+70), f"Total: {sum(float(r['amount']) for r in rows):.2f}", font=b, fill="black")
    return im


def dirty(im):
    im = im.rotate(R.uniform(-2.2, 2.2), expand=True, fillcolor="#d8d4cc", resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(R.uniform(0.6, 1.3)))
    sh = Image.linear_gradient("L").rotate(R.choice([0, 90, 180])).resize(im.size).point(lambda v: 130 + v // 2)
    im = Image.composite(im, Image.new("RGB", im.size, "#555"), sh)
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=R.randint(35, 60)); return Image.open(buf).convert("RGB")


out = pathlib.Path("bills") / a.set; out.mkdir(parents=True, exist_ok=True)
for old in out.glob("*"): old.unlink()
key = {}
for n in range(1, a.bills + 1):
    style, rows = make(n); im = draw(n, style, rows)
    for tag, pic in (("clean", im), ("dirty", dirty(im))):
        name = f"bill{n:03d}_{tag}.png"; pic.save(out / name); key[name] = rows
(out / "answers.json").write_text(json.dumps(key, indent=1))
print(f"Made {len(key)} pages in {out}, with {sum(r['failed'] for v in key.values() for r in v)} failed-batch rows planted")
