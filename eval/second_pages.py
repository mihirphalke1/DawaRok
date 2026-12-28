"""Draw the pages of the second test: 36 new bills in six new layouts, with other medicines, sellers and maker codes.
  python eval/second_pages.py
They exist because the first test showed a mistake that was then fixed, and a fix cannot be proved on pages that have been seen.
Three of the six layouts have a maker column, against one of six in the first test. That is on purpose: it is where the first test failed.
Two of the ten maker codes contain a digit, which the new check cannot notice."""
import make_pages as m

WHICH = "test2"; CODES = ["ARVO", "BLX", "CEDR", "DNPL", "EVRM", "FYNO", "GRCX", "KYRA", "N2L", "H7"]
m.SETS[WHICH] = {"seed": 55173, "layouts": [8, 9, 10, 11, 12, 13], "pages": 36}
m.SELLERS[WHICH] = ["TEMPLATE DRUG AGENCY", "SKETCH PHARMA TRADERS", "DRAFT MEDICAL HALL", "PROTOTYPE MEDICOS", "BLANK SURGICAL STORES", "OUTLINE HEALTH SUPPLIES"]
m.MEDS[WHICH] = [x.strip() for x in """Paracetamol Tablets 650mg|Amoxicillin Capsules 500mg|Ramipril Tablets 5mg|Bisoprolol Tablets 5mg|Carvedilol Tablets 6.25mg|Gabapentin Capsules 300mg|Pregabalin Capsules 75mg|Sitagliptin Tablets 100mg|
Vildagliptin Tablets 50mg|Levocetirizine Tablets 5mg|Fexofenadine Tablets 120mg|Tramadol Injection 2ml|Meropenem Injection 1g|Vancomycin Injection 500mg|Heparin Injection 5ml|Dexamethasone Injection 2ml|Tranexamic Acid Tablets 500mg|
Spironolactone Tablets 25mg|Torsemide Tablets 10mg|Warfarin Tablets 5mg|Fluconazole Tablets 150mg|Aciclovir Tablets 400mg|Albendazole Tablets 400mg|Budesonide Inhaler 200mcg|Lactulose Syrup 100ml|Sucralfate Suspension 200ml|Mupirocin Ointment 5g|Povidone Iodine Solution 100ml""".split("|")]
S = m.S
if len(m.LAYOUTS) == 8: m.LAYOUTS += [
 dict(font="Arial", size=17, row=33, lines="grid", w=1240, exp=0, gst=1, cols=S + [("mfg", "Mfr", 75, 0), ("product", "Item Description", 150, 0), ("pack", "Pack", 500, 0), ("batch", "Batch", 575, 0), ("expiry", "Exp", 720, 0), ("mrp", "MRP", 870, 1), ("rate", "Rate", 965, 1), ("qty", "Qty", 1040, 1), ("amount", "Amount", 1205, 1)]),
 dict(font="Trebuchet MS", size=18, row=36, lines="rows", w=1240, exp=1, cols=[("sr", "S.No", 28, 0), ("product", "Product", 90, 0), ("batch", "Batch No.", 490, 0), ("mfg", "Mfg.", 655, 0), ("expiry", "Expiry", 745, 0), ("qty", "Qty", 935, 1), ("rate", "Rate", 1055, 1), ("amount", "Amount", 1205, 1)]),
 dict(font="Courier New", size=16, row=28, lines="none", w=1160, exp=0, free=1, cols=[("sr", "SR", 25, 0), ("qty", "QTY", 120, 1), ("pack", "PACK", 135, 0), ("product", "DESCRIPTION", 195, 0), ("batch", "BATCH NO", 560, 0), ("expiry", "EXP DT", 725, 0), ("hsn", "HSN", 810, 0), ("rate", "RATE", 1000, 1), ("amount", "AMOUNT", 1125, 1)]),
 dict(font="Microsoft Sans Serif", size=17, row=31, lines="grid", w=1300, exp=2, disc=1, cols=S + [("hsn", "HSN Code", 75, 0), ("product", "Name of Product", 175, 0), ("mfg", "Mfr.", 510, 0), ("batch", "Batch", 585, 0), ("expiry", "Exp.", 735, 0), ("mrp", "MRP", 890, 1), ("qty", "Qty", 960, 1), ("rate", "Rate", 1060, 1), ("disc", "Disc%", 1130, 1), ("amount", "Amount", 1265, 1)]),
 dict(font="Georgia", size=17, row=34, lines="rows", w=1240, exp=1, gst=1, cols=[("sr", "Sl.", 28, 0), ("product", "Particulars", 80, 0), ("expiry", "Exp. Dt.", 480, 0), ("batch", "Batch No.", 600, 0), ("qty", "Quantity", 860, 1), ("rate", "P.T.R.", 965, 1), ("gst", "GST", 1040, 1), ("amount", "Value", 1205, 1)]),
 dict(font="Times New Roman", size=19, row=32, lines="none", w=1200, exp=2, free=1, cols=[("sr", "No.", 25, 0), ("batch", "Batch", 75, 0), ("product", "Medicine", 240, 0), ("expiry", "Expiry", 640, 0), ("mrp", "MRP", 830, 1), ("rate", "Rate", 930, 1), ("qty", "Qty", 1015, 1), ("amount", "Total", 1165, 1)]),
]
_rows = m.make_rows


def make_rows(R, which, L, failed):
    rows = _rows(R, which, L, failed)
    if which == WHICH:
        for r in rows: r["_"]["mfg"] = R.choice(CODES)
    return rows


m.make_rows = make_rows
if __name__ == "__main__":
    if (m.ROOT / f"bills/eval_{WHICH}").exists(): raise SystemExit("These pages already exist. They are made once and not changed.")
    m.main(WHICH)
