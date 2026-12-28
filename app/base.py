"""The store file, one connection per request, and all-or-nothing changes."""
import contextvars, os, pathlib, sqlite3

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = pathlib.Path(os.environ.get("DAWAROK_DATA", ROOT / "storage"))
VERSION = 4
here = contextvars.ContextVar("store", default=None)               # set only in the public demo, where every visitor has a store of their own


def data(): return here.get() or DATA


class Problem(Exception):
    """Something the person can act on. code lets the screen offer the right next step."""
    def __init__(self, status, message, code="problem"): super().__init__(message); self.status, self.message, self.code = status, message, code


class tx:
    """One all-or-nothing change. IMMEDIATE means two people cannot both take the last strip."""
    def __init__(self, db): self.db = db
    def __enter__(self): self.db.execute("BEGIN IMMEDIATE")
    def __exit__(self, kind, *_): self.db.execute("ROLLBACK" if kind else "COMMIT")


def connect():
    data().mkdir(parents=True, exist_ok=True)
    # The web server may run the parts of one request on different threads, one after the other. No connection is shared between requests.
    db = sqlite3.connect(data() / "dawarok.db", timeout=15, isolation_level=None, check_same_thread=False); db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    if db.execute("PRAGMA user_version").fetchone()[0] < VERSION: _set_up(db)
    return db


def _set_up(db):
    from . import lists
    sql = (ROOT / "app/schema.sql").read_text(encoding="utf-8")
    db.execute("PRAGMA foreign_keys = OFF")                        # only while tables are rebuilt; checked again below
    db.execute("BEGIN IMMEDIATE")
    try:
        was = db.execute("PRAGMA user_version").fetchone()[0]
        if was < VERSION:
            there = db.execute("SELECT 1 FROM sqlite_master WHERE name = 'movements'").fetchone(); old = there and was < 3      # movements changed shape up to version 3
            if old:                                                # triggers and views name the old tables, so they go first and are made again from schema.sql
                for r in db.execute("SELECT type, name FROM sqlite_master WHERE sql IS NOT NULL AND (type IN ('trigger', 'view') OR name = 'movements_by_lot')").fetchall(): db.execute(f"DROP {r['type']} {r['name']}")
                db.execute("ALTER TABLE movements RENAME TO movements_old")
                if was < 2: db.execute("ALTER TABLE lots RENAME TO lots_old")
            if there and "second" not in {r["name"] for r in db.execute("PRAGMA table_info(page_reads)")}:
                db.execute("ALTER TABLE page_reads ADD COLUMN second TEXT NOT NULL DEFAULT '{}'"); db.execute("ALTER TABLE page_reads ADD COLUMN second_state TEXT NOT NULL DEFAULT 'none'")
            for part in _statements(sql): db.execute(part)
            if old:
                if was < 2: db.execute("INSERT INTO lots SELECT id, product, batch, expiry, product_key, batch_key FROM lots_old")
                cols = "id, lot_id, kind, qty, bill_row_id, created_at" + (", place_id, request_id" if was >= 2 else "")      # version 1 only had 'receive'
                db.execute(f"INSERT INTO movements ({cols}) SELECT {cols} FROM movements_old ORDER BY id"); db.execute("DROP TABLE movements_old")
                if was < 2: db.execute("DROP TABLE lots_old")
            if was < 2: lists.first_list(db)
            if db.execute("PRAGMA foreign_key_check").fetchone(): raise sqlite3.IntegrityError("upgrade left a broken link")
            db.execute(f"PRAGMA user_version = {VERSION}")
        db.execute("COMMIT")
    except BaseException: db.execute("ROLLBACK"); raise
    finally: db.execute("PRAGMA foreign_keys = ON")


def _statements(sql):
    part = ""
    for line in sql.splitlines(True):
        part += line
        if sqlite3.complete_statement(part):
            if not part.strip().upper().startswith("PRAGMA"): yield part
            part = ""
