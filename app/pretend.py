"""Make PRETEND replies for the synthetic dev bills, with planted mistakes, so the app can be tried before Patram is connected.
These are not Patram's reads. The app labels them on screen, and they must never be reported as results.
  python -m app.pretend"""
import hashlib, json
from .reader import PRETEND, ROOT

HEAD = {"bill001": ("SAMPLE PHARMA DISTRIBUTORS", "T1-001", "02/11/2026"), "bill002": ("TEST SURGICALS AND DRUGS", "T1-002", "03/11/2026"),
        "bill003": ("DEMO MEDICAL AGENCIES", "T1-003", "23/11/2026"), "bill004": ("TEST SURGICALS AND DRUGS", "T1-004", "23/11/2026"),
        "bill005": ("SAMPLE PHARMA DISTRIBUTORS", "T1-005", "21/11/2026"), "practice_bill001": ("DEMO MEDICAL AGENCIES", "T9-001", "18/11/2026")}
# (row, field, value). field None drops the row, as if Patram had skipped it.
MISTAKES = {"bill001_clean": [(3, "amount", "1284.20"), (8, "batch", None)], "bill001_dirty": [(3, "qty", "28"), (8, "batch", None), (11, "expiry", None)],
            "bill002_clean": [(7, None, None)], "bill002_dirty": [(7, None, None), (2, "rate", None)],
            "bill003_clean": [(4, "expiry", "13/2028")], "bill003_dirty": [(4, "expiry", "05/2023"), (0, "bill_no", None)],
            "bill004_clean": [(0, "total", None)], "bill004_dirty": [(13, None, None)],
            "bill005_clean": [], "bill005_dirty": [(6, "product", None)],
            "practice_bill001_clean": [(4, "qty", "26"), (5, "batch", "APD525002"), (9, None, None)], "practice_bill001_dirty": [(3, "expiry", "04/2021"), (5, "batch", "APD525002"), (8, "batch", None), (0, "total", None)]}


def main():
    PRETEND.mkdir(parents=True, exist_ok=True)
    key = [(f, name, truth) for f in ("dev", "practice") for name, truth in json.loads((ROOT / "bills" / f / "answers.json").read_text(encoding="utf-8")).items()]
    for folder, name, truth in key:
        stem = ("" if folder == "dev" else f"{folder}_") + name.removesuffix(".png"); d, n, date = HEAD[stem.rsplit("_", 1)[0]]
        rows = [{f: str(r[f]) for f in ("sr", "product", "batch", "expiry", "qty", "rate", "amount")} for r in truth]
        page = {"doc_type": "purchase_bill", "distributor": d, "bill_no": n, "bill_date": date, "rows": rows,
                "total": f"{sum(float(r['amount']) for r in truth):.2f}"}
        for sr, field, value in MISTAKES[stem]:
            if sr == 0: page[field] = value
            elif field is None: page["rows"] = [r for r in page["rows"] if r["sr"] != str(sr)]
            else: next(r for r in rows if r["sr"] == str(sr))[field] = value
        sha = hashlib.sha256((ROOT / "bills" / folder / name).read_bytes()).hexdigest()
        (PRETEND / f"{sha[:16]}.json").write_text(json.dumps({"source": "pretend", "note": "NOT a Patram read. Mistakes were planted.", "page": name,
            "model": None, "seconds": None, "raw": json.dumps(page, ensure_ascii=False)}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Made {len(key)} pretend replies in {PRETEND.relative_to(ROOT)}")


if __name__ == "__main__": main()
