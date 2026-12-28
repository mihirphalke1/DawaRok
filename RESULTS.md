# Results

**The question:** which kind of evidence catches the mistakes Patram makes without knowing it?

**The answer:** no single kind does. A second read catches the most, bill maths catches prices but never a batch number, and an enlarged second look at the rows catches batch mistakes as well as a full second read at half the time.

- **Patram alone** got 229 of 2,010 values wrong without a sign of doubt (11.4%), and with only an exact match to the failed list, 11 of 50 failed batches would have gone into stock.
- **The app** cut that to 73 (3.6%) and 5 failed batches. It asked a person about 19% of the values. More than half of those questions were about values that were right.
- **It is not good enough to trust blindly.** 4 of the 5 missed batches have one cause: on bills with a maker column, Patram gave the maker code as the batch number. The fifth is on the one page where the rows could not be found for a second look.
- **The 4-bit version** was not clearly better or worse than the full weights (4 failed batches missed, 79 wrong values), on one T4 instead of two, for $5.52 instead of $15.30 per 1,000 pages.
- **No good batch was stopped** in 261.

## What was tested
- **Our pages:** 36 pages, 311 medicine rows, 2010 printed values, 50 failed batches. Every page is a different synthetic bill, drawn by `eval/make_pages.py`, in six layouts that were not used for practice. A third are fair phone photos, a third poor, a third bad: folded, faded, tilted, ticked and stamped. The failed batches are real entries from the CDSCO list.
- **The model:** `bharatgenai/Patram1.5-7B`, revision `02bef1fe7f87`, full weights in 16-bit (fp16) on 2 × Tesla T4, and 4-bit (NF4) on one Tesla T4, with the picture part and the last layer kept in 16-bit. Transformers 4.57.6, torch 2.11.0+cu130, no sampling.
- **Frozen first:** every rule, prompt and page was fingerprinted at 2026-12-27T19:04:09+05:30, before any test page was read. Each page was read once per method. Changed since then: `app/evidence.py`, `app/lists.py`, `app/reader.py`, `eval/score.py`.
- **The 95% intervals** resample whole pages, because mistakes on one page tend to come together.

## How well Patram reads
| Value | Full weights | fair pages | poor pages | bad pages | 4-bit |
|---|---|---|---|---|---|
| Medicine name | 280 of 311 (90.0%) | 100 of 101 (99.0%) | 94 of 100 (94.0%) | 86 of 110 (78.2%) | 284 of 311 (91.3%) |
| Batch number | 220 of 311 (70.7%) | 81 of 101 (80.2%) | 80 of 100 (80.0%) | 59 of 110 (53.6%) | 224 of 311 (72.0%) |
| Expiry | 301 of 311 (96.8%) | 101 of 101 (100.0%) | 100 of 100 (100.0%) | 100 of 110 (90.9%) | 298 of 311 (95.8%) |
| Quantity | 300 of 311 (96.5%) | 101 of 101 (100.0%) | 99 of 100 (99.0%) | 100 of 110 (90.9%) | 301 of 311 (96.8%) |
| Rate | 250 of 311 (80.4%) | 101 of 101 (100.0%) | 92 of 100 (92.0%) | 57 of 110 (51.8%) | 250 of 311 (80.4%) |
| Amount | 288 of 311 (92.6%) | 101 of 101 (100.0%) | 98 of 100 (98.0%) | 89 of 110 (80.9%) | 285 of 311 (91.6%) |
| Distributor | 35 of 36 (97.2%) | 11 of 12 (91.7%) | 12 of 12 (100.0%) | 12 of 12 (100.0%) | 32 of 36 (88.9%) |
| Bill number | 33 of 36 (91.7%) | 12 of 12 (100.0%) | 11 of 12 (91.7%) | 10 of 12 (83.3%) | 33 of 36 (91.7%) |
| Bill date | 35 of 36 (97.2%) | 12 of 12 (100.0%) | 12 of 12 (100.0%) | 11 of 12 (91.7%) | 36 of 36 (100.0%) |
| Bill total | 36 of 36 (100.0%) | 12 of 12 (100.0%) | 12 of 12 (100.0%) | 12 of 12 (100.0%) | 36 of 36 (100.0%) |

Spacing, capitals and `190.8` for `190.80` are not counted as mistakes. A blank is counted as not right, but it is never accepted in silence.

## Which evidence catches the silent errors
A silent error is a wrong value that nobody is asked about. Each line adds one more kind of evidence.
- **Read twice:** the same question on the same photo, shifted and 7% smaller, so Patram cuts it into different tiles.
- **Bill maths and dates:** quantity × rate = amount, the total, row numbers, impossible or past expiry.
- **Failed list and medicine names:** a batch one slip away from a failed one, or a name almost like a known medicine.
- **Enlarged re-read:** the table rows cut out, straightened, enlarged and read again. Patram is not told what it said before. The rows could not be found on 1 of 36 pages, so there was no second look there: test_032 (the same with 4-bit).

| Way of checking | Wrong values accepted | 95% interval | of which batch numbers | Values sent to a person | 95% interval | Questions on right values | Failed batches missed | Good batches stopped |
|---|---|---|---|---|---|---|---|---|
| Patram alone | 229 of 2010 (11.4%) | 7.6% to 15.4% | 91 | 4 of 2010 (0.2%) | 0.0% to 0.6% | 1 | 11 of 50 | 0 of 261 |
| + read twice | 100 of 2010 (5.0%) | 3.0% to 7.4% | 49 | 198 of 2010 (9.9%) | 5.7% to 14.4% | 66 | 6 of 50 | 0 of 261 |
| + bill maths and dates | 62 of 2010 (3.1%) | 1.9% to 4.6% | 49 | 388 of 2010 (19.3%) | 12.6% to 26.2% | 218 | 6 of 50 | 0 of 261 |
| + failed list and medicine names | 59 of 2010 (2.9%) | 1.7% to 4.4% | 47 | 417 of 2010 (20.7%) | 13.9% to 27.8% | 244 | 5 of 50 | 0 of 261 |
| + enlarged re-read | 46 of 2010 (2.3%) | 1.3% to 3.5% | 35 | 448 of 2010 (22.3%) | 15.4% to 29.5% | 262 | 5 of 50 | 0 of 261 |

Each kind alone, next to Patram's own blanks, and the app as it is:

| Way of checking | Wrong values accepted | 95% interval | of which batch numbers | Values sent to a person | 95% interval | Questions on right values | Failed batches missed | Good batches stopped |
|---|---|---|---|---|---|---|---|---|
| read twice | 100 of 2010 (5.0%) | 3.0% to 7.4% | 49 | 198 of 2010 (9.9%) | 5.7% to 14.4% | 66 | 6 of 50 | 0 of 261 |
| bill maths and dates | 145 of 2010 (7.2%) | 5.0% to 9.8% | 91 | 248 of 2010 (12.3%) | 7.0% to 18.2% | 161 | 11 of 50 | 0 of 261 |
| failed list and medicine names | 215 of 2010 (10.7%) | 7.1% to 14.5% | 85 | 46 of 2010 (2.3%) | 1.6% to 3.0% | 29 | 6 of 50 | 0 of 261 |
| enlarged re-read | 159 of 2010 (7.9%) | 4.8% to 11.4% | 48 | 104 of 2010 (5.2%) | 3.3% to 7.3% | 31 | 5 of 50 | 0 of 261 |
| the app without its enlarged re-read | 131 of 2010 (6.5%) | 4.3% to 9.0% | 85 | 290 of 2010 (14.4%) | 8.8% to 20.6% | 189 | 6 of 50 | 0 of 261 |
| the app: one read, enlarged re-read, maths, dates, list and names | 73 of 2010 (3.6%) | 2.2% to 5.4% | 47 | 375 of 2010 (18.7%) | 12.6% to 25.2% | 216 | 5 of 50 | 0 of 261 |
| the app, if it understood exact discounts and GST | 73 of 2010 (3.6%) | 2.2% to 5.4% | 47 | 324 of 2010 (16.1%) | 9.9% to 22.7% | 165 | 5 of 50 | 0 of 261 |

"Exact discounts and GST" was fixed before the test: a row that is off by exactly a whole-percent discount, or a total that is off by exactly 5, 12 or 18% GST, would raise no question. The app does ask about them.

What raised a question on each value Patram got wrong:

| Raised by | Wrong values |
|---|---|
| **nothing: silent under every check** | 46 |
| bill maths or dates and second read | 46 |
| enlarged re-read and second read | 45 |
| bill maths or dates | 38 |
| second read | 27 |
| enlarged re-read | 13 |
| enlarged re-read and list or names and second read | 10 |
| enlarged re-read and list or names | 2 |
| left blank | 2 |
| list or names and second read | 1 |
| left blank and second read | 1 |
| list or names | 1 |

Rows invented by Patram: 1.

## Why it went wrong
Looked at after the test, by `eval/after.py`. It explains the mistakes and changes none of the numbers above.

| What went wrong | Full weights | of which nobody was asked | 4-bit | of which nobody was asked |
|---|---|---|---|---|
| Quantity, rate or amount: misread | 52 | 7 | 56 | 14 |
| MRP taken as the rate | 37 | 1 | 35 | 2 |
| Batch number: other misread | 36 | 6 | 37 | 6 |
| Maker code taken as the batch number | 30 | 23 | 23 | 19 |
| Medicine name: misread | 25 | 5 | 26 | 5 |
| Batch number: look-alikes only, such as O for 0 or I for 1 | 22 | 15 | 23 | 13 |
| Value from another row | 9 | 2 | 6 | 3 |
| Expiry: misread | 8 | 3 | 12 | 4 |
| Row skipped | 6 | 6 | 6 | 6 |
| Bill details: misread | 5 | 5 | 7 | 7 |
| Left blank | 2 | 0 | 0 | 0 |

**Failed batches the app missed.** Full weights: 5 of 50 (2% to 20%), against 11 of 50 (10% to 35%) for Patram alone. 4-bit: 4 of 50 (2% to 16%), against 10 of 50 (9% to 32%).

| Page | Kind | Row | Version | Printed | Patram read | What went wrong |
|---|---|---|---|---|---|---|
| test_003 | fair | 3 | 4-bit | `T250024` | `SMP` | Maker code taken as the batch number |
| test_003 | fair | 3 | full weights | `T250024` | `SMP` | Maker code taken as the batch number |
| test_009 | poor | 5 | full weights | `IT01501` | `SMP` | Maker code taken as the batch number |
| test_015 | bad | 4 | 4-bit | `4EC038092` | `XYZ` | Maker code taken as the batch number |
| test_015 | bad | 4 | full weights | `4EC038092` | `XYZ` | Maker code taken as the batch number |
| test_021 | fair | 5 | 4-bit | `SGYT134` | `SMP` | Maker code taken as the batch number |
| test_021 | fair | 5 | full weights | `SGYT134` | `SMP` | Maker code taken as the batch number |
| test_032 | bad | 3 | 4-bit | `PAK825` | `PAH826` | Batch number: other misread |
| test_032 | bad | 3 | full weights | `PAK825` | `PAH826` | Batch number: other misread |

One layout has a maker column (`Mfg`) beside the batch column. On its 6 pages Patram gave the maker code as the batch number 30 times, even on clear photos, and 23 times nobody was asked.
Those codes have no digit in them, and among 7,562 batch numbers on the CDSCO list we found no real one without a digit. Asking about every such batch would have caught all 30. That rule was not in the app when it was tested, so it is not counted here.
Look-alike characters did not hide any failed batch from the app, because the list check treats O and 0, or I and 1, as the same.

**Do the methods really differ?** Each line compares two methods on the same pages. Below zero means worse.

| Change | Fewer wrong values accepted, in points | 95% interval | Clear difference? |
|---|---|---|---|
| Patram alone → the app | +7.8 | +4.6 to +11.0 | yes |
| The app without its enlarged re-read → with it | +2.9 | +1.5 to +4.6 | yes |
| Enlarged re-read → a second full read instead, with the same maths, dates, list and names | +0.7 | -0.3 to +2.0 | no |
| The app, full weights → the app, 4-bit | -0.3 | -1.4 to +0.7 | no |

## Full weights against 4-bit
| Way of checking | Wrong values accepted | 95% interval | of which batch numbers | Values sent to a person | 95% interval | Questions on right values | Failed batches missed | Good batches stopped |
|---|---|---|---|---|---|---|---|---|
| Full weights, Patram alone | 229 of 2010 (11.4%) | 7.6% to 15.4% | 91 | 4 of 2010 (0.2%) | 0.0% to 0.6% | 1 | 11 of 50 | 0 of 261 |
| Full weights, the app | 73 of 2010 (3.6%) | 2.2% to 5.4% | 47 | 375 of 2010 (18.7%) | 12.6% to 25.2% | 216 | 5 of 50 | 0 of 261 |
| 4-bit, Patram alone | 231 of 2010 (11.5%) | 7.4% to 16.0% | 87 | 0 of 2010 (0.0%) | none on 36 pages; up to 8% of pages could differ | 0 | 10 of 50 | 0 of 261 |
| 4-bit, the app | 79 of 2010 (3.9%) | 2.2% to 6.1% | 42 | 361 of 2010 (18.0%) | 12.0% to 24.4% | 209 | 4 of 50 | 0 of 261 |

## Speed and cost
| Read | GPU | Average | Median | Pages a minute | Cost per 1,000 pages |
|---|---|---|---|---|---|
| Full weights, one read | 2 × T4 | 52 s | 52 s | 1.15 | $10.15 |
| Full weights, second full read | 2 × T4 | 52 s | 52 s | 1.15 | $10.14 |
| Full weights, enlarged rows | 2 × T4 | 27 s | 27 s | 2.22 | $5.26 |
| **Full weights, the app: one read and enlarged rows** | 2 × T4 | 79 s | 76 s | 0.76 | $15.30 |
| 4-bit, one read | 1 × T4 | 36 s | 36 s | 1.68 | $3.47 |
| 4-bit, enlarged rows | 1 × T4 | 22 s | 22 s | 2.79 | $2.09 |
| **4-bit, the app: one read and enlarged rows** | 1 × T4 | 57 s | 56 s | 1.06 | $5.52 |

Cost is time multiplied by $0.35 per T4 per hour, [Google Cloud's on-demand price for Iowa](https://cloud.google.com/products/compute/gpus-pricing), read on 27 December 2026. It leaves out the machine around the GPU, idle time and start-up. Pages were read one at a time.

## Public benchmark: CORD v2 receipts
The first 50 receipts of the test split of [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) by NAVER CLOVA (CC BY 4.0), one read each with the full weights and one prompt written on the validation split.

| Value | Exactly right | 95% interval |
|---|---|---|
| Item name | 100 of 126 (79.4%) | 69.6% to 87.3% |
| Item count | 107 of 107 (100.0%) | all on 43 pages; up to 7% of pages could differ |
| Item price | 120 of 123 (97.6%) | 93.0% to 100.0% |
| Total to pay | 45 of 47 (95.7%) | 89.4% to 100.0% |

## What these numbers do not show
- **The bills are synthetic.** They are drawn by a program and damaged by a program. Real bills bring handwriting, odd layouts, carbon copies and thermal print that these do not have. No real bill was used, because none was offered with permission.
- **The bad pages are bad on purpose.** On the worst of them, such as `test_031`, a person would also hesitate over a few batch numbers. There the right answer is to ask, and a confident guess counts as an error.
- **One source of damage.** The same program damages practice and test pages. Layouts, medicines, batches and photos differ, but the kinds of damage are the same.
- **What was decided before the test, on 8 practice pages:** 16-bit fp16 weights, how the rows are found and enlarged, the medicine name check, and the "exact discounts and GST" line. An earlier enlarged re-read, of the bottom half of the page without its headings, misled Patram and was dropped.
- **We drew the test pages ourselves** and looked at them to check they were drawn properly. Nothing was read or checked by a program on them before the freeze.
- **The questions are counted, not answered.** We assume a person who is asked looks at the paper and gets it right. We have not measured how often a busy person does.
- **Failed batches are few.** With 50 on the test pages, missing none would still leave room for a few in a hundred.
- **QR codes are not in these numbers.** The reader was tested on codes we made ourselves, not on real packs.
- **A list match is not a safety check.** A batch that is not on the list has only not been listed.
- **What changed after this test.** `app/evidence.py` and `eval/score.py` gained two fixes, which are switched off in these tables. `app/lists.py` and `app/reader.py` changed only for the public demo: where files are kept, and remembering an answer instead of working it out again. The tables come out the same. Whether the fixes hold on new pages is in [RESULTS_2.md](RESULTS_2.md).

## Every value Patram got wrong on our pages, full weights
| Page | Kind | Value | Printed | Patram read | Raised by |
|---|---|---|---|---|---|
| test_001 | fair | row 7, batch number | `X37I139` | `X371139` | second read |
| test_002 | fair | row 2, batch number | `ZXO23729` | `ZX023729` | **nothing** |
| test_002 | fair | row 4, batch number | `LXZ19O32` | `LXZ19032` | **nothing** |
| test_003 | fair | row 1, batch number | `U34705` | `ABC` | **nothing** |
| test_003 | fair | row 2, batch number | `G48312` | `ABC` | **nothing** |
| test_003 | fair | row 3, batch number | `T250024` | `SMP` | **nothing** |
| test_003 | fair | row 4, batch number | `4616Z` | `SMP` | **nothing** |
| test_003 | fair | row 5, batch number | `028485` | `XYZ` | **nothing** |
| test_003 | fair | row 6, batch number | `063973` | `XYZ` | **nothing** |
| test_004 | fair | row 9, batch number | `M47O602` | `M470602` | **nothing** |
| test_005 | fair | row 6, medicine name | `Sorbitol 70% IP (Non Crysallizing)` | `Sorbitol 70% IP (Non Crystallizing)` | **nothing** |
| test_007 | poor | row 6, batch number | `R53O154` | `R530154` | **nothing** |
| test_008 | poor | row 3, batch number | `DBL54O31` | `DBL54031` | enlarged re-read, second read |
| test_008 | poor | row 8, medicine name | `Piperacillin & Tazobactam Inj I.P -4.5gm` | `Piperacillin & Tazobactam Inj 1.P -4.3gm` | enlarged re-read, second read |
| test_009 | poor | row 1, batch number | `XS-64730` | `SMP` | enlarged re-read |
| test_009 | poor | row 2, batch number | `I83575` | `ABC` | enlarged re-read |
| test_009 | poor | row 3, batch number | `845125` | `ABC` | enlarged re-read |
| test_009 | poor | row 4, batch number | `Y75829` | `SMP` | enlarged re-read |
| test_009 | poor | row 5, batch number | `IT01501` | `SMP` | **nothing** |
| test_009 | poor | row 6, batch number | `26FND37` | `SMP` | **nothing** |
| test_009 | poor | row 7, batch number | `FW-45002` | `XYZ` | **nothing** |
| test_010 | poor | row 4, batch number | `B2508249B` | `B25082498` | enlarged re-read, list or name, second read |
| test_010 | poor | row 7, batch number | `KI5846` | `K15846` | **nothing** |
| test_011 | poor | row 4, medicine name | `Hydroxyzine Tablets 25mg` | `Hydroxyazine Tablets 25mg` | enlarged re-read, list or name, second read |
| test_011 | poor | row 6, batch number | `BKT39A83` | `BKT39AB3` | enlarged re-read |
| test_012 | poor | row 1, rate | `59.40` | `59.48` | maths |
| test_012 | poor | row 1, amount | `712.80` | `712.88` | maths, second read |
| test_012 | poor | row 2, batch number | `L50S938` | `L505938` | second read |
| test_012 | poor | row 2, amount | `5465.00` | `5465.80` | maths, second read |
| test_012 | poor | row 6, batch number | `IFIS25025` | `IF1526025` | enlarged re-read, second read |
| test_013 | bad | row 1, medicine name | `Cefixime Dispersible Tablets I.P.` | `Cefoxime Dispersible Tablets IP` | list or name, second read |
| test_013 | bad | row 1, batch number | `PYITL003` | `PYTL003` | enlarged re-read, list or name, second read |
| test_013 | bad | row 1, quantity | `50` | `56` | maths, second read |
| test_013 | bad | row 1, rate | `186.08` | `229.15` | maths, second read |
| test_013 | bad | row 2, batch number | `HLI511G` | `HL511G` | enlarged re-read, list or name, second read |
| test_013 | bad | row 2, rate | `301.33` | `379.15` | maths, second read |
| test_013 | bad | row 3, batch number | `Z56874` | `256874` | **nothing** |
| test_013 | bad | row 3, rate | `295.24` | `420.86` | maths, second read |
| test_013 | bad | row 4, rate | `268.96` | `401.47` | maths, second read |
| test_013 | bad | row 5, batch number | `ODD68M95` | `OD68M96` | enlarged re-read, second read |
| test_013 | bad | row 5, rate | `220.55` | `316.73` | maths, second read |
| test_013 | bad | row 6, quantity | `30` | `5` | maths, second read |
| test_013 | bad | row 6, rate | `18.60` | `23.15` | maths, second read |
| test_013 | bad | row 7, rate | `165.81` | `222.34` | maths |
| test_013 | bad | row 8, medicine name | `Becosules Capsules` | `Beclomethasone Capsules` | enlarged re-read, second read |
| test_013 | bad | row 8, rate | `364.83` | `476.49` | maths, second read |
| test_013 | bad | row 9, rate | `189.44` | `279.19` | maths, second read |
| test_013 | bad | row 10, rate | `136.68` | `174.75` | maths, second read |
| test_013 | bad | row 10, amount | `3417.00` | `4417.00` | maths, second read |
| test_014 | bad | row 1, batch number | `PW9876` | `F09876` | enlarged re-read, second read |
| test_014 | bad | row 2, batch number | `26243` | `F6243` | enlarged re-read, second read |
| test_014 | bad | row 4, batch number | `JXJ67Z70` | `JKJ67E70` | enlarged re-read, second read |
| test_014 | bad | row 6, batch number | `R66T703` | `F66703` | enlarged re-read, second read |
| test_014 | bad | row 6, expiry | `Jun-29` | `Jun-28` | **nothing** |
| test_014 | bad | row 6, rate | `202.79` | `202.19` | maths, second read |
| test_014 | bad | row 7, batch number | `KGR03238` | `FGR1239` | enlarged re-read, second read |
| test_014 | bad | row 8, batch number | `JSX76P38` | `FJX76F38` | enlarged re-read, second read |
| test_014 | bad | row 9, medicine name | `Furosemide Tablets 40mg` | `Purosemide Tablets 40mg` | enlarged re-read, second read |
| test_014 | bad | row 9, batch number | `RPZ09K90` | `RP600K30` | enlarged re-read, second read |
| test_015 | bad | row 1, batch number | `028087` | `XYZ` | **nothing** |
| test_015 | bad | row 1, expiry | `11/2028` | `11/2026` | maths |
| test_015 | bad | row 2, batch number | `499686` | `SMP` | **nothing** |
| test_015 | bad | row 3, batch number | `RW7430` | `XYZ` | second read |
| test_015 | bad | row 3, rate | `61.52` | `61.92` | maths |
| test_015 | bad | row 4, batch number | `4EC038092` | `XYZ` | **nothing** |
| test_015 | bad | row 5, batch number | `E28L113` | `XYZ` | **nothing** |
| test_015 | bad | row 6, batch number | `W47781` | `XYZ` | enlarged re-read |
| test_015 | bad | row 7, batch number | `8790U` | `ABC` | enlarged re-read |
| test_015 | bad | row 8, batch number | `2383W` | `XYZ` | enlarged re-read |
| test_016 | bad | row 1, rate | `173.51` | `218.68` | maths |
| test_016 | bad | row 2, rate | `98.00` | `142.48` | maths |
| test_016 | bad | row 3, rate | `182.88` | `256.49` | maths |
| test_016 | bad | row 3, amount | `2084.83` | `3084.83` | maths |
| test_016 | bad | row 4, rate | `361.43` | `494.26` | maths, second read |
| test_016 | bad | row 5, batch number | `M70J361` | `M701361` | enlarged re-read |
| test_016 | bad | row 5, rate | `156.87` | `213.35` | maths |
| test_016 | bad | row 5, amount | `2980.53` | `4266.70` | maths |
| test_016 | bad | row 6, rate | `127.90` | `159.58` | maths |
| test_016 | bad | row 6, amount | `1534.80` | `1907.06` | maths, second read |
| test_016 | bad | row 7, rate | `244.44` | `358.16` | maths |
| test_016 | bad | row 7, amount | `6599.88` | `10749.60` | maths, second read |
| test_016 | bad | row 8, rate | `313.13` | `425.35` | **nothing** |
| test_016 | bad | row 8, amount | `14873.68` | `21267.50` | **nothing** |
| test_016 | bad | row 9, rate | `215.57` | `283.46` | maths |
| test_016 | bad | row 9, amount | `9700.65` | `14173.68` | maths, second read |
| test_016 | bad | row 10, rate | `280.80` | `376.49` | maths |
| test_016 | bad | row 10, amount | `5054.40` | `7509.80` | maths, second read |
| test_016 | bad | row 11, medicine name | `Phenytoin Sodium Tablets I.P 100 mg` | `Phenytoin Sodium Tablets IP 100 mg` | **nothing** |
| test_016 | bad | row 11, rate | `291.71` | `422.94` | maths |
| test_016 | bad | row 11, amount | `3500.52` | `5069.28` | maths |
| test_017 | bad | row 3, medicine name | `Azithromycin Tablets 500mg` | `Arithromycin Tablets 500mg` | enlarged re-read, list or name, second read |
| test_017 | bad | row 3, batch number | `PME56E15` | `PME50E45` | enlarged re-read, second read |
| test_017 | bad | row 3, rate | `315.98` | `345.98` | maths, second read |
| test_017 | bad | row 4, batch number | `CFI49M82` | `CFL49M82` | second read |
| test_017 | bad | row 5, medicine name | `Rabeprazole Tablets 20mg` | `Rabiprazole Tablets 40mg` | enlarged re-read, list or name, second read |
| test_017 | bad | row 5, batch number | `845440` | `845449` | enlarged re-read, second read |
| test_017 | bad | row 5, rate | `389.07` | `369.07` | **nothing** |
| test_017 | bad | row 5, amount | `19453.50` | `18453.50` | **nothing** |
| test_017 | bad | row 6, rate | `323.35` | `3+3.35` | maths, second read |
| test_017 | bad | row 7, medicine name | `3% Sodium Chloride Injection USP` | `5% Sodium Chloride Injection USP` | enlarged re-read |
| test_017 | bad | row 7, quantity | `50` | `30` | maths |
| test_017 | bad | row 8, batch number | `VSX59D14` | `VX59D14` | enlarged re-read |
| test_017 | bad | bill number | `E350/017` | `E350/037` | second read |
| test_018 | bad | row 1, batch number | `WW8151` | `WMB15` | enlarged re-read |
| test_018 | bad | row 2, medicine name | `Insulin Glargine 100IU` | `Insulin Glargine 100U` | enlarged re-read, second read |
| test_018 | bad | row 2, batch number | `OK-61807` | `OK-61887` | **nothing** |
| test_018 | bad | row 4, medicine name | `Ecosprin 75 Tab` | `Metronidazole Tablets 400mg` | enlarged re-read, second read |
| test_018 | bad | row 5, medicine name | `Augmentin 625 Duo` | `Ecosprin 75 Tab` | enlarged re-read, second read |
| test_018 | bad | row 6, medicine name | `Rosuvastatin Tablets 10mg` | `Augmentin 625 Duo` | enlarged re-read, second read |
| test_018 | bad | row 7, medicine name | `Paracetamol Tablets IP 500 mg` | `Rosuvastatin Tablets 10mg` | enlarged re-read, second read |
| test_018 | bad | row 7, rate | `377.77` | `377.27` | maths, second read |
| test_018 | bad | row 8, medicine name | `Paracetamol Tablets IP 650 mg,` | `Paracetamol Tablets IP 500 mg` | enlarged re-read, second read |
| test_018 | bad | row 9, medicine name | `Electral Powder 21.8g` | `Paracetamol Tablets IP 650 mg` | enlarged re-read, second read |
| test_018 | bad | row 9, rate | `388.98` | `368.98` | second read |
| test_018 | bad | row 9, amount | `7779.60` | `7379.60` | second read |
| test_020 | fair | row 2, batch number | `FTH67I22` | `FTH67122` | **nothing** |
| test_021 | fair | row 1, batch number | `S74N521` | `ABC` | **nothing** |
| test_021 | fair | row 2, batch number | `4016S` | `SMP` | **nothing** |
| test_021 | fair | row 3, batch number | `393232` | `XYZ` | **nothing** |
| test_021 | fair | row 4, batch number | `GFM19491` | `ABC` | **nothing** |
| test_021 | fair | row 5, batch number | `SGYT134` | `SMP` | **nothing** |
| test_021 | fair | row 6, batch number | `GZP54P71` | `XYZ` | **nothing** |
| test_021 | fair | row 7, batch number | `MP-19100` | `SMP` | **nothing** |
| test_021 | fair | row 8, batch number | `5848G` | `XYZ` | **nothing** |
| test_021 | fair | row 9, batch number | `V97W056` | `SMP` | **nothing** |
| test_022 | fair | distributor | `PLACEHOLDER DRUG LINES` | `Sample Hospital Store` | **nothing** |
| test_025 | poor | row 3, batch number | `H66O125` | `H660125` | **nothing** |
| test_025 | poor | row 5, medicine name | `Pantoprazole Mouth Dissolving Tablets 20 mg` | `Paritroazole Mouth Dissolving Tablets 20 mg` | enlarged re-read, second read |
| test_025 | poor | row 6, medicine name | `Amlodipine Tablets 5mg` | `Amiodipine Tablets 5mg` | enlarged re-read, list or name |
| test_025 | poor | row 6, quantity | `50` | `60` | maths, second read |
| test_026 | poor | row 3, batch number | `QPD35979` | `QFD35979` | second read |
| test_026 | poor | row 4, batch number | `QOA12Z29` | `QOA12229` | **nothing** |
| test_027 | poor | row 8, medicine name | `Levosalbutamol, Guaiphenesin & Ambroxol Hcl Syrup` | `Levosulbutamol, Guaphenesis & Ambroxol Hcl Syrup` | enlarged re-read, list or name, second read |
| test_028 | poor | row 7, batch number | `ATI72466` | `AT172466` | second read |
| test_029 | poor | row 5, medicine name | `Nitrazepam Tablets I.P. 10 mg. (Nitravet-10)` | `Nitrazepam Tablets I.P. 40 mg. (Nitravet-10)` | enlarged re-read, second read |
| test_030 | poor | row 1, rate | `61.78` | `77.37` | maths |
| test_030 | poor | row 2, rate | `21.86` | `32.40` | maths |
| test_030 | poor | row 3, batch number | `0794S` | `07945` | enlarged re-read, second read |
| test_030 | poor | row 3, rate | `301.39` | `450.87` | maths |
| test_030 | poor | row 4, batch number | `V68U058` | `V68U858` | second read |
| test_030 | poor | row 4, rate | `30.92` | `46.84` | maths |
| test_030 | poor | row 5, rate | `77.65` | `103.01` | maths |
| test_030 | poor | row 6, rate | `266.61` | `375.37` | maths |
| test_030 | poor | row 7, rate | `175.84` | `260.31` | maths |
| test_030 | poor | bill number | `E952/030` | `E952/038` | second read |
| test_031 | bad | row 1, batch number | `IXS25W72` | `DXS20172` | enlarged re-read, second read |
| test_031 | bad | row 1, expiry | `10/28` | `04/28` | enlarged re-read, second read |
| test_031 | bad | row 1, quantity | `100` | `10` | maths, second read |
| test_031 | bad | row 1, rate | `356.16` | `264.96` | maths, second read |
| test_031 | bad | row 1, amount | `35616.00` | `2661.60` | maths, second read |
| test_031 | bad | row 2, medicine name | `Cefixime Tablets 200mg` | `Cefixime Tablets 250mg` | enlarged re-read, second read |
| test_031 | bad | row 2, batch number | `4528S` | `DXS20173` | enlarged re-read, second read |
| test_031 | bad | row 3, batch number | `0597Z` | `DXS20174` | enlarged re-read, second read |
| test_031 | bad | row 3, rate | `304.60` | `364.60` | maths |
| test_031 | bad | row 3, amount | `3655.20` | `3656.20` | maths |
| test_031 | bad | row 4, batch number | `N46B931` | `DXS20175` | enlarged re-read, second read |
| test_031 | bad | row 5, medicine name | `Thyronorm 50mcg` | `Thyroxine 50mcg` | **nothing** |
| test_031 | bad | row 5, batch number | `728852` | `72860` | second read |
| test_031 | bad | row 6, medicine name | `Telmisartan Tablets IP 40 MG` | `Telmisartan Tablets 80/40 MG` | enlarged re-read, second read |
| test_031 | bad | row 6, batch number | `493TTF001` | `DXS20176` | enlarged re-read, second read |
| test_031 | bad | row 7, batch number | `RQ7213` | `DXS20177` | enlarged re-read, second read |
| test_031 | bad | bill number | `E287/031` | `E287/051` | **nothing** |
| test_031 | bad | bill date | `13/12/2026` | `13/12/2025` | second read |
| test_032 | bad | row 3, batch number | `PAK825` | `PAH826` | **nothing** |
| test_032 | bad | row 5, batch number | `1278O` | `12780` | **nothing** |
| test_032 | bad | row 5, rate | `211.67` | `611.87` | maths, second read |
| test_032 | bad | row 6, expiry | `Oct-27` | `Oct-28` | second read |
| test_032 | bad | row 6, quantity | `10` | `30+1` | maths, second read |
| test_032 | bad | row 7, medicine name | `Pantoprazole Tablets 40mg` | row skipped | second read |
| test_032 | bad | row 7, batch number | `GVP40V09` | row skipped | second read |
| test_032 | bad | row 7, expiry | `Jul-28` | row skipped | second read |
| test_032 | bad | row 7, quantity | `30+1` | row skipped | second read |
| test_032 | bad | row 7, rate | `293.85` | row skipped | second read |
| test_032 | bad | row 7, amount | `8815.50` | row skipped | second read |
| test_032 | bad | row 8, medicine name | `Insulin Glargine 100IU` | `Insulin Glargine 100U` | **nothing** |
| test_032 | bad | row 8, batch number | `LP-51789` | `GVP40V09` | second read |
| test_032 | bad | row 8, quantity | `50+2` | `30+1` | maths, second read |
| test_032 | bad | row 8, rate | `128.54` | `193.85` | maths, second read |
| test_032 | bad | row 8, amount | `6427.00` | `5813.50` | maths, second read |
| test_032 | bad | row 9, batch number | `6783N` | `LF-61789` | second read |
| test_032 | bad | row 9, rate | `199.73` | `138.54` | maths, second read |
| test_032 | bad | row 9, amount | `3994.60` | `6627.00` | maths, second read |
| test_032 | bad | row 10, batch number | `5165D` | `6783N` | second read |
| test_032 | bad | row 10, rate | `253.65` | `199.73` | maths, second read |
| test_032 | bad | row 10, amount | `2536.50` | `3994.60` | maths, second read |
| test_032 | bad | row 11, expiry | `Nov-29` | blank | blank |
| test_032 | bad | row 11, quantity | `25` | blank | blank |
| test_032 | bad | row 11, rate | `207.22` | `207.20` | blank, second read |
| test_033 | bad | row 2, medicine name | `TELMISARTAN TAB I.P. 40 MG.` | `TELMISARTAN TAB LP. 40 MG.` | enlarged re-read, second read |
| test_033 | bad | row 5, batch number | `5117T` | `S117T` | enlarged re-read, second read |
| test_033 | bad | row 6, batch number | `1196I` | `11961` | enlarged re-read |
| test_034 | bad | row 1, rate | `41.22` | `50.60` | maths |
| test_034 | bad | row 2, batch number | `AAO7502` | `AA07502` | list or name |
| test_034 | bad | row 2, rate | `356.14` | `492.72` | maths |
| test_034 | bad | row 3, rate | `200.49` | `281.43` | maths |
| test_034 | bad | row 4, rate | `176.07` | `223.86` | maths |
| test_034 | bad | row 5, rate | `31.26` | `42.05` | maths |
| test_034 | bad | row 6, rate | `146.00` | `200.88` | maths |
| test_034 | bad | row 7, rate | `65.62` | `81.54` | maths |
| test_034 | bad | row 8, rate | `246.56` | `333.04` | maths |
| test_034 | bad | row 9, rate | `104.93` | `141.85` | maths |
| test_034 | bad | row 10, rate | `172.37` | `253.68` | maths, second read |
| test_034 | bad | row 11, rate | `386.87` | `542.98` | maths |
| test_034 | bad | row 12, rate | `382.35` | `565.89` | maths |
| test_035 | bad | row 1, batch number | `BGL260620` | `BOL260620` | enlarged re-read, list or name, second read |
| test_035 | bad | row 2, medicine name | `Hydroxyzine Tablets 25mg` | `Hydroxyline Tablets 25mg` | enlarged re-read, list or name, second read |
| test_035 | bad | row 2, batch number | `1152E` | `1132E` | enlarged re-read, second read |
| test_035 | bad | row 2, rate | `382.57` | `382.37` | maths, second read |
| test_035 | bad | row 4, batch number | `AI-40154` | `AF-40154` | enlarged re-read, second read |
| test_035 | bad | row 4, rate | `169.15` | `160.15` | maths, second read |
| test_035 | bad | row 4, amount | `5074.50` | `3074.50` | maths, second read |
| test_035 | bad | row 5, medicine name | `Becosules Capsules` | `Beccosules Capsules` | enlarged re-read, second read |
| test_035 | bad | row 5, batch number | `Z80484` | `Z80A84` | enlarged re-read, second read |
| test_035 | bad | row 6, rate | `216.46` | `216.40` | maths, second read |
| test_035 | bad | row 7, expiry | `Nov-28` | `Nov-26` | maths, second read |
| test_035 | bad | row 8, batch number | `TH4929` | `TH4029` | enlarged re-read, second read |
| test_035 | bad | row 8, quantity | `5` | `3` | maths, second read |
| test_036 | bad | row 1, batch number | `SDZ54K25` | `SD254K25` | **nothing** |
| test_036 | bad | row 2, medicine name | `Levosalbutamol, Ambroxol Hcl & Guaiphenesin Syrup` | `Levosulbutamol, Adefroxil Hcl & Guaifenesin Syrup` | enlarged re-read, list or name, second read |
| test_036 | bad | row 3, batch number | `OT-66327` | `01-66327` | enlarged re-read, second read |
| test_036 | bad | row 3, quantity | `10` | `18` | maths |
| test_036 | bad | row 3, amount | `1569.20` | `1509.20` | maths, second read |
| test_036 | bad | row 4, batch number | `3028Z` | `10/87` | enlarged re-read, second read |
| test_036 | bad | row 4, expiry | `08/29` | `05/29` | second read |
| test_036 | bad | row 5, expiry | `12/27` | `05/29` | enlarged re-read, second read |
| test_036 | bad | row 6, expiry | `05/28` | `05/29` | enlarged re-read, second read |
| test_036 | bad | row 6, rate | `265.40` | `65.45` | maths, second read |
| test_036 | bad | row 6, amount | `5308.00` | `1308.00` | maths, second read |
| test_036 | bad | row 7, batch number | `LMT240917` | `LMT240817` | enlarged re-read, list or name |
| test_036 | bad | row 8, medicine name | `Amoxycillin & Potassium Clavulanate Tablets IP` | `Amoxicillin & Potassium Clavulanate Tablets IP` | second read |
| test_036 | bad | row 8, rate | `158.92` | `158.97` | second read |
| test_036 | bad | row 8, amount | `794.60` | `794.85` | second read |

## Every value the 4-bit model got wrong
| Page | Kind | Value | Printed | 4-bit read | Raised by |
|---|---|---|---|---|---|
| test_001 | fair | row 7, batch number | `X37I139` | `X371139` | enlarged re-read |
| test_002 | fair | row 2, batch number | `ZXO23729` | `ZX023729` | **nothing** |
| test_002 | fair | row 4, batch number | `LXZ19O32` | `LXZ19032` | **nothing** |
| test_003 | fair | row 1, batch number | `U34705` | `ABC` | **nothing** |
| test_003 | fair | row 2, batch number | `G48312` | `ABC` | **nothing** |
| test_003 | fair | row 3, batch number | `T250024` | `SMP` | **nothing** |
| test_003 | fair | row 4, batch number | `4616Z` | `SMP` | **nothing** |
| test_003 | fair | row 5, batch number | `028485` | `XYZ` | **nothing** |
| test_003 | fair | row 6, batch number | `063973` | `XYZ` | **nothing** |
| test_004 | fair | row 9, batch number | `M47O602` | `M470602` | **nothing** |
| test_005 | fair | row 6, medicine name | `Sorbitol 70% IP (Non Crysallizing)` | `Sorbitol 70% IP (Non Crystallizing)` | **nothing** |
| test_007 | poor | row 6, batch number | `R53O154` | `R530154` | **nothing** |
| test_008 | poor | row 3, batch number | `DBL54O31` | `DBL54031` | enlarged re-read |
| test_008 | poor | row 8, medicine name | `Piperacillin & Tazobactam Inj I.P -4.5gm` | `Piperacillin & Tazobactam Inj 1.P -4.3gm` | enlarged re-read |
| test_009 | poor | distributor | `PLACEHOLDER DRUG LINES` | `Sample Hospital Store` | **nothing** |
| test_010 | poor | row 4, batch number | `B2508249B` | `B25082498` | enlarged re-read, list or name |
| test_010 | poor | row 7, batch number | `KI5846` | `K15846` | **nothing** |
| test_011 | poor | row 4, medicine name | `Hydroxyzine Tablets 25mg` | `Hydroxyazine Tablets 25mg` | enlarged re-read, list or name |
| test_011 | poor | row 6, batch number | `BKT39A83` | `BKT39AB3` | enlarged re-read |
| test_011 | poor | distributor | `PLACEHOLDER DRUG LINES` | `Sample Hospital Store` | **nothing** |
| test_012 | poor | row 2, batch number | `L50S938` | `L505938` | **nothing** |
| test_012 | poor | row 2, amount | `5465.00` | `5465.80` | maths |
| test_012 | poor | row 6, batch number | `IFIS25025` | `IF1526025` | enlarged re-read |
| test_013 | bad | row 1, medicine name | `Cefixime Dispersible Tablets I.P.` | `Cefoxime Dispersible Tablets IP` | enlarged re-read, list or name |
| test_013 | bad | row 1, batch number | `PYITL003` | `PYTL003` | enlarged re-read, list or name |
| test_013 | bad | row 1, quantity | `50` | `56` | maths |
| test_013 | bad | row 1, rate | `186.08` | `229.15` | maths |
| test_013 | bad | row 2, batch number | `HLI511G` | `HL511G` | enlarged re-read, list or name |
| test_013 | bad | row 2, rate | `301.33` | `379.15` | maths |
| test_013 | bad | row 3, batch number | `Z56874` | `256874` | **nothing** |
| test_013 | bad | row 3, rate | `295.24` | `420.86` | maths |
| test_013 | bad | row 4, rate | `268.96` | `401.47` | maths |
| test_013 | bad | row 5, batch number | `ODD68M95` | `OD/68M96` | enlarged re-read |
| test_013 | bad | row 5, rate | `220.55` | `316.73` | maths |
| test_013 | bad | row 6, quantity | `30` | `5` | maths |
| test_013 | bad | row 6, rate | `18.60` | `23.15` | maths |
| test_013 | bad | row 7, rate | `165.81` | `222.34` | maths |
| test_013 | bad | row 8, medicine name | `Becosules Capsules` | `Beclomethasone Capsules` | enlarged re-read |
| test_013 | bad | row 9, rate | `189.44` | `279.19` | maths |
| test_013 | bad | row 10, rate | `136.68` | `174.75` | maths |
| test_014 | bad | row 1, batch number | `PW9876` | `P9876` | enlarged re-read |
| test_014 | bad | row 2, batch number | `26243` | `76243` | enlarged re-read |
| test_014 | bad | row 4, batch number | `JXJ67Z70` | `JKJ67E70` | enlarged re-read |
| test_014 | bad | row 6, batch number | `R66T703` | `P66703` | enlarged re-read |
| test_014 | bad | row 6, expiry | `Jun-29` | `Jun-28` | **nothing** |
| test_014 | bad | row 6, rate | `202.79` | `202.19` | maths |
| test_014 | bad | row 7, batch number | `KGR03238` | `WCR1129` | enlarged re-read |
| test_014 | bad | row 8, batch number | `JSX76P38` | `JXJ76P38` | enlarged re-read |
| test_014 | bad | row 9, medicine name | `Furosemide Tablets 40mg` | `Purosemide Tablets 40mg` | enlarged re-read |
| test_014 | bad | row 9, batch number | `RPZ09K90` | `RP600K30` | enlarged re-read |
| test_015 | bad | row 1, batch number | `028087` | `XYZ` | **nothing** |
| test_015 | bad | row 1, expiry | `11/2028` | `11/2026` | maths |
| test_015 | bad | row 2, batch number | `499686` | `SMP` | **nothing** |
| test_015 | bad | row 3, batch number | `RW7430` | `XYZ` | **nothing** |
| test_015 | bad | row 3, rate | `61.52` | `61.92` | maths |
| test_015 | bad | row 4, batch number | `4EC038092` | `XYZ` | **nothing** |
| test_015 | bad | row 5, batch number | `E28L113` | `XYZ` | **nothing** |
| test_015 | bad | row 6, batch number | `W47781` | `ABC` | **nothing** |
| test_015 | bad | row 7, batch number | `8790U` | `XYZ` | **nothing** |
| test_015 | bad | row 8, batch number | `2383W` | `SMP` | **nothing** |
| test_016 | bad | row 1, rate | `173.51` | `218.68` | maths |
| test_016 | bad | row 2, rate | `98.00` | `142.48` | maths |
| test_016 | bad | row 3, rate | `182.88` | `256.49` | maths |
| test_016 | bad | row 3, amount | `2084.83` | `3084.83` | maths |
| test_016 | bad | row 4, rate | `361.43` | `494.26` | maths |
| test_016 | bad | row 4, amount | `10842.90` | `14842.90` | maths |
| test_016 | bad | row 5, batch number | `M70J361` | `M701361` | enlarged re-read |
| test_016 | bad | row 5, rate | `156.87` | `213.35` | maths |
| test_016 | bad | row 5, amount | `2980.53` | `4266.70` | maths |
| test_016 | bad | row 6, batch number | `HU-72791` | `HU-7291` | enlarged re-read |
| test_016 | bad | row 6, rate | `127.90` | `159.58` | maths |
| test_016 | bad | row 6, amount | `1534.80` | `1903.46` | maths |
| test_016 | bad | row 7, rate | `244.44` | `358.16` | maths |
| test_016 | bad | row 7, amount | `6599.88` | `10749.60` | maths |
| test_016 | bad | row 8, rate | `313.13` | `425.35` | maths |
| test_016 | bad | row 8, amount | `14873.68` | `21367.50` | maths |
| test_016 | bad | row 9, rate | `215.57` | `283.46` | **nothing** |
| test_016 | bad | row 9, amount | `9700.65` | `14173.00` | **nothing** |
| test_016 | bad | row 10, rate | `280.80` | `376.49` | **nothing** |
| test_016 | bad | row 10, amount | `5054.40` | `7529.80` | **nothing** |
| test_016 | bad | row 11, medicine name | `Phenytoin Sodium Tablets I.P 100 mg` | `Phenytoin Sodium Tablets IP 100 mg` | **nothing** |
| test_016 | bad | row 11, rate | `291.71` | `422.94` | maths |
| test_016 | bad | row 11, amount | `3500.52` | `5069.28` | maths |
| test_017 | bad | row 3, medicine name | `Azithromycin Tablets 500mg` | `Arithromycin Tablets 500mg` | enlarged re-read, list or name |
| test_017 | bad | row 3, batch number | `PME56E15` | `PME50E45` | enlarged re-read |
| test_017 | bad | row 3, rate | `315.98` | `345.98` | maths |
| test_017 | bad | row 4, batch number | `CFI49M82` | `CFL49M82` | **nothing** |
| test_017 | bad | row 5, medicine name | `Rabeprazole Tablets 20mg` | `Rabeprazole Tablets 40mg` | enlarged re-read |
| test_017 | bad | row 5, batch number | `845440` | `845449` | enlarged re-read |
| test_017 | bad | row 5, rate | `389.07` | `369.07` | **nothing** |
| test_017 | bad | row 5, amount | `19453.50` | `18453.50` | **nothing** |
| test_017 | bad | row 6, rate | `323.35` | `3+3.33` | maths |
| test_017 | bad | row 7, medicine name | `3% Sodium Chloride Injection USP` | `5% Sodium Chloride Injection USP` | enlarged re-read |
| test_017 | bad | row 7, quantity | `50` | `30` | maths |
| test_017 | bad | row 8, batch number | `VSX59D14` | `VX59D14` | enlarged re-read |
| test_017 | bad | bill number | `E350/017` | `E350/037` | **nothing** |
| test_018 | bad | row 1, batch number | `WW8151` | `WMB15` | enlarged re-read |
| test_018 | bad | row 2, medicine name | `Insulin Glargine 100IU` | `Insulin Glargine 100U` | enlarged re-read |
| test_018 | bad | row 2, batch number | `OK-61807` | `OK-61887` | **nothing** |
| test_018 | bad | row 7, rate | `377.77` | `377.27` | maths |
| test_018 | bad | row 9, medicine name | `Electral Powder 21.8g` | `Electrol Powder 21.8g` | enlarged re-read |
| test_018 | bad | row 9, rate | `388.98` | `368.98` | **nothing** |
| test_018 | bad | row 9, amount | `7779.60` | `7379.60` | **nothing** |
| test_020 | fair | row 2, batch number | `FTH67I22` | `FTH67122` | **nothing** |
| test_021 | fair | row 1, batch number | `S74N521` | `ABC` | **nothing** |
| test_021 | fair | row 2, batch number | `4016S` | `SMP` | **nothing** |
| test_021 | fair | row 3, batch number | `393232` | `XYZ` | **nothing** |
| test_021 | fair | row 4, batch number | `GFM19491` | `ABC` | **nothing** |
| test_021 | fair | row 5, batch number | `SGYT134` | `SMP` | **nothing** |
| test_021 | fair | row 6, batch number | `GZP54P71` | `XYZ` | enlarged re-read |
| test_021 | fair | row 7, batch number | `MP-19100` | `SMP` | enlarged re-read |
| test_021 | fair | row 8, batch number | `5848G` | `XYZ` | enlarged re-read |
| test_021 | fair | row 9, batch number | `V97W056` | `SMP` | enlarged re-read |
| test_022 | fair | distributor | `PLACEHOLDER DRUG LINES` | `Sample Hospital Store` | **nothing** |
| test_023 | fair | row 3, medicine name | `Ascoril LS Syrup` | `Ascort LS Syrup` | enlarged re-read |
| test_023 | fair | row 3, batch number | `FGT25L58` | `FGT25LS8` | enlarged re-read |
| test_025 | poor | row 3, batch number | `H66O125` | `H660125` | **nothing** |
| test_025 | poor | row 5, medicine name | `Pantoprazole Mouth Dissolving Tablets 20 mg` | `Paracetamol Mouth Dissolving Tablets 20 mg` | enlarged re-read |
| test_025 | poor | row 6, medicine name | `Amlodipine Tablets 5mg` | `Amiodipine Tablets 5mg` | enlarged re-read, list or name |
| test_025 | poor | row 6, quantity | `50` | `60` | maths |
| test_025 | poor | row 7, medicine name | `Dolo 650 Tab` | `Dolo.650 Tab` | enlarged re-read |
| test_026 | poor | row 3, batch number | `QPD35979` | `QFD35979` | **nothing** |
| test_026 | poor | row 4, batch number | `QOA12Z29` | `QOA12229` | **nothing** |
| test_027 | poor | row 8, medicine name | `Levosalbutamol, Guaiphenesin & Ambroxol Hcl Syrup` | `Levosulbutamol, Guaphenesis & Ambroxol Hcl Syrup` | enlarged re-read, list or name |
| test_028 | poor | row 7, batch number | `ATI72466` | `AT172466` | **nothing** |
| test_029 | poor | row 5, medicine name | `Nitrazepam Tablets I.P. 10 mg. (Nitravet-10)` | `Nitrazepam Tablets I.P. 40 mg. (Nitravel-10)` | enlarged re-read |
| test_030 | poor | row 1, rate | `61.78` | `77.37` | maths |
| test_030 | poor | row 2, rate | `21.86` | `32.40` | maths |
| test_030 | poor | row 3, batch number | `0794S` | `07945` | enlarged re-read |
| test_030 | poor | row 3, rate | `301.39` | `450.87` | maths |
| test_030 | poor | row 4, batch number | `V68U058` | `V68U858` | **nothing** |
| test_030 | poor | row 4, rate | `30.92` | `46.84` | maths |
| test_030 | poor | row 5, rate | `77.65` | `103.01` | maths |
| test_030 | poor | row 6, rate | `266.61` | `375.37` | maths |
| test_030 | poor | row 7, rate | `175.84` | `260.31` | maths |
| test_030 | poor | bill number | `E952/030` | `E952/038` | **nothing** |
| test_031 | bad | row 1, batch number | `IXS25W72` | `DS2/112` | enlarged re-read |
| test_031 | bad | row 1, expiry | `10/28` | `04/28` | enlarged re-read |
| test_031 | bad | row 1, quantity | `100` | `10` | maths |
| test_031 | bad | row 1, rate | `356.16` | `264.00` | maths |
| test_031 | bad | row 1, amount | `35616.00` | `2660.00` | maths |
| test_031 | bad | row 2, medicine name | `Cefixime Tablets 200mg` | `Cefixime Tablets 250mg` | enlarged re-read |
| test_031 | bad | row 2, batch number | `4528S` | `DS2/112` | enlarged re-read |
| test_031 | bad | row 2, expiry | `04/29` | `04/28` | enlarged re-read |
| test_031 | bad | row 3, batch number | `0597Z` | `DS2/112` | enlarged re-read |
| test_031 | bad | row 3, rate | `304.60` | `364.00` | **nothing** |
| test_031 | bad | row 3, amount | `3655.20` | `4368.00` | **nothing** |
| test_031 | bad | row 4, batch number | `N46B931` | `DS2/112` | enlarged re-read |
| test_031 | bad | row 4, rate | `321.67` | `321.00` | **nothing** |
| test_031 | bad | row 4, amount | `9650.10` | `9630.00` | **nothing** |
| test_031 | bad | row 5, medicine name | `Thyronorm 50mcg` | `Thyroxorm 50mcg` | **nothing** |
| test_031 | bad | row 5, batch number | `728852` | `72600` | **nothing** |
| test_031 | bad | row 5, expiry | `09/28` | `04/28` | **nothing** |
| test_031 | bad | row 5, rate | `10.52` | `10.50` | **nothing** |
| test_031 | bad | row 5, amount | `315.60` | `315.00` | **nothing** |
| test_031 | bad | row 6, medicine name | `Telmisartan Tablets IP 40 MG` | `Telmisartan Tablets 80mg` | enlarged re-read |
| test_031 | bad | row 6, batch number | `493TTF001` | `DS2/112` | enlarged re-read |
| test_031 | bad | row 7, batch number | `RQ7213` | `DS2/112` | enlarged re-read |
| test_031 | bad | row 7, rate | `328.02` | `328.00` | **nothing** |
| test_031 | bad | row 7, amount | `1640.10` | `1640.00` | **nothing** |
| test_031 | bad | bill number | `E287/031` | `E287/051` | **nothing** |
| test_032 | bad | row 3, batch number | `PAK825` | `PAH826` | **nothing** |
| test_032 | bad | row 5, batch number | `1278O` | `12780` | **nothing** |
| test_032 | bad | row 5, rate | `211.67` | `611.67` | maths |
| test_032 | bad | row 6, expiry | `Oct-27` | `Oct-28` | **nothing** |
| test_032 | bad | row 6, quantity | `10` | `30+1` | maths |
| test_032 | bad | row 7, medicine name | `Pantoprazole Tablets 40mg` | row skipped | **nothing** |
| test_032 | bad | row 7, batch number | `GVP40V09` | row skipped | **nothing** |
| test_032 | bad | row 7, expiry | `Jul-28` | row skipped | **nothing** |
| test_032 | bad | row 7, quantity | `30+1` | row skipped | **nothing** |
| test_032 | bad | row 7, rate | `293.85` | row skipped | **nothing** |
| test_032 | bad | row 7, amount | `8815.50` | row skipped | **nothing** |
| test_032 | bad | row 8, medicine name | `Insulin Glargine 100IU` | `Insulin Glargine 100U` | **nothing** |
| test_032 | bad | row 8, batch number | `LP-51789` | `GVP40V09` | **nothing** |
| test_032 | bad | row 8, quantity | `50+2` | `30+1` | maths |
| test_032 | bad | row 8, rate | `128.54` | `103.85` | maths |
| test_032 | bad | row 8, amount | `6427.00` | `8813.50` | maths |
| test_032 | bad | row 9, batch number | `6783N` | `LP-61789` | **nothing** |
| test_032 | bad | row 9, rate | `199.73` | `118.54` | maths |
| test_032 | bad | row 9, amount | `3994.60` | `6427.00` | maths |
| test_032 | bad | row 10, batch number | `5165D` | `6783N` | **nothing** |
| test_032 | bad | row 10, rate | `253.65` | `199.73` | maths |
| test_032 | bad | row 10, amount | `2536.50` | `3994.60` | maths |
| test_032 | bad | row 11, medicine name | `Furosemide Tablets 40mg` | `Pirosemide Tablets 40mg` | **nothing** |
| test_032 | bad | row 11, batch number | `C31131` | `5165D` | **nothing** |
| test_032 | bad | row 11, rate | `207.22` | `207.20` | maths |
| test_033 | bad | row 5, batch number | `5117T` | `S117T` | enlarged re-read |
| test_033 | bad | row 6, batch number | `1196I` | `11961` | enlarged re-read |
| test_034 | bad | row 1, rate | `41.22` | `50.60` | maths |
| test_034 | bad | row 2, batch number | `AAO7502` | `AA07502` | list or name |
| test_034 | bad | row 2, rate | `356.14` | `492.72` | maths |
| test_034 | bad | row 3, rate | `200.49` | `281.43` | maths |
| test_034 | bad | row 4, rate | `176.07` | `223.86` | maths |
| test_034 | bad | row 5, rate | `31.26` | `42.05` | maths |
| test_034 | bad | row 6, rate | `146.00` | `200.88` | maths |
| test_034 | bad | row 6, amount | `7300.00` | `10040.00` | maths |
| test_034 | bad | row 7, rate | `65.62` | `81.54` | maths |
| test_034 | bad | row 9, expiry | `02/27` | `10/29` | enlarged re-read |
| test_034 | bad | row 9, rate | `104.93` | `141.85` | maths |
| test_034 | bad | row 10, expiry | `10/29` | `06/27` | enlarged re-read |
| test_034 | bad | row 10, rate | `172.37` | `253.68` | maths |
| test_034 | bad | row 11, expiry | `06/27` | `02/28` | enlarged re-read |
| test_034 | bad | row 11, rate | `386.87` | `542.98` | maths |
| test_034 | bad | row 12, rate | `382.35` | `565.89` | maths |
| test_035 | bad | row 1, batch number | `BGL260620` | `BOL260620` | enlarged re-read, list or name |
| test_035 | bad | row 2, medicine name | `Hydroxyzine Tablets 25mg` | `Hydroxyline Tablets 25mg` | enlarged re-read, list or name |
| test_035 | bad | row 2, batch number | `1152E` | `1132E` | enlarged re-read |
| test_035 | bad | row 2, rate | `382.57` | `382.37` | maths |
| test_035 | bad | row 2, amount | `7651.40` | `7641.40` | maths |
| test_035 | bad | row 4, batch number | `AI-40154` | `AF-40154` | enlarged re-read |
| test_035 | bad | row 4, rate | `169.15` | `160.15` | maths |
| test_035 | bad | row 4, amount | `5074.50` | `3074.50` | maths |
| test_035 | bad | row 5, batch number | `Z80484` | `Z80A84` | enlarged re-read |
| test_035 | bad | row 6, rate | `216.46` | `216.40` | maths |
| test_035 | bad | row 7, expiry | `Nov-28` | `Nov-26` | maths |
| test_035 | bad | row 8, batch number | `TH4929` | `TH4029` | enlarged re-read |
| test_035 | bad | row 8, quantity | `5` | `3` | maths |
| test_036 | bad | row 1, batch number | `SDZ54K25` | `5D254K25` | enlarged re-read |
| test_036 | bad | row 2, medicine name | `Levosalbutamol, Ambroxol Hcl & Guaiphenesin Syrup` | `Levosulbutamol, Amlodipine Hcl & Guaifenesin Syrup` | enlarged re-read, list or name |
| test_036 | bad | row 3, batch number | `OT-66327` | `01-66327` | enlarged re-read |
| test_036 | bad | row 3, quantity | `10` | `18` | maths |
| test_036 | bad | row 3, amount | `1569.20` | `1509.20` | maths |
| test_036 | bad | row 4, batch number | `3028Z` | `10/87` | enlarged re-read |
| test_036 | bad | row 4, expiry | `08/29` | `05/29` | **nothing** |
| test_036 | bad | row 5, expiry | `12/27` | `10/29` | enlarged re-read |
| test_036 | bad | row 6, rate | `265.40` | `65.45` | maths |
| test_036 | bad | row 6, amount | `5308.00` | `1308.00` | maths |
| test_036 | bad | row 7, batch number | `LMT240917` | `LMT240817` | enlarged re-read, list or name |
| test_036 | bad | row 8, medicine name | `Amoxycillin & Potassium Clavulanate Tablets IP` | `Amoxicillin & Pneumococcal Clavulanate Tablets IP` | enlarged re-read |
| test_036 | bad | row 8, rate | `158.92` | `158.97` | maths |
| test_036 | bad | distributor | `PLACEHOLDER DRUG LINES` | `Sample Hospital Store` | **nothing** |

## Every receipt value that did not match
| Receipt | Value | Answer key | Patram read |
|---|---|---|---|
| cord_test_004 | name | `ICE BLACKCOFFE` | `ICE BLACKCOFFEE` |
| cord_test_006 | name | `CHOCO CUS ARD PASTRY` | `CHOCO CUSTARD PASTRY` |
| cord_test_008 | name | `[REG] BLACK SAKURA` | `1 [REG] BLACK SAKURA` |
| cord_test_013 | name | `BASO KUAH` | `BASO KUH` |
| cord_test_013 | total | `51.300` | `52.000` |
| cord_test_014 | name | `RedVelvet Cheese Slc` | `RedVelvet Cheese S1c` |
| cord_test_016 | name | `[LG] BLACK SAKURA` | `BLACK SAKURA` |
| cord_test_016 | name | `IVINERAL WATER (bundling) 5k` | `MINERAL WATER (bundling) 5k` |
| cord_test_017 | name | `Plastik Putih Take Away` | `Plastik Putih` |
| cord_test_018 | name | `Propolis Cair` | `Propolis Cair 1` |
| cord_test_022 | name | `[MD] SOFT STEAMED CHEESEC` | `2 [MD] SOFT STEAMED CHEESEC` |
| cord_test_022 | name | `[MD] SOFT STEAMED CHOCOCA` | `2 [MD] SOFT STEAMED CHOCOCA` |
| cord_test_024 | name | `6002-Plastic Bag Medium` | `4002-Plastic Bag Medium` |
| cord_test_026 | name | `Nasi Cap Cay Porsi B esar` | `Cap Cay Nasi Cap Cay Porsi B esar` |
| cord_test_026 | name | `Teh Tawar` | `Minuman Teh Tawar` |
| cord_test_026 | name | `Fu Yung Hai` | `Lain-lain Fu Yung Hai` |
| cord_test_030 | name | `Kupon 3` | blank |
| cord_test_030 | price | `28,636` | blank |
| cord_test_030 | total | `31,500` | blank |
| cord_test_038 | name | `DF Fish Fillet Garlc` | `DF Fish Fillet Garlic` |
| cord_test_039 | name | `LUNCH BOX 3P SET W/RED BAG & SP00 N.` | `HPL754DR LUNCH BOX 3P SET W/RED BAG & SPOON` |
| cord_test_039 | name | `RICE CASE 7L W/CUP` | `HPL500 RICE CASE 7L W/CUP` |
| cord_test_039 | name | `LUNCH BOX 3P SET W/BLACK BAG & SP OON` | `HPL754DB LUNCH BOX 3P SET W/BLACK BAG & SPOON` |
| cord_test_040 | price | `54,000` | `27,000` |
| cord_test_040 | name | `Bakery Aneka Sisir Banana,Pizza,yoko,Mar mer,Daging,abon,keju,cokelat,dll` | `Bakery Aneka Sisir banana,Pizza,yoko,Harmer,Daging,abon,keju,cokelat,dl` |
| cord_test_040 | price | `14,000` | `7,000` |
| cord_test_041 | name | `Hot Chocolate Marshmallo` | `Hot Chocolate Marshmallow` |
| cord_test_041 | name | `Chicken Cesar Salad` | `Chicken Caesar Salad` |
| cord_test_042 | name | `Chicken HCC. 1Pcs` | `Chicken HCC, 1Pcs` |
| cord_test_049 | name | `Ptgs Eggtart` | `1 Ptg's Eggart` |
| cord_test_049 | name | `Choco Melt` | `1 Choco Melt` |
