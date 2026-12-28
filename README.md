# Dawa Rok starter kit

Reads medicine purchase bills with Patram 1.5 and flags batches on the government's failed list.
Patram reads the page. Plain Python makes the decision.

## 1. Try it with no key (5 minutes)
    pip install -r requirements.txt
    python 2_make_bills.py --set dev --bills 5 --seed 1 --list data/sample_failed_batches.csv
    python 3_read_bills.py --set dev --fake
    python 4_check.py --reads dev_fake --list data/sample_failed_batches.csv
    python 5_score.py --set dev --reads dev_fake --list data/sample_failed_batches.csv
`--fake` pretends to be Patram and plants single-character mistakes. It proves the code runs.
Never report its scores as results.
The dev bills were made from the sample list, so name it with `--list`. With the full list the same seed makes different bills.

## 2. Get the real list
    python 1_get_list.py
This saves `data/failed_batches.csv`. Until then the scripts use a 60-row sample of public CDSCO
records, taken from the StripSafe project's saved copy, for trying things out only.
`data/SOURCE.txt` says where the list came from and when. The app can also fetch it itself, in Recall.

## 3. Read with real Patram
Copy `.env.example` to `.env` and fill it in. Then:
    python 3_read_bills.py --set dev --limit 1
    python 3_read_bills.py --set dev
    python 5_score.py --set dev --list data/sample_failed_batches.csv
One page is one request. Saved pages are not sent again unless the page or the prompt changes,
so changing PROMPT resends everything.

## 4. Run the app
    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    (cd web && npm install && npm run build)
    .venv/bin/python -m app.pretend
    .venv/bin/python -m uvicorn app.main:app --port 8000
Open http://localhost:8000. Without `PATRAM_API_URL`, only the synthetic sample bills open. They use **pretend reads**
with planted mistakes, labelled on screen. They are not Patram's reads and must never be reported as results.
With `PATRAM_API_URL` set, new photos go to Patram, every reply is saved, and pretend reads are never used.
A bill is two kinds of request: one read of the whole page, then the table rows cut out, straightened and enlarged, up to six at a time.
Patram is not told what it said the first time. Where the two differ, the app asks a person. If the rows cannot be found there is no second look.
Tests: `.venv/bin/python -m pytest tests`. Bills and stock are kept in `storage/`, which is not committed.

To see a recall with stock already bought and issued, fill a separate practice store and open it on port 8001:
    DAWAROK_DATA=storage/demo .venv/bin/python -m app.demo
    DAWAROK_DATA=storage/demo .venv/bin/python -m uvicorn app.main:app --port 8001
Under Bills, Sample 1 is a bill this store has never seen, so you can take it all the way into stock. It was made with
`2_make_bills.py --set practice --bills 1 --seed 9 --list data/sample_failed_batches.csv` and is never used for scoring.
The store holds synthetic bills checked only against the failed list up to August 2026. In Recall, press "Get the newest list
from CDSCO" or load `data/sample_failed_batches.csv`. Batches listed later are then found, with the wards that hold them.

How stock is kept:
- Stock is always the sum of its movements (received, issued, sent back). Movements are never edited or deleted.
- The database itself refuses stock below zero, and a ward sending back more than it holds.
- A new failed list is added to the old ones, and every batch ever received is checked again, finished ones too.
- A medicine name that is almost a known one, like “Amiodipine”, is asked about, never corrected. Names already in stock are not asked about again.
- A value typed by hand that still fails a check (maths, expiry, close to a failed batch) is asked about once more, never refused.
- An exact match goes on hold at once. A close match cannot be issued until someone looks at the pack.
- A failed batch stays in the stock list while any ward still has some, even when the store shelf is empty.

Expiry and returns:
- Expiry lists what has expired or will within the months you choose, grouped by distributor.
- A return note starts from that list. Change it, print it, then mark it as sent. Stock leaves the register only then.
- The database refuses returning more than you have, or more than that distributor supplied. A sent note cannot be changed.
  If the distributor does not take a row, put it back in store. The note keeps the row, crossed out.

Scan, labels, notices and files:
- Scan reads QR codes, Data Matrix codes and barcodes on the device itself. Pictures are not uploaded and links are never opened.
  A code that holds only a web link or a product number has no batch number, and the app says so.
- Indian rules say what a pack's code must contain but not how it is laid out. The reader is tested on codes we made, not yet on real packs.
- Shelf and hold labels carry a QR code that opens the batch. Print them from the address other phones will use, not from `localhost`.
- A hold notice opens WhatsApp with the text filled in. You choose the person and press send. The app sends nothing.
- Stock, movements, recall matches, expiry and return notes download as Excel or CSV.

On a phone: open the app's address and use "Install on this device", or on an iPhone Share, then Add to Home Screen.
Browsers allow installing and live scanning only on an `https` address (or `localhost`). On a plain `http` address, scan by taking a photo.
Without a connection the app opens and says it cannot reach the server. It never shows old stock.

Before other people use it:
- There is no login yet. Open it only on a network you trust.
- "Expired" and "today" use the server's clock. On a hosted server set `TZ=Asia/Kolkata`.
- A store made by an earlier version is updated by itself the first time it is opened. Copy `storage/` first if it matters.

## The evaluation
`RESULTS.md` is built from saved Patram replies, so it can be rebuilt with no GPU and no key:
    .venv/bin/python eval/score.py test
    .venv/bin/python eval/write_results.py
`eval/after.py` sorts the mistakes by cause. It was written after the test and changes no result.
- `eval/make_pages.py` draws the pages. Practice pages use two layouts, test pages use six others and other medicines.
- `eval/FROZEN.json` holds the fingerprint of every rule, prompt and page, written before any test page was read.
  `write_results.py` checks them again and says so in the report if anything has changed since.
- `kaggle/eval_pages.ipynb` reads the pages with the official weights on two T4 GPUs, and with a 4-bit version on one.
  It needs your own access to Patram on Hugging Face. `kaggle/pack.py` makes the folder it reads.
- The public benchmark is CORD v2 by NAVER CLOVA (CC BY 4.0). Its pictures are not copied here.

## What the statuses mean
| Status | Meaning |
|---|---|
| STOP | Batch and medicine match a failed batch |
| CHECK | Close match. A person must look at the pack |
| UNREAD | Batch number could not be read |
| NOT_LISTED | No match. This does not mean the medicine is safe |

## Rules to keep
- Tune only on `dev`, `practice` and `eval_practice`. `eval_test` is read once, after the rules are frozen.
- Use synthetic bills, or real ones with written permission and names covered.
- Never commit `.env`.
