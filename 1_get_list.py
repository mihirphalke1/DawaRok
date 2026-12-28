"""Download the government's failed-medicine list (CDSCO) into data/failed_batches.csv.
Run from a normal internet connection in India. Safe to re-run: saved months are kept.
  python 1_get_list.py            all years
  python 1_get_list.py 2025 2026  chosen years
The app uses the same download() when someone presses "Get the newest list"."""
import csv, json, sys, time, datetime, pathlib, requests

BASE = "https://cdscoonline.gov.in/CDSCO"
FIELDS = ("product", "brand", "batch", "expiry", "maker", "reason", "month")
S = requests.Session()
S.headers.update({"Accept": "application/json, text/plain, */*", "Referer": BASE + "/viewPublicNSQDrug",
                  "User-Agent": "Mozilla/5.0 (compatible; list-reader)"})


def get(path, tries=4, say=print):
    for i in range(tries):
        try:
            r = S.get(f"{BASE}/{path}", timeout=30); r.raise_for_status()
            try: text = r.content.decode("utf-8")
            except UnicodeDecodeError: text = r.content.decode("latin-1")
            time.sleep(1.5)                      # be gentle with a public server
            return json.loads(text)
        except (requests.RequestException, ValueError) as e:
            say(f"  try {i+1} failed: {type(e).__name__}"); time.sleep(3 * 2 ** i)
    return None


def pick(row, *words):
    """Find a value by part of its field name, so small renames do not break us."""
    for w in words:
        for k, v in row.items():
            if w in k.lower().replace("_", "").replace(" ", "") and v not in (None, ""):
                return " ".join(str(v).split())
    return ""


def download(raw, years=None, newest=0, say=print, step=lambda done, total: None):
    """Save each month's rows in the folder `raw`. Saved months are kept, except the `newest` ones, which are read again
    because labs add to them late. Returns the months that could not be read, or None if the site did not answer."""
    raw = pathlib.Path(raw); raw.mkdir(parents=True, exist_ok=True)
    years = years or [str(y) for y in get("reportingYears?tab=nsq", say=say) or []]
    if not years: return None
    months, missed = [], []
    for y in years:
        got = get(f"publicReportingMonths?year={y}&tab=nsq", say=say)
        if got is None: missed.append(str(y))
        months += [m if any(c.isdigit() for c in m) else f"{m[:3].title()}-{y}" for m in got or []]
    again = set(months[-newest:]) if newest else set()
    todo = [m for m in months if m in again or not (raw / f"{m.upper()}.json").exists()]
    for i, token in enumerate(todo):
        step(i, len(todo)); d = get(f"filteredNsqDrugTable?month={token}&source=All&tab=nsq", say=say)
        if d and d.get("aaData"):
            (raw / f"{token.upper()}.json").write_text(json.dumps(d["aaData"]), encoding="utf-8"); say(f"{token} {len(d['aaData'])}")
        elif not (raw / f"{token.upper()}.json").exists(): missed.append(token)
    step(len(todo), len(todo)); return missed


def rows_from(raw):
    rows = []
    for f in sorted(pathlib.Path(raw).glob("*.json")):
        for r in json.loads(f.read_text(encoding="utf-8")):
            if not isinstance(r, dict): raise ValueError(f"Unexpected row shape in {f}: {str(r)[:200]}")
            rows.append({"product": pick(r, "productname", "drugname", "product"), "brand": pick(r, "brand"),
                         "batch": pick(r, "batch"), "expiry": pick(r, "exp"),
                         "maker": pick(r, "manufacturedby", "manufacturer"),
                         "reason": pick(r, "nsqresult", "result", "reason"), "month": f.stem})
    return rows


if __name__ == "__main__":
    missed = download("data/raw", sys.argv[1:])
    if missed is None: sys.exit("The CDSCO site did not answer. Try your phone hotspot, or open it in a browser first.")
    rows = rows_from("data/raw")
    if not rows: sys.exit("Nothing downloaded.")
    blank = sum(not r["batch"] for r in rows)
    with open("data/failed_batches.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(rows)
    pathlib.Path("data/SOURCE.txt").write_text(f"CDSCO NSQ list, {BASE}/viewPublicNSQDrug, downloaded {datetime.date.today()}\n")
    print(f"Saved {len(rows)} rows. Rows with no batch: {blank}. Months missed: {missed or 'none'}")
    if blank > len(rows) / 10:
        print("WARNING: many blank batches. The site may have renamed its fields. Look at a file in data/raw.")
