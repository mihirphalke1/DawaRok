# Dawa Rok: technical overview
Aakanksha Singh and Mihir Phalke. Patram Innovision Hackathon, Track 4.

Dawa Rok is a stock register for small hospital stores and chemists. It fills itself from photos of paper purchase bills, and checks every batch against the government's list of failed medicines. This paper explains how it is built, why, and how to check it.

**One rule shapes the design: Patram 1.5 does all the reading, and Python makes every decision.** A decision can then be explained, tested and repeated.

## 1. How the parts fit together
![Architecture](architecture.svg)

| Part | Built with | Size |
|---|---|---|
| Web app, installable on a phone | React 19, TypeScript, Vite, Tailwind | about 1,500 lines |
| Server | Python, FastAPI, SQLite | about 1,900 lines |
| Patram server | Transformers, bitsandbytes, FastAPI | 58 lines, one file |
| Tests | pytest | 236 tests |

The app server needs no GPU. Patram runs on its own machine, at an address the store sets.

## 2. From a photo to stock
1. **First read.** The photo is turned upright, reduced to at most 1,800 pixels a side and sent with one prompt. Patram returns JSON: the distributor, bill number, date and total, and for each row the medicine, batch, expiry, quantity, rate and amount. The prompt says to copy exactly and to use null when unsure. Temperature is 0.
2. **Finding the rows.** Plain image code looks for lines of ink, works out the tilt, and fits an even grid with as many rows as Patram read. It reads no text. If the fit is poor it returns nothing, and does not guess.
3. **Second look.** The rows are cut out, straightened, enlarged and sent up to six at a time with the column headings. Patram is not told what it said before.
4. **Evidence.** Python looks for signs of a mistake (section 3). Each one becomes a question.
5. **A person decides.** The question shows the strip of paper and both reads. Neither read wins by itself. A typed value that still fails a check is asked about once more, and never refused.
6. **Saving.** The bill enters stock in one database transaction. What Patram read is kept beside what the person confirmed.

If a reply is cut off, the complete rows are kept and the app says that rows may be missing. The same page is never sent twice for the same prompt.

## 3. Where doubt comes from
We never ask Patram how sure it is, because a confident guess looks the same as a right answer.

| Evidence | When the app asks |
|---|---|
| Two reads | the enlarged read gives another medicine, batch or expiry, or there was no second look |
| Bill maths | quantity × rate is not the amount, beyond 5 paise or half a paisa a unit, or the rows differ from the total by more than ₹1 |
| Dates | an expiry that has passed or is unusually far away, or a bill date in the future |
| Row numbers | a number is missing or used twice |
| Medicine names | a word is almost a known name, but not the same |
| Batch shape | no digit in the batch number, so it may be the maker's code |
| Failed list | the batch is a close match to a failed one |
| New distributor | the first bill from this name, because Patram sometimes gives the buyer |

Discounts, GST and free strips can break the maths on a correct bill. So the app asks, and never rejects.

## 4. Matching the failed list
The list holds 7,543 failed batches from January 2019 to November 2026. The rules are in `common.py` and were fixed before any testing.

| Result | Rule | What the app does |
|---|---|---|
| STOP | same batch, the medicine name matches, the expiry does not disagree | on hold at once, cannot be issued |
| CHECK | same batch but the name or expiry differs, or the batch differs only by look-alike characters or by one character | cannot be issued until someone looks at the pack |
| UNREAD | no batch number | asks for it |
| NOT_LISTED | no match | says "not on the list up to that month", never "safe" |

- **Look-alikes** count as the same character: O, Q, D and 0; I, L and 1; Z and 2; S and 5; B and 8; G and 6.
- **One character away** counts only for batches of five characters or more.
- **Names** are compared without words such as "tablets" or "IP". 70 out of 100 is a match.

Lists add up. A new one never replaces the old ones, and every batch ever received is checked again, finished ones too.

## 5. Guarantees in the database
These are rules inside SQLite, so a fault in the app cannot break them.

- Stock is never stored as a number. It is the sum of its movements: received, issued, returned, sent back.
- A movement can never be edited or deleted.
- Stock cannot go below zero, and a ward cannot return more than it holds.
- A bill row can enter stock only once. A repeated tap counts once.
- A distributor is never sent more than it supplied. A sent return note never changes.

## 6. Running Patram
`serve/patram_server.py` loads the official weights at one fixed revision and answers the part of the OpenAI chat format that the app uses.

- **4-bit (NF4)** with double quantisation. The picture part of the model stays in 16-bit, because Patram's own code cannot run it in 4-bit.
- **Memory:** 5.5 GB once loaded, and about 7.3 GB in use while reading, on one 16 GB Tesla T4. It is ready about 30 seconds after the weights are on disk.
- **One picture at a time.** One reply takes at most 280 seconds.
- **Access:** with a key it accepts other machines. Without one it listens only on its own.

We ran the whole app against this server on a Kaggle T4. Two photos took 69 and 75 seconds from photo to questions, both looks included. All four failed batches on them were stopped. Of two misread batch numbers, the app asked about one and missed the other.

## 7. How it was tested
**Question:** which kind of evidence catches the mistakes Patram makes without knowing it?

- **Pages:** 72 synthetic bills in 12 layouts not used for tuning, in two sets of 36. A third are fair phone photos, a third poor, and a third bad: folded, faded or stamped. They carry 99 real failed batches from the CDSCO list.
- **Freezing:** a fingerprint of the rules, prompts and pages was recorded before any page was read. Each page was read once.
- **Baseline:** Patram alone, with the same first prompt.
- **Public benchmark:** the first 50 receipts of the CORD v2 test split.

| | Wrong values accepted | Failed batches missed | Values a person is asked about |
|---|---|---|---|
| First test, Patram alone | 229 of 2,010 (11.4%) | 11 of 50 | 0.2% |
| First test, the app | 73 (3.6%) | 5 of 50 | 18.7% |
| First test, the app in 4-bit | 79 (3.9%) | 4 of 50 | 18.0% |
| Second test in 4-bit, Patram alone | 156 of 2,064 (7.6%) | 9 of 49 | 0.2% |
| Second test in 4-bit, the app now | 30 (1.5%) | 1 of 49 | 15.7% |

No good batch was stopped, out of 532. The second bills were easier for Patram, so compare within each test and not across them.

**How often Patram alone is exactly right**

| | Expiry | Quantity | Amount | Medicine | Rate | Batch number |
|---|---|---|---|---|---|---|
| First test, full weights | 96.8% | 96.5% | 92.6% | 90.0% | 80.4% | 70.7% |
| First test, 4-bit | 95.8% | 96.8% | 91.6% | 91.3% | 80.4% | 72.0% |
| Second test, 4-bit | 95.6% | 95.3% | 95.6% | 91.6% | 92.8% | 80.0% |

On CORD v2: count 100%, price 97.6%, total 95.7%, item name 79.4%.

**To try it:** the live demo is at [dawa-rok.onrender.com](https://dawa-rok.onrender.com).

**To check it:** `python eval/run.py` scores every saved reply again and prints all the tables, with no GPU and no key. [The Kaggle notebook](https://www.kaggle.com/code/mihirphalke/dawa-rok-patram-evaluation) does the same in a browser.

## 8. Speed and cost
| Both looks at a page | Time a page | Pages a minute | Cost per 1,000 pages |
|---|---|---|---|
| Full weights (fp16), two T4s | 79 s | 0.76 | $15.30 |
| 4-bit (NF4), one T4 | 57 s | 1.06 | $5.52 |
| 4-bit, second test | 63 s | 0.95 | $6.11 |

Cost is time at $0.35 per T4 hour, without idle time or the machine around the GPU. In 4-bit we found no clear difference in mistakes: between −1.4 and +0.7 points.

## 9. Privacy and safety
- Bills go only to the Patram address the store sets. Photos and replies stay in the store's own folder, which is never committed.
- Pack codes are read on the device. Links inside them are never opened.
- The app sends no messages. A person presses send in WhatsApp.
- In the public demo every visitor has a private copy, deleted after a day. With Patram connected, all visitors together can send 60 new pages a day.
- There is no login yet, so a store should run it only on a network it trusts.

## 10. Known limits
- All test bills are synthetic. Handwriting, carbon copies and thermal print will be harder.
- No store has used it yet.
- If both looks make the same mistake and nothing else disagrees, nobody is asked. The missed batch in the second test was one of these: `24020111`, read as `14020115` twice.
- More than half of the questions are about values that were right.
- The check for a maker's code did not fire in the second test, so it is unproven. The new distributor question came after both tests.
- The scanner has met only codes we made, not real packs.

## 11. Where to look
| Path | What is there |
|---|---|
| `app/reader.py`, `app/closer.py` | the two prompts and the calls to Patram |
| `app/lines.py` | finding and enlarging the rows |
| `app/evidence.py`, `common.py` | what raises a question, and the matching rules |
| `app/schema.sql` | the tables and the guarantees in section 5 |
| `app/recall.py`, `app/stock.py`, `app/returns.py` | recall, stock and return notes |
| `serve/patram_server.py` | Patram on your own GPU |
| `eval/`, `reads/` | the tests, and every reply behind the results |
