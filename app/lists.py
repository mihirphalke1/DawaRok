"""The failed list in use, and which lots match it. The matching rules themselves are in common.py and are not repeated here."""
import csv
from common import LOOKALIKE, check_row, clean_batch, month_year, split_batches
from . import base, visitors
from .evidence import show_month

COLS = ("product", "brand", "batch", "expiry", "maker", "reason", "month")
FULL, SAMPLE = base.ROOT / "data/failed_batches.csv", base.ROOT / "data/sample_failed_batches.csv"
_cache = {}


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f: return list(csv.DictReader(f))


class FailedList:
    def __init__(self, rows, versions):
        # the same shape common.load_failed builds from a file
        self.rows = [{**r, "key": b, "look": b.translate(LOOKALIKE), "exp": month_year(r["expiry"])} for r in rows for b in split_batches(r["batch"])]
        months = sorted({m for r in rows if (m := month_year(r["month"]))}); self._near = {}
        have = set(months); gaps = []
        if months:
            y, m = months[0]
            while (y, m) < months[-1]:
                if (y, m) not in have: gaps.append(show_month((y, m)))
                y, m = (y, m + 1) if m < 12 else (y + 1, 1)
        self.info = {"sample": all(v["source"] == "sample" for v in versions), "batches": len(self.rows), "since": show_month(months[0]) if months else None,
                     "up_to": show_month(months[-1]) if months else None, "gaps": gaps, "loaded_at": versions[-1]["loaded_at"] if versions else None}

    def check(self, row):
        """common.check_row, skipping failed batches whose length alone rules them out. The answer is the same, only faster."""
        n = len(clean_batch(row.get("batch")))
        if n not in self._near: self._near[n] = [r for r in self.rows if abs(len(r["key"]) - n) <= 1]
        return check_row(row, self._near[n])

    def matches(self, row):
        """Every entry this row matches, grouped by failed batch. Each entry is judged on its own by common.check_row."""
        out = {}
        if self.check(row)[0] in ("STOP", "CHECK"):
            for r in self._near[len(clean_batch(row.get("batch")))]:
                hit = check_row(row, [r])
                if hit[0] in ("STOP", "CHECK"): out.setdefault(r["key"], []).append(hit)
        return out


def build(db): return visitors.shared(db, lambda: _build(db))
def _build(db):
    return FailedList([dict(r) for r in db.execute(f"SELECT {', '.join(COLS)}, version_id FROM failed_rows ORDER BY id")], [dict(r) for r in db.execute("SELECT * FROM list_versions ORDER BY id")])


def current(db):
    """The list in use. Code that is changing the list must call build() instead, because its change may still be undone."""
    v = db.execute("SELECT id, loaded_at FROM list_versions ORDER BY id DESC LIMIT 1").fetchone(); key = (str(base.data()), *(v or ()))
    f = _cache.get(key)
    if f is None:
        f = build(db)
        while len(_cache) >= (6 if visitors.ON else 1): _cache.pop(next(iter(_cache)), None)
        _cache[key] = f
    return f


def add_rows(db, name, source, rows):
    """Add a list. Returns how many entries are new. Earlier entries are never dropped."""
    vid = db.execute("INSERT INTO list_versions (name, source, added) VALUES (?,?,0)", (name, source)).lastrowid; n = db.total_changes
    db.executemany(f"INSERT OR IGNORE INTO failed_rows (version_id, {', '.join(COLS)}) VALUES (?{',?' * len(COLS)})", [(vid, *(str(r.get(c) or "").strip() for c in COLS)) for r in rows])
    added = db.total_changes - n
    if added: db.execute("UPDATE list_versions SET added = ? WHERE id = ?", (added, vid))
    else: db.execute("DELETE FROM list_versions WHERE id = ?", (vid,))
    return added


def first_list(db):
    full = FULL.exists(); add_rows(db, "CDSCO list" if full else "Sample list", "cdsco" if full else "sample", read_csv(FULL if full else SAMPLE))
    recheck(db, build(db))


def match_lot(db, lot_id, seen_on_bill=False, failed=None):
    """Compare one lot with every entry on the list and record each failed batch it matches, not only the best one, so
    clearing one match can never hide another. An exact match goes on hold at once. A close one waits for a person,
    unless they have just confirmed the number on the bill. Returns what is new: 'failed', 'close' or None."""
    lot = dict(db.execute("SELECT * FROM lots WHERE id = ?", (lot_id,)).fetchone()); failed = failed or current(db); new = set()
    if not lot["batch_key"]: return None
    shown = failed.check(lot)[2]                                                      # the one a person was shown on the bill
    for key, hits in failed.matches(lot).items():
        kind = "failed" if any(h[0] == "STOP" for h in hits) else "close"; hits = [h for h in hits if (h[0] == "STOP") == (kind == "failed")]
        _, why, m = max(hits, key=lambda h: h[2].get("version_id", 0)); exact = key == lot["batch_key"]
        old = db.execute("SELECT * FROM recall_matches WHERE lot_id = ? AND failed_batch = ?", (lot_id, key)).fetchone()
        again = old and old["decision"] == "not_same" and exact and any(h[2].get("version_id", 0) > old["version_id"] for h in hits)      # the same number was listed again later
        if old and not again and not (old["kind"] == "close" and kind == "failed"): continue                                               # known, and a person's decision stands
        if kind == "failed": decision, by, note = "hold", "app", None
        elif seen_on_bill and (not exact or key == shown["key"]): decision, by, note = "not_same", "person", "Batch number confirmed on the bill"
        else: decision, by, note = "open", None, None
        if again: note = f"Listed again after it was cleared{': ' + old['note'] if old['note'] else ''}"[:300]
        makers = list(dict.fromkeys(x for h in hits if (x := h[2]["maker"].split(",")[0].strip())))
        db.execute("""INSERT INTO recall_matches (lot_id, failed_batch, kind, why, product, maker, month, reason, version_id, decision, decided_by, note, decided_at)
                      VALUES (?,?,?,?,?,?,?,?,?,?,?,?, CASE WHEN ? THEN CURRENT_TIMESTAMP END)
                      ON CONFLICT (lot_id, failed_batch) DO UPDATE SET kind = excluded.kind, why = excluded.why, product = excluded.product, maker = excluded.maker, month = excluded.month, reason = excluded.reason,
                        version_id = excluded.version_id, decision = excluded.decision, decided_by = excluded.decided_by, note = excluded.note, decided_at = excluded.decided_at, found_at = CURRENT_TIMESTAMP""",
                   (lot_id, key, kind, why, m["product"], " or ".join(makers[:3]), m["month"], m["reason"], newest(db), decision, by, note, by is not None))
        new.add(kind)
    if "failed" in new: return "failed"
    return "close" if new and not db.execute("SELECT 1 FROM recall_matches WHERE lot_id = ? AND decision = 'hold'", (lot_id,)).fetchone() else None


def newest(db): return db.execute("SELECT MAX(id) FROM list_versions").fetchone()[0]


def recheck(db, failed):
    """Compare every lot ever received, including ones that have left the store."""
    ids = [r[0] for r in db.execute("SELECT id FROM lots ORDER BY id")]; found = [match_lot(db, i, failed=failed) for i in ids]
    return {"rechecked": len(ids), "failed": found.count("failed"), "close": found.count("close")}
