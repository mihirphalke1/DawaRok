"""Draw harder synthetic purchase bills with a known answer key. Every page is a different bill.
  python eval/make_pages.py practice     8 pages, layouts 0-1. Rules and prompts may be tuned on these.
  python eval/make_pages.py test         36 pages, layouts 2-7, other medicines. Made once, read once, never tuned on.
Needs the fonts that ship with macOS. The pages themselves are kept in the repo, so nobody has to redraw them."""
import io, json, pathlib, random, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from common import check_row, load_failed
FONTS = pathlib.Path("/System/Library/Fonts/Supplemental")
SETS = {"practice": {"seed": 4107, "layouts": [0, 1], "pages": 8}, "test": {"seed": 90210, "layouts": [2, 3, 4, 5, 6, 7], "pages": 36}}
LEVELS = ("fair", "poor", "bad")
MEDS = {"practice": """Cetirizine Tablets 10mg|Ibuprofen Tablets 400mg|Losartan Tablets 50mg|Metformin Tablets 500mg|Domperidone Tablets 10mg|Folic Acid Tablets 5mg|Doxycycline Capsules 100mg|Levothyroxine Tablets 50mcg|
Clopidogrel Tablets 75mg|Ondansetron Injection 2ml|Salbutamol Inhaler 100mcg|Nurokind-LC Tab|Calpol 650 Tab|Shelcal 500 Tab|Betadine Ointment 20g|Dettol Antiseptic 250ml""",
        "test": """Amlodipine Tablets 5mg|Omeprazole Capsules 20mg|Atorvastatin Tablets 10mg|Azithromycin Tablets 500mg|Pantoprazole Tablets 40mg|Telmisartan Tablets 40mg|Glimepiride Tablets 2mg|Montelukast Tablets 10mg|
Rabeprazole Tablets 20mg|Cefixime Tablets 200mg|Ciprofloxacin Tablets 500mg|Metronidazole Tablets 400mg|Diclofenac Injection 3ml|Ceftriaxone Injection 1g|Prednisolone Tablets 10mg|Furosemide Tablets 40mg|
Rosuvastatin Tablets 10mg|Hydroxyzine Tablets 25mg|Insulin Glargine 100IU|Enoxaparin Injection 40mg|Dolo 650 Tab|Augmentin 625 Duo|Becosules Capsules|Ecosprin 75 Tab|Glycomet GP 1 Tab|Liv 52 Tab|Combiflam Tab|Zincovit Tab|
Thyronorm 50mcg|Ascoril LS Syrup|Volini Gel 30g|Electral Powder 21.8g"""}
MEDS = {k: [m.strip() for m in v.split("|")] for k, v in MEDS.items()}
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
SWAP = {"0": "8", "8": "3", "1": "7", "5": "6", "6": "5", "3": "8", "2": "7", "4": "9", "7": "1", "9": "4"}
SELLERS = {"practice": ["SAMPLE MEDICOS", "TRIAL DRUG HOUSE"], "test": ["EXAMPLE PHARMA AGENCIES", "SPECIMEN MEDICAL STORES", "PLACEHOLDER DRUG LINES", "MOCK HEALTHCARE TRADERS", "DUMMY SURGICAL AND PHARMA", "FICTION MEDICARE DISTRIBUTORS"]}
# title font, body font, body size, row height, lines, page width, expiry style, extras; then columns: (field, header, x, right-aligned)
S = [("sr", "Sr", 30, 0)]
LAYOUTS = [
 dict(font="Tahoma", size=17, row=34, lines="grid", w=1240, exp=0, cols=S + [("product", "Description of Goods", 80, 0), ("hsn", "HSN", 440, 0), ("batch", "Batch", 540, 0), ("expiry", "Exp", 700, 0), ("mrp", "MRP", 860, 1), ("qty", "Qty", 935, 1), ("rate", "Rate", 1060, 1), ("amount", "Amount", 1205, 1)]),
 dict(font="Courier New", size=18, row=30, lines="none", w=1240, exp=1, disc=1, cols=[("sr", "SN", 30, 0), ("qty", "QTY", 140, 1), ("product", "PARTICULARS", 170, 0), ("batch", "BATCH NO.", 560, 0), ("expiry", "EXP.", 760, 0), ("rate", "RATE", 960, 1), ("disc", "DIS%", 1050, 1), ("amount", "AMOUNT", 1205, 1)]),
 dict(font="Arial Narrow", size=18, row=31, lines="grid", w=1240, exp=0, gst=1, cols=S + [("product", "Product Name", 75, 0), ("pack", "Pack", 395, 0), ("hsn", "HSN", 470, 0), ("batch", "Batch No", 560, 0), ("expiry", "Exp.", 700, 0), ("mrp", "MRP", 850, 1), ("rate", "Rate", 945, 1), ("qty", "Qty", 1010, 1), ("gst", "GST%", 1080, 1), ("amount", "Amount", 1205, 1)]),
 dict(font="Courier New", size=17, row=27, lines="none", w=1100, exp=2, free=1, cols=[("sr", "No", 25, 0), ("product", "ITEM", 70, 0), ("batch", "BATCH", 440, 0), ("expiry", "EXPIRY", 600, 0), ("qty", "QTY", 775, 1), ("rate", "RATE", 905, 1), ("amount", "VALUE", 1060, 1)]),
 dict(font="Times New Roman", size=20, row=38, lines="rows", w=1240, exp=1, cols=[("sr", "S.No.", 30, 0), ("product", "Name of Medicine", 95, 0), ("mfg", "Mfg", 470, 0), ("batch", "B. No.", 570, 0), ("expiry", "Exp. Date", 745, 0), ("qty", "Qty", 940, 1), ("rate", "Rate", 1060, 1), ("amount", "Amount", 1205, 1)]),
 dict(font="Verdana", size=14, row=26, lines="rows", w=1000, exp=0, gst=1, disc=1, cols=[("sr", "#", 22, 0), ("batch", "Batch", 60, 0), ("expiry", "Exp", 185, 0), ("product", "Item", 265, 0), ("qty", "Qty", 600, 1), ("mrp", "M.R.P.", 690, 1), ("rate", "Rate", 780, 1), ("disc", "Disc", 850, 1), ("amount", "Net Amt", 975, 1)]),
 dict(font="Georgia", size=17, row=33, lines="grid", w=1240, exp=2, free=1, cols=S + [("hsn", "HSN", 80, 0), ("product", "Particulars", 170, 0), ("expiry", "Expiry", 520, 0), ("batch", "Lot / Batch", 650, 0), ("rate", "Rate", 925, 1), ("qty", "Qty", 1020, 1), ("amount", "Amount", 1205, 1)]),
 dict(font="Andale Mono", size=16, row=29, lines="none", w=1240, exp=0, cols=[("sr", "Sl", 25, 0), ("product", "Description", 70, 0), ("batch", "Batch#", 480, 0), ("mrp", "MRP", 745, 1), ("expiry", "Exp", 775, 0), ("rate", "PTR", 960, 1), ("qty", "Qty", 1030, 1), ("amount", "Total", 1205, 1)]),
]


def font(name, size, bold=False):
    for n in ((f"{name} Bold.ttf",) if bold else ()) + (f"{name}.ttf",):
        try: return ImageFont.truetype(str(FONTS / n), size)
        except OSError: pass
    raise SystemExit(f"Font {name} is not on this computer")


def name_font(L, text):
    """A long name is printed smaller, as billing software does, but never below 80% of the size. None: it does not fit."""
    d = ImageDraw.Draw(Image.new("L", (1, 1))); i = [c[0] for c in L["cols"]].index("product"); nxt = L["cols"][i + 1]; room = nxt[2] - L["cols"][i][2] - (70 if nxt[3] else 12)
    return next((f for s in range(L["size"], round(L["size"] * .8) - 1, -1) if d.textlength(text, font=(f := font(L["font"], s))) <= room), None)


def batch(R):
    a = lambda k: "".join(R.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=k)); n = lambda k: "".join(R.choices("0123456789", k=k))
    return R.choice([lambda: a(1) + n(5), lambda: a(2) + n(4), lambda: a(3) + n(5), lambda: a(2) + "-" + n(5), lambda: n(6), lambda: a(1) + n(2) + a(1) + n(3), lambda: a(3) + n(2) + a(1) + n(2), lambda: n(4) + a(1)])()


def make_rows(R, which, L, failed):
    kinds = ["ok"] * R.randint(5, 9) + ["failed"] * R.choice([1, 1, 2]) + ["decoy"] * R.choice([0, 1]); R.shuffle(kinds); rows = []
    for i, k in enumerate(kinds, 1):
        p, b, e = R.choice(MEDS[which]), batch(R), (R.randint(2027, 2029), R.randint(1, 12))
        if k != "ok":
            f = R.choice(failed)
            while name_font(L, f["product"]) is None: f = R.choice(failed)
            p, b, e = f["product"], f["key"], f["exp"]
            if k == "decoy":                                            # a different, good batch that looks almost the same
                j = R.choice([j for j, c in enumerate(b) if c in SWAP]); b = b[:j] + SWAP[b[j]] + b[j + 1:]
        while k != "failed" and check_row({"product": p, "batch": b, "expiry": f"{e[1]:02d}/{e[0]}"}, failed)[0] == "STOP": b = batch(R)      # a good row must not be a failed batch by accident
        q, rate = R.choice([5, 10, 12, 20, 25, 30, 50, 100]), round(R.uniform(8, 390), 2); d = R.choice([0, 0, 5, 10]) if L.get("disc") else 0
        y, m = e; free = R.choice([0, 0, 0, 1, 2]) if L.get("free") else 0
        rows.append({"sr": i, "product": p, "batch": b, "expiry": [f"{m:02d}/{y % 100:02d}", f"{m:02d}/{y}", f"{MON[m - 1]}-{y % 100:02d}"][L["exp"]], "qty": f"{q}+{free}" if free else str(q), "rate": f"{rate:.2f}",
                     "amount": f"{round(q * rate * (100 - d) / 100 + 1e-9, 2):.2f}", "failed": k == "failed", "kind": k, "_": {"hsn": R.choice(["30049099", "30042019", "30045020"]), "mrp": f"{rate * R.uniform(1.2, 1.5):.2f}",
                     "pack": R.choice(["10S", "15S", "1X10", "60ML"]), "mfg": R.choice(["ABC", "XYZ", "SMP"]), "disc": f"{d}.0", "gst": R.choice(["5", "12"])}})
    return rows


def draw(R, which, n, L, rows):
    f, b = font(L["font"], L["size"]), font(L["font"], L["size"] + 1, True); W, step = L["w"], L["row"]; top = 175; H = top + step * (len(rows) + 1) + 210
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im); seller = R.choice(SELLERS[which]); no = f"{'P' if which == 'practice' else 'E'}{R.randint(100, 999)}/{n:03d}"; date = f"{R.randint(1, 26):02d}/{R.choice(['10', '11', '12'])}/2026"
    d.text((30, 22), seller, font=font(L["font"], L["size"] + 13, True), fill="black"); d.text((30, 68), "Synthetic test bill. Not a real transaction.", font=f, fill="#333")
    d.text((30, 104), f"Invoice No: {no}", font=f, fill="black"); d.text((W // 2, 104), f"Date: {date}", font=f, fill="black"); d.text((30, 134), "To: Sample Hospital Store", font=f, fill="black")
    def put(x, y, t, right, ft): d.text((x - d.textlength(t, font=ft) if right else x, y), t, font=ft, fill="black")
    y = top; pad = (step - L["size"]) // 2 - 1; end = top + step * (len(rows) + 1)
    if L["lines"] == "none": d.text((25, y - 14), "-" * int((W - 50) / d.textlength("-", font=f)), font=f, fill="black"); d.text((25, end - 6), "-" * int((W - 50) / d.textlength("-", font=f)), font=f, fill="black")
    else: d.rectangle((20, y, W - 20, y + step), outline="black", fill="#eee")
    for k, t, x, r in L["cols"]: put(x, y + pad, t, r, b)
    for row in rows:
        y += step
        if L["lines"] != "none": d.line((20, y + step, W - 20, y + step), fill="#777")
        for k, _, x, r in L["cols"]:
            t = str({**row["_"], **row}[k]); ft = f
            if k == "product": ft = name_font(L, t)
            put(x, y + pad, t, r, ft)
    if L["lines"] == "grid":
        for _, _, x, r in L["cols"][1:]:
            if not r: d.line((x - 7, top, x - 7, end), fill="#777")
        d.rectangle((20, top, W - 20, end), outline="black")
    amounts = sum(round(float(r["amount"]) * 100) for r in rows) / 100; y = end + 22; tax = round(amounts * 0.05 + 1e-9, 2) if L.get("gst") else 0
    if tax: put(W - 35, y, f"Sub Total: {amounts:.2f}", 1, f); put(W - 35, y + 30, f"GST: {tax:.2f}", 1, f); y += 62
    total = f"{amounts + tax:.2f}"; put(W - 35, y, f"{'Grand Total' if tax else 'Total'}: {total}", 1, b); d.text((30, H - 50), "E. & O. E.   Subject to local jurisdiction.", font=f, fill="#333")
    return im, {"distributor": seller, "bill_no": no, "bill_date": date, "total": total}


def warp(im, R, amount, turn):
    """Seen from an angle, on a table top."""
    w, h = im.size; m = int(0.07 * w); W, H = w + 2 * m, h + 2 * m; j = lambda: R.uniform(-amount, amount) * w
    want = [(m + j(), m + j()), (m + w + j(), m + j()), (m + w + j(), m + h + j()), (m + j(), m + h + j())]; have = [(0, 0), (w, 0), (w, h), (0, h)]
    A = []; B = []
    for (x, y), (u, v) in zip(want, have): A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]; B += [u, v]
    c = np.linalg.solve(np.array(A, float), np.array(B, float)); desk = R.choice(["#8a7a66", "#6d6f73", "#b9b2a5"])
    page = im.transform((W, H), Image.PERSPECTIVE, c, Image.BICUBIC); mask = Image.new("L", im.size, 255).transform((W, H), Image.PERSPECTIVE, c, Image.BICUBIC)
    return Image.composite(page, Image.new("RGB", (W, H), desk), mask).rotate(R.uniform(-turn, turn), resample=Image.BICUBIC, fillcolor=desk)


def shade(im, R, dark, folds):
    w, h = im.size; g = np.random.default_rng(R.randrange(1 << 30)); a = R.uniform(0, 6.28); yy, xx = np.mgrid[0:h, 0:w]; t = (np.cos(a) * xx / w + np.sin(a) * yy / h); t = (t - t.min()) / (t.max() - t.min())
    k = 1 - dark * t
    for _ in range(folds):                                              # soft creases across the paper
        c, s = R.uniform(0.15, 0.85), R.uniform(-0.12, 0.12); dist = (yy / h - c - s * (xx / w - 0.5)) if R.random() < 0.6 else (xx / w - c - s * (yy / h - 0.5)); k = k * (1 - 0.28 * np.exp(-(dist / 0.006) ** 2) - 0.10 * np.exp(-(dist / 0.05) ** 2) * (dist > 0))
    x = np.asarray(im, float) * k[..., None]; return Image.fromarray(np.clip(x, 0, 255).astype("uint8")), g


def pen(im, R, L, rows, marks):
    """Ticks, a rubber stamp and rings drawn by the person who checked the goods. They may touch the print, as on real bills."""
    d = ImageDraw.Draw(im, "RGBA"); ink = R.choice([(30, 50, 160, 150), (20, 20, 20, 140), (150, 30, 40, 140)])
    for _ in range(marks):
        x, y = R.randint(60, L["w"] - 80), 175 + L["row"] * R.uniform(1, len(rows) + 0.6); d.line([(x, y), (x + 9, y + 12), (x + 34, y - 22)], fill=ink, width=3)
    if marks > 3:
        ink = R.choice([(30, 50, 160), (90, 40, 140), (160, 30, 40)]); s = Image.new("RGBA", (300, 110)); e = ImageDraw.Draw(s); e.rounded_rectangle((4, 4, 295, 105), 12, outline=ink + (95,), width=4); e.text((26, 14), "RECEIVED", font=font("Arial Narrow", 46, True), fill=ink + (95,)); e.text((60, 66), "SAMPLE STORE", font=font("Arial Narrow", 26, True), fill=ink + (95,))
        s = s.rotate(R.uniform(-18, 18), expand=True); im.paste(s, (R.randint(150, L["w"] - 450), 175 + int(L["row"] * R.uniform(1, len(rows)))), s)
    return im


def damage(im, R, level, L, rows):
    i = LEVELS.index(level); im = pen(im, R, L, rows, [0, 3, 5][i])
    if i: ink = R.uniform(0.62, 0.8) if i == 1 else R.uniform(0.55, 0.7); im = Image.blend(Image.new("RGB", im.size, "#f4f1e8"), im, ink)      # a worn ribbon or a carbon copy
    im, _ = shade(im, R, 0, [0, 1, 2][i]); im = warp(im, R, [0.008, 0.02, 0.03][i], [1.5, 3, 4.5][i]); im, g = shade(im, R, [0.25, 0.4, 0.5][i], 0); w = [1240, 1080, 1000][i]; im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur([0.5, 0.7, 0.6][i]))
    if i == 2 and R.random() < 0.5:                                                          # the hand moved a little
        k = R.choice([[0, 0, 0, 1, 2, 1, 0, 0, 0], [0, 1, 0, 0, 2, 0, 0, 1, 0], [1, 0, 0, 0, 2, 0, 0, 0, 1]]); im = im.filter(ImageFilter.Kernel((3, 3), k, scale=4))
    x = np.asarray(im, float) + g.normal(0, [2, 4, 5][i], (im.height, im.width, 1)); im = Image.fromarray(np.clip(x, 0, 255).astype("uint8")); buf = io.BytesIO(); im.save(buf, "JPEG", quality=[70, 50, 40][i]); return Image.open(buf).convert("RGB")


def main(which):
    c = SETS[which]; out = ROOT / "bills" / f"eval_{which}"
    if which == "test" and (out / "answers.json").exists(): raise SystemExit("The test pages already exist. They are made once and not changed.")
    out.mkdir(parents=True, exist_ok=True); [p.unlink() for p in out.iterdir()]; key = {}
    failed = [r for r in load_failed(ROOT / "data/failed_batches.csv") if r["exp"] and r["exp"] >= (2027, 1) and 5 <= len(r["key"]) <= 12 and 8 < len(r["product"]) < 60 and sum(ch in SWAP for ch in r["key"]) > 1 and r["product"].isascii()]
    for n in range(c["pages"]):
        R = random.Random(f"{c['seed']}-{n}"); li = c["layouts"][n % len(c["layouts"])]; level = LEVELS[(n // len(c["layouts"])) % 3]; L = LAYOUTS[li]
        rows = make_rows(R, which, L, failed); im, head = draw(R, which, n + 1, L, rows); im = damage(im, R, level, L, rows); name = f"{which}_{n + 1:03d}.jpg"; im.save(out / name, quality=92)
        key[name] = {"layout": li, "level": level, **head, "rows": [{k: v for k, v in r.items() if k != "_"} for r in rows]}
    (out / "answers.json").write_text(json.dumps(key, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(key)} pages, {sum(len(p['rows']) for p in key.values())} rows, {sum(r['failed'] for p in key.values() for r in p['rows'])} failed batches, {len(failed)} usable list entries -> {out.relative_to(ROOT)}")


if __name__ == "__main__": main(sys.argv[1])
