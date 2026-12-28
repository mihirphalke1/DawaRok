PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS distributors (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, name_key TEXT NOT NULL UNIQUE);

-- Every reply is kept, with where it came from.
CREATE TABLE IF NOT EXISTS page_reads (
  id INTEGER PRIMARY KEY, image_sha TEXT NOT NULL, image_file TEXT NOT NULL,
  source TEXT NOT NULL CHECK (source IN ('patram', 'pretend')), model TEXT, prompt_sig TEXT NOT NULL,
  raw TEXT NOT NULL, complete INTEGER NOT NULL, seconds REAL, outlines TEXT NOT NULL DEFAULT '{}',
  second TEXT NOT NULL DEFAULT '{}', second_state TEXT NOT NULL DEFAULT 'none' CHECK (second_state IN ('none', 'waiting', 'done', 'failed')),   -- the enlarged second look
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE IF NOT EXISTS bills (
  id INTEGER PRIMARY KEY, page_read_id INTEGER NOT NULL REFERENCES page_reads(id),
  distributor_id INTEGER REFERENCES distributors(id),
  doc_type TEXT, distributor TEXT, bill_no TEXT, bill_date TEXT, total TEXT,
  confirmed TEXT NOT NULL DEFAULT '{}', synthetic INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'saved')),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, saved_at TEXT);

-- as_read never changes. The plain columns hold what the person confirmed. as_read is NULL for a row they added.
CREATE TABLE IF NOT EXISTS bill_rows (
  id INTEGER PRIMARY KEY, bill_id INTEGER NOT NULL REFERENCES bills(id) ON DELETE CASCADE, pos REAL NOT NULL,
  sr TEXT, product TEXT, batch TEXT, expiry TEXT, qty TEXT, rate TEXT, amount TEXT,
  as_read TEXT, confirmed TEXT NOT NULL DEFAULT '{}');

-- One line per question put to a person, and how it ended. Used later for the evidence study.
CREATE TABLE IF NOT EXISTS doubts (
  id INTEGER PRIMARY KEY, bill_id INTEGER NOT NULL REFERENCES bills(id) ON DELETE CASCADE,
  row_id INTEGER, grp TEXT NOT NULL, sig TEXT NOT NULL, kinds TEXT NOT NULL, reasons TEXT NOT NULL, before TEXT, after TEXT,
  outcome TEXT NOT NULL DEFAULT 'open' CHECK (outcome IN ('open', 'kept', 'changed', 'cleared')), settled_at TEXT);

CREATE TABLE IF NOT EXISTS lots (
  id INTEGER PRIMARY KEY, product TEXT NOT NULL, batch TEXT NOT NULL, expiry TEXT NOT NULL,   -- expiry is YYYY-MM, or '' if not printed
  product_key TEXT NOT NULL, batch_key TEXT NOT NULL, UNIQUE (product_key, batch_key, expiry));

-- Wards and counters.
CREATE TABLE IF NOT EXISTS places (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, name_key TEXT NOT NULL UNIQUE);

-- A return note lists what goes back to one distributor. A draft can be edited. Once it is sent it never changes again.
CREATE TABLE IF NOT EXISTS return_notes (
  id INTEGER PRIMARY KEY AUTOINCREMENT, distributor_id INTEGER NOT NULL REFERENCES distributors(id),
  status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'sent')), from_name TEXT NOT NULL DEFAULT '', remarks TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, sent_at TEXT, CHECK ((status = 'sent') = (sent_at IS NOT NULL)));
CREATE UNIQUE INDEX IF NOT EXISTS one_draft_each ON return_notes (distributor_id) WHERE status = 'draft';
CREATE TABLE IF NOT EXISTS return_lines (
  id INTEGER PRIMARY KEY AUTOINCREMENT, note_id INTEGER NOT NULL REFERENCES return_notes(id) ON DELETE CASCADE, lot_id INTEGER NOT NULL REFERENCES lots(id),
  qty INTEGER NOT NULL CHECK (qty > 0), reason TEXT NOT NULL, UNIQUE (note_id, lot_id));

-- Stock is always the sum of movements. There is no stored total that could drift.
-- issue: store to a ward, qty below zero. return: back from that ward to the store, qty above zero.
-- sent: store to the distributor on a return note, qty below zero. refused: the distributor did not take that line, qty above zero.
CREATE TABLE IF NOT EXISTS movements (
  id INTEGER PRIMARY KEY, lot_id INTEGER NOT NULL REFERENCES lots(id),
  kind TEXT NOT NULL CHECK (kind IN ('receive', 'issue', 'return', 'sent', 'refused')), qty INTEGER NOT NULL,
  bill_row_id INTEGER UNIQUE REFERENCES bill_rows(id),   -- UNIQUE: a bill row can enter stock once
  place_id INTEGER REFERENCES places(id),
  return_line_id INTEGER REFERENCES return_lines(id),
  request_id TEXT UNIQUE,                                -- UNIQUE: a repeated tap or a retry counts once
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (return_line_id, kind),                         -- a line leaves the store once, and can come back once
  CHECK ((kind = 'receive' AND qty > 0 AND bill_row_id IS NOT NULL AND place_id IS NULL AND return_line_id IS NULL)
      OR (kind = 'issue' AND qty < 0 AND place_id IS NOT NULL AND bill_row_id IS NULL AND return_line_id IS NULL)
      OR (kind = 'return' AND qty > 0 AND place_id IS NOT NULL AND bill_row_id IS NULL AND return_line_id IS NULL)
      OR (kind = 'sent' AND qty < 0 AND return_line_id IS NOT NULL AND place_id IS NULL AND bill_row_id IS NULL)
      OR (kind = 'refused' AND qty > 0 AND return_line_id IS NOT NULL AND place_id IS NULL AND bill_row_id IS NULL)));
CREATE INDEX IF NOT EXISTS movements_by_lot ON movements (lot_id, place_id);

CREATE TRIGGER IF NOT EXISTS stock_never_below_zero BEFORE INSERT ON movements
WHEN NEW.qty < 0 AND (SELECT COALESCE(SUM(qty), 0) FROM movements WHERE lot_id = NEW.lot_id) + NEW.qty < 0
BEGIN SELECT RAISE(ABORT, 'stock cannot go below zero'); END;
CREATE TRIGGER IF NOT EXISTS ward_never_returns_extra BEFORE INSERT ON movements
WHEN NEW.kind = 'return' AND (SELECT COALESCE(SUM(qty), 0) FROM movements WHERE lot_id = NEW.lot_id AND place_id = NEW.place_id) + NEW.qty > 0
BEGIN SELECT RAISE(ABORT, 'a ward cannot return more than it holds'); END;
-- What each distributor supplied of each lot, less what has gone back to them.
CREATE VIEW IF NOT EXISTS supplied AS
  SELECT m.lot_id, b.distributor_id, m.qty FROM movements m JOIN bill_rows r ON r.id = m.bill_row_id JOIN bills b ON b.id = r.bill_id
  UNION ALL SELECT m.lot_id, n.distributor_id, m.qty FROM movements m JOIN return_lines x ON x.id = m.return_line_id JOIN return_notes n ON n.id = x.note_id;
CREATE TRIGGER IF NOT EXISTS distributor_never_gets_extra BEFORE INSERT ON movements
WHEN NEW.kind = 'sent' AND (SELECT COALESCE(SUM(s.qty), 0) FROM supplied s WHERE s.lot_id = NEW.lot_id AND s.distributor_id =
  (SELECT n.distributor_id FROM return_lines x JOIN return_notes n ON n.id = x.note_id WHERE x.id = NEW.return_line_id)) + NEW.qty < 0
BEGIN SELECT RAISE(ABORT, 'more than this distributor supplied'); END;
CREATE TRIGGER IF NOT EXISTS movement_matches_its_line BEFORE INSERT ON movements
WHEN NEW.return_line_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM return_lines x WHERE x.id = NEW.return_line_id AND x.lot_id = NEW.lot_id AND x.qty = ABS(NEW.qty)
  AND (NEW.kind = 'sent' OR EXISTS (SELECT 1 FROM movements m WHERE m.return_line_id = x.id AND m.kind = 'sent')))
BEGIN SELECT RAISE(ABORT, 'this does not match its return note'); END;
CREATE TRIGGER IF NOT EXISTS sent_note_not_edited BEFORE UPDATE ON return_notes WHEN OLD.status = 'sent' BEGIN SELECT RAISE(ABORT, 'a sent note never changes'); END;
CREATE TRIGGER IF NOT EXISTS sent_note_not_deleted BEFORE DELETE ON return_notes WHEN OLD.status = 'sent' BEGIN SELECT RAISE(ABORT, 'a sent note never changes'); END;
CREATE TRIGGER IF NOT EXISTS sent_line_not_added BEFORE INSERT ON return_lines WHEN (SELECT status FROM return_notes WHERE id = NEW.note_id) = 'sent' BEGIN SELECT RAISE(ABORT, 'a sent note never changes'); END;
CREATE TRIGGER IF NOT EXISTS sent_line_not_edited BEFORE UPDATE ON return_lines WHEN (SELECT status FROM return_notes WHERE id = OLD.note_id) = 'sent' BEGIN SELECT RAISE(ABORT, 'a sent note never changes'); END;
CREATE TRIGGER IF NOT EXISTS sent_line_not_deleted BEFORE DELETE ON return_lines WHEN (SELECT status FROM return_notes WHERE id = OLD.note_id) = 'sent' BEGIN SELECT RAISE(ABORT, 'a sent note never changes'); END;
CREATE TRIGGER IF NOT EXISTS movements_not_edited BEFORE UPDATE ON movements BEGIN SELECT RAISE(ABORT, 'movements are never edited'); END;
CREATE TRIGGER IF NOT EXISTS movements_not_deleted BEFORE DELETE ON movements BEGIN SELECT RAISE(ABORT, 'movements are never deleted'); END;

-- Failed lists add up: loading one month never forgets the earlier ones.
CREATE TABLE IF NOT EXISTS list_versions (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, source TEXT NOT NULL CHECK (source IN ('sample', 'file', 'cdsco')),
  added INTEGER NOT NULL, loaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS failed_rows (
  id INTEGER PRIMARY KEY, version_id INTEGER NOT NULL REFERENCES list_versions(id),
  product TEXT NOT NULL, brand TEXT NOT NULL, batch TEXT NOT NULL, expiry TEXT NOT NULL, maker TEXT NOT NULL, reason TEXT NOT NULL, month TEXT NOT NULL,
  UNIQUE (product, brand, batch, expiry, maker, reason, month));

-- One line per lot and failed batch it matched. decision 'hold' keeps the lot from being issued.
CREATE TABLE IF NOT EXISTS recall_matches (
  id INTEGER PRIMARY KEY, lot_id INTEGER NOT NULL REFERENCES lots(id), failed_batch TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('failed', 'close')), why TEXT NOT NULL,
  product TEXT NOT NULL, maker TEXT NOT NULL, month TEXT NOT NULL, reason TEXT NOT NULL,
  version_id INTEGER NOT NULL REFERENCES list_versions(id),   -- the newest list when it was found or decided
  decision TEXT NOT NULL CHECK (decision IN ('open', 'hold', 'not_same')), decided_by TEXT CHECK (decided_by IN ('app', 'person')), note TEXT,
  found_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, decided_at TEXT, UNIQUE (lot_id, failed_batch));
