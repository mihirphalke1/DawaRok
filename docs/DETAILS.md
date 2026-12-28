# How Dawa Rok works, in detail

## Reading a bill
- A bill is two kinds of request to Patram: one read of the whole page, then the table rows cut out, straightened and enlarged, up to six at a time. Patram is not told what it said the first time.
- Where the two differ, the app asks a person. If the rows cannot be found and enlarged, the app says so and asks for every batch number to be compared with the paper.
- Every reply is saved. The same page is never sent twice unless the prompt changes. Replies to your own photos are kept in `storage/`, which is not committed.
- Patram never decides anything. It is not asked how sure it is, because a confident guess looks the same as a right answer.

## What raises a question
| Evidence | Example |
|---|---|
| Bill maths | quantity × rate is not the amount, or the rows do not add up to the total. Discounts, GST and free strips can cause this too, so the app asks and never rejects |
| Dates | an impossible or past expiry, a bill date in the future |
| Rows | a missing or repeated row number, a reply that was cut off |
| Failed list | a batch one slip away from a failed one |
| Medicine names | almost a known name, like “Amiodipine”. Never corrected by itself |
| New distributor | the first bill from a name the register has never bought from, because Patram sometimes gives the buyer as the seller. Asked once |
| Batch shape | no digit in the batch number, so it may be the maker's code |
| Enlarged second look | the enlarged rows say something else, or there was no second look |

## The failed list
| Status | Meaning |
|---|---|
| STOP | Batch and medicine match a failed batch. It goes on hold at once |
| CHECK | Close match. It cannot be issued until someone looks at the pack |
| UNREAD | The batch number could not be read |
| NOT_LISTED | Not on the list up to that month. **This does not mean the medicine is safe** |

- The matching rules are in `common.py` and were fixed before any testing.
- A new list is added to the old ones, and every batch ever received is checked again, finished ones too.
- In Recall, "Get the newest list from CDSCO" asks the government site for new months only. The public demo loads the copy saved in this project instead.
- `data/SOURCE.txt` says where the saved copy came from and when. `python 1_get_list.py` makes a new one.

## Stock
- Stock is always the sum of its movements: received, issued, sent back. Movements are never edited or deleted.
- The database itself refuses stock below zero, and a ward sending back more than it holds.
- A failed batch stays in the stock list while any ward still has some, even when the store shelf is empty.
- A value typed by hand that still fails a check is asked about once more, never refused.

## Expiry and returns
- Expiry lists what has expired or will within the months you choose, grouped by distributor.
- A return note starts from that list. Change it, print it, then mark it as sent. Stock leaves the register only then.
- The database refuses returning more than you have, or more than that distributor supplied. A sent note cannot be changed. If the distributor does not take a row, put it back in store, and the note keeps it crossed out.

## Scan, labels, notices and files
- Scan reads QR codes, Data Matrix codes and barcodes on the device itself. Pictures are not uploaded and links are never opened. A code that holds only a web link or a product number has no batch number, and the app says so.
- Shelf and hold labels carry a QR code that opens the batch. Print them from the address other phones will use, not from `localhost`.
- A hold notice opens WhatsApp with the text filled in. You choose the person and press send. The app sends nothing.
- Stock, movements, recall matches, expiry and return notes download as Excel or CSV.
- On a phone, use "Install on this device", or on an iPhone Share, then Add to Home Screen. Browsers allow installing and live scanning only on `https` or `localhost`. Without a connection the app says so, and never shows old stock.

## Settings
| Name | Meaning |
|---|---|
| `PATRAM_API_URL`, `PATRAM_API_KEY`, `PATRAM_MODEL` | where Patram runs. See `.env.example` |
| `DAWAROK_DATA` | the folder for bills and stock. `storage/` if not set |
| `DAWAROK_DEMO=1` | the public demo. Every visitor gets a private copy of the practice store, deleted after a day |
| `DAWAROK_DEMO_PAGES` | in the public demo with Patram connected, how many new pages all visitors together may send in a day. 60 if not set |
| `TZ` | set `Asia/Kolkata` on a hosted server, because "expired" and "today" use its clock |

## The scripts at the top level
`1_get_list.py` to `5_score.py` are where this project started. They read bills from the command line. The app uses `1_get_list.py` and `3_read_bills.py`.
`python 3_read_bills.py --fake` and `python -m app.pretend` make **pretend reads** with planted mistakes, for trying the code with no key. They are labelled on screen and are never reported as results.
