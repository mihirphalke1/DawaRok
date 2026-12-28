# Dawa Rok

**A stock register for small hospital stores and chemists that fills itself from paper purchase bills, and finds failed medicines after they have reached the ward.**

Photograph a bill. Patram 1.5 reads it. Plain Python checks every value and asks you only about the doubtful ones. Then the bill is in stock, and every batch you have ever received is checked against the government's list of failed batches, today and each time a new list comes out.

By **Aakanksha Singh and Mihir Phalke**, for Track 4 (Built for Bharat) of the Patram Innovision Hackathon.

**[Watch the video (2:34)](https://youtu.be/wxHZd9r3qKw)** | **[Open the live demo](https://dawa-rok.onrender.com)** | **[See the results on Kaggle](https://www.kaggle.com/code/mihirphalke/dawa-rok-patram-evaluation)**

![A bill being checked: the strip of paper, the value Patram read, and why the app is asking](docs/bill.png)

India's drug regulator, CDSCO, publishes a list of batches that failed testing every month. September to November 2026 added about 960. A small store has those batch numbers only on paper bills, so nobody can check them all, and by the time a batch is listed it may already be in a ward.

## What it does
- **Add a bill** from a phone photo. Each question shows the strip of paper it is about.
- **Stock**: search by medicine or batch. Every number opens the bill it came from.
- **Recall**: load the new list, and see which failed batches you hold, which ward has them, and who supplied them.
- **Expiry and returns**: what expires soon, and a return note for each distributor.
- **Issue** to a ward or counter. A failed batch cannot be issued.
- Scan the code on a pack, print shelf labels, send a hold notice by WhatsApp, download Excel or CSV, install it on a phone.

## Try it now
**Open the live demo: <https://dawa-rok.onrender.com>.** No key and no login. It runs on a free server. If nobody has used it for a while, the first page takes about a minute.

Or run it on your own computer:
```bash
docker build -t dawa-rok . && docker run -p 7860:7860 dawa-rok
```
Open http://localhost:7860. Or without Docker, with Python 3.12 and Node 22:
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
(cd web && npm install && npm run build)
DAWAROK_DEMO=1 DAWAROK_DATA=storage/public .venv/bin/python -m uvicorn app.main:app --port 7860
```
The bills are synthetic. Patram really read them, and its saved replies are used as they came, mistakes included. A new photo needs Patram connected, as below.

**Two minutes worth trying:** open Recall and load the newest list. The practice store was last checked in August 2026, so batches that were bought and issued in good faith now turn up as failed, with the wards that hold them.

![A failed batch traced from its distributor and bill to the three wards that hold it](docs/trail.png)

## Put the demo online
It needs no GPU and no key, and runs in 512 MB of memory. On [Render](https://render.com/docs/free), choose **New**, **Blueprint** and this repository: `render.yaml` fills in the rest, on the free plan. [docs/DEPLOY.md](docs/DEPLOY.md) has every step, also for a frontend on Vercel with the backend on Render. A free server sleeps after 15 minutes without visitors, and the next one waits about a minute. For a Hugging Face Space, which now needs a paid plan, see `deploy/space.py`.

## Use it for real, with your own Patram
On a machine with a 16 GB GPU, after accepting the terms on the [Patram 1.5 page](https://huggingface.co/bharatgenai/Patram1.5-7B):
```bash
pip install -r serve/requirements.txt && hf auth login
python serve/patram_server.py --port 8100
```
Then copy `.env.example` to `.env`, set the address, and start the app:
```bash
.venv/bin/python -m uvicorn app.main:app --port 8000
```
We ran exactly this on one Kaggle T4 (`eval/kaggle_live.py`), with two practice photos the app had no reply for. From photo to questions took 69 and 75 seconds, both looks included. All four failed batches on them were stopped. Of two misread batch numbers, the app asked about one and missed the other (`AER38Z87`, read as `AER38287`).

Any address that speaks the OpenAI chat format and runs Patram works too. Bills never leave the machines you choose.

## How Patram is used
**Patram does all the reading. Python makes every decision.**

1. Patram reads the whole page into rows: medicine, batch, expiry, quantity, rate, amount.
2. The app finds the table rows in the photo, straightens and enlarges them, and Patram reads them again without being told what it said before.
3. Python looks for evidence of a mistake: the two reads differ, the maths does not add up, a date is impossible, a name or batch is almost a known one, a batch number has no digit.
4. A person settles each doubt with the paper in front of them. Nothing is corrected silently, and the app never calls a medicine safe.

## Does it work?
We asked: **which kind of evidence catches the mistakes Patram makes without knowing it?** The rules, prompts and pages were frozen before any test page was read, and every page was read once.

**First test:** 36 synthetic bills in six layouts not used for tuning, as fair, poor and bad phone photos. 2,010 printed values and 50 real failed batches from the CDSCO list.

| | Wrong values accepted | Values a person is asked about | Failed batches missed | Good batches stopped |
|---|---|---|---|---|
| Patram alone | 229 (11.4%) | 0.2% | 11 of 50 | 0 of 261 |
| **With the app** | **73 (3.6%)** | 18.7% | **5 of 50** | 0 of 261 |
| With the app, 4-bit on one T4 | 79 (3.9%) | 18.0% | 4 of 50 | 0 of 261 |

No single kind of evidence does it. Bill maths catches prices but never a batch number. An enlarged second look at the rows catches batch mistakes as well as a second full read, in half the time.

**Second test:** the first one showed two faults. On bills with a maker column, Patram sometimes gave the maker's code as the batch number. And when the rows could not be found for a second look, the app did not say so. Both were fixed, then tested on 36 new bills in six new layouts, 2,064 values and 49 failed batches, frozen and read once.

| Second test, 4-bit | Wrong values accepted | Values a person is asked about | Failed batches missed | Good batches stopped |
|---|---|---|---|---|
| Patram alone | 156 (7.6%) | 0.2% | 9 of 49 | 0 of 271 |
| The app as first tested | 32 (1.6%) | 15.3% | 1 of 49 | 0 of 271 |
| **The app now** | **30 (1.5%)** | 15.7% | **1 of 49** | 0 of 271 |

The app held up on new pages. The "no second look" fix was needed on one page, and caught both wrong batch numbers there. **The maker code fix is still unproven:** half of the new bills have a maker column, but Patram did not make that mistake once. These pages were also easier for Patram, so the two tables are not a before and after.

After both tests we fixed one more thing they showed: every wrong distributor name was the buyer's. The app now asks once about each distributor it has not bought from before. That is not in these numbers.

**Speed and cost** for both looks at a page, at $0.35 per T4 hour:

| | Time a page | Pages a minute | Cost per 1,000 pages |
|---|---|---|---|
| Full weights (fp16), two T4s | 79 s | 0.76 | $15.30 |
| 4-bit (NF4), one T4 | 57 s | 1.06 | $5.52 |
| 4-bit, on the second test | 63 s | 0.95 | $6.11 |

**Public benchmark:** on 50 CORD v2 test receipts, Patram read 95.7% of totals, 97.6% of prices, 100% of counts and 79.4% of item names right.

Every table, accuracy for each field, and **every value Patram got wrong** are in [RESULTS.md](RESULTS.md) and [RESULTS_2.md](RESULTS_2.md).

One script scores the saved replies again and prints every result, with no GPU and no key:
```bash
.venv/bin/python eval/run.py
```
Or run it in the browser: [the Kaggle notebook](https://www.kaggle.com/code/mihirphalke/dawa-rok-patram-evaluation) does the same from a fresh copy of this repository, and shows which GPU made each reply. Its source is `kaggle/results.ipynb`.

To read the pages again on Kaggle's free GPUs, see `kaggle/eval_pages.ipynb` and `kaggle/pack.py`.

## What it cannot do yet
- **The bills in every test are synthetic**, drawn and damaged by a program. Real bills will be harder: handwriting, carbon copies, thermal print.
- **No chemist or hospital store has used it yet.**
- There is no login. Run it on a network you trust.
- The pack scanner has been tested on codes we made, not on real packs.
- It asks about nearly one value in five, and more than half of those questions turn out to be about values that were right.

## Where things are
| Folder | What is in it |
|---|---|
| `app/` | the server: reading, evidence, stock, recall, returns |
| `web/` | the phone and desktop app, in React |
| `serve/` | runs Patram 1.5 on your own GPU |
| `eval/` | the tests: how pages are drawn, frozen and scored |
| `bills/`, `reads/` | synthetic bills, and every reply behind the test results |
| `submission/` | the presentation, video, write-up, technical overview and snapshots |
| `docs/` | [technical overview](docs/TECHNICAL.md), [how to run it](docs/HOW_TO_RUN.md), [every detail](docs/DETAILS.md), [the two-page write-up](docs/WRITEUP.md) |

Tests: `.venv/bin/python -m pytest tests`

## Rules this project keeps
- Rules and prompts are tuned only on practice pages. A test set is read once, after it is frozen.
- Use synthetic bills, or real ones with written permission and names covered.
- Pretend reads are always labelled and never reported as results.
- Never commit `.env`.

The failed list is public data from [CDSCO](https://cdscoonline.gov.in/CDSCO/viewPublicNSQDrug). The public benchmark is [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) by NAVER CLOVA (CC BY 4.0). Patram 1.5 is by BharatGen and has its own terms.
