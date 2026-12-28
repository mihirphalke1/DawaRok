# Dawa Rok: a stock register that finds failed medicines
**Aakanksha Singh and Mihir Phalke. Track 4, Built for Bharat. Uses Patram 1.5 7B, self-hosted.**

## The problem
Every month India's drug regulator, CDSCO, lists medicine batches that failed testing. September to November 2026 added about 960. A small hospital store or chemist has its batch numbers only on paper purchase bills, so checking the list by hand is not realistic. The list also comes late: the medicine may already be in a ward. The person who needs help is the storekeeper with a phone and a pile of bills.

## The product
Photograph a bill and it becomes stock. Because every batch is now on record with its bill, distributor and ward, loading a new government list answers the question that matters: **which failed batches did we buy, who has them now, and who do we return them to?** The app also covers search, issue to wards, expiry, return notes, pack scanning, labels, WhatsApp hold notices and Excel. It installs on a phone.

## How Patram is used
**Patram does all the reading. Python makes every decision.** Bill layouts differ for every distributor, so there is no template. Patram reads the whole page into rows. The app then finds the rows in the photo, straightens and enlarges them, and asks Patram again without telling it what it said. We never ask Patram how sure it is. Doubt comes from evidence: the two reads differ, quantity × rate is not the amount, a date is impossible, a name or batch is almost a known one, or a batch number has no digit. A person settles each doubt beside the strip of paper it came from. An exact match to a failed batch is held at once. The app never calls a medicine safe, only "not on the list up to that month".

![The app asking about a batch number](bill.png)
*A real mistake by Patram on a poor photo. The first read dropped a character. The enlarged read found that one was missing but got it wrong: the paper says G37J836. This is why a person decides.*

## What we measured
Which kind of evidence catches the mistakes Patram makes silently? We drew 36 synthetic bills in six layouts not used for tuning: a third fair phone photos, a third poor, a third bad (folded, faded, stamped). They hold 2,010 printed values and 50 real failed batches from the CDSCO list. Rules, prompts and pages were fingerprinted before any was read, and each page was read once.

| First test | Wrong values accepted | Values a person is asked about | Failed batches missed |
|---|---|---|---|
| Patram alone, full weights | 229 (11.4%) | 0.2% | 11 of 50 |
| The app, full weights | 73 (3.6%) | 18.7% | 5 of 50 |
| The app, 4-bit | 79 (3.9%) | 18.0% | 4 of 50 |

**No single kind of evidence is enough.** Each one alone, next to Patram's own blanks:

| Evidence | Wrong values accepted | of which batch numbers | Failed batches missed |
|---|---|---|---|
| Bill maths and dates | 145 | 91 | 11 of 50 |
| Failed list and medicine names | 215 | 85 | 6 of 50 |
| Enlarged second look at the rows | 159 | 48 | 5 of 50 |
| A second read of the whole page | 100 | 49 | 6 of 50 |

- Maths catches prices but not one batch number. The enlarged look catches batch mistakes as well as a second full read, in half the time, so the app uses it with the other two.
- **No good batch was stopped** in 261.
- **By field** (full weights): expiry 96.8%, quantity 96.5%, amount 92.6%, medicine 90.0%, rate 80.4%, batch number 70.7%. Batch numbers fall from 80% on fair photos to 54% on bad ones, which is why the app exists.
- **Public benchmark:** on 50 CORD v2 test receipts, total 95.7%, price 97.6%, count 100%, item name 79.4%.

**The test found two real faults, and we fixed them.** On bills with a maker column, Patram gave the maker's code as the batch number, which hid 4 of the 5 missed batches. On one page the rows could not be found, and the app did not say so. It now asks about any batch number without a digit, and says when there was no second look.

We then drew 36 new bills in six new layouts (2,064 values, 49 failed batches), froze everything again, and read them once in 4-bit:

| Second test, 4-bit | Wrong values accepted | Values a person is asked about | Failed batches missed |
|---|---|---|---|
| Patram alone | 156 (7.6%) | 0.2% | 9 of 49 |
| The app as first tested | 32 (1.6%) | 15.3% | 1 of 49 |
| **The app now** | **30 (1.5%)** | 15.7% | **1 of 49** |

The app held up. The "no second look" fix was needed on one page and caught both wrong batch numbers there. The maker's code fix is still unproven, because Patram did not make that mistake once on these pages. No good batch was stopped. The new pages were easier for Patram, so this is not a before and after. In both tests, every wrong distributor name was the buyer's. The app now asks once about each distributor it has not bought from before. That came after the tests and is not in these numbers.

## Speed, cost and quantisation
| On Tesla T4 GPUs | Time a page | Pages a minute | Cost per 1,000 pages |
|---|---|---|---|
| App, full weights (fp16), two T4s | 79 s | 0.76 | $15.30 |
| **App, 4-bit (NF4), one T4** | **57 s** | **1.06** | **$5.52** |

On the second test, 4-bit took 63 s a page ($6.11). Cost is at $0.35 per T4 hour and leaves out idle time. In 4-bit the model takes 5.5 GB of GPU memory once loaded, and we found no clear difference in mistakes (−1.4 to +0.7 points). A small store adds a few bills a day, so one shared GPU can serve many stores. `serve/patram_server.py` runs it, and bills stay on machines the store chooses. We ran the whole app against it on one T4: 69 and 75 s from photo to questions.

## What it cannot do yet
The bills are synthetic: real ones bring handwriting, carbon copies and thermal print. No store has used it yet. More than half of its questions are about values that were right. There is no login. The pack scanner has not met real packs. Next: ten real bills with permission, one store for a month, and fewer needless questions on discounts and GST.

**Try it:** the live demo is at [dawa-rok.onrender.com](https://dawa-rok.onrender.com).

**Check it yourself:** every reply behind these tables is in the repository, and `eval/run.py` prints every table again with no GPU and no key, also [on Kaggle](https://www.kaggle.com/code/mihirphalke/dawa-rok-patram-evaluation). Every value Patram got wrong is listed, with what caught it or that nothing did.
