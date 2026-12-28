# Second test: do the fixes hold?

The first test ([RESULTS.md](RESULTS.md)) found two faults in the app, and both were fixed:
1. **Maker codes.** Patram gave the maker's code as the batch number. The app now asks about any batch number that has no digit in it.
2. **No second look.** On one page the rows could not be found and enlarged, and the app did not say so. It now asks the person to compare every batch number on such a page.

Pages that have been seen cannot prove a fix, so these are new: 36 pages, 320 medicine rows, 2,064 printed values, 49 failed batches, in six new layouts with other medicines, drawn by `eval/second_pages.py`.
Three layouts have a maker column, against one in the first test, and two of the ten maker codes contain a digit, which the new check cannot notice.
Rules and pages were fingerprinted at 2026-12-28T14:06:07+05:30, before any page was read. Changed since then: `app/lists.py`, `app/reader.py`, `eval/after.py`, `eval/second_test.py`.
Read once with `bharatgenai/Patram1.5-7B` in 4-bit (NF4) on one Tesla T4. The full weights were not run on these pages.

| Way of checking | Wrong values accepted | 95% interval | of which batch numbers | Values sent to a person | Questions on right values | Failed batches missed | 95% interval | Good batches stopped |
|---|---|---|---|---|---|---|---|---|
| Patram alone | 156 of 2064 (7.6%) | 4.0% to 12.4% | 63 | 5 of 2064 (0.2%) | 0 | 9 of 49 | 7.8% to 31.2% | 0 of 271 |
| The app as first tested | 32 of 2064 (1.6%) | 0.9% to 2.4% | 17 | 315 of 2064 (15.3%) | 186 | 1 of 49 | 0.0% to 6.5% | 0 of 271 |
| **The app now, with both fixes** | 30 of 2064 (1.5%) | 0.8% to 2.3% | 15 | 325 of 2064 (15.7%) | 194 | 1 of 49 | 0.0% to 6.5% | 0 of 271 |

0.1 points fewer wrong values accepted than before the fixes, 95% interval 0.0 to 0.3.
Pages where the rows could not be found: test2_009. Time for the app's read and enlarged look: 63 s a page, $6.11 per 1,000 pages at $0.35 per T4 hour.

## What this shows, written after the pages were read
- **The app holds up on new pages.** Of 2,064 values, Patram alone got 156 wrong with nobody asked (7.6%) and missed 9 of 49 failed batches. With the app that was 30 (1.5%) and 1. No good batch was stopped. It asked a person about 15.7% of the values, and 194 of those 325 questions were about values that were right.
- **The "no second look" fix worked the one time it was needed.** On `test2_009` the rows could not be found. Two batch numbers there were wrong, and only the new question caught them. It cost 8 needless questions.
- **The maker code fix is still unproven.** 18 of these 36 pages have a maker column, and Patram did not once give the maker's code as the batch number, so the new check never fired. It also asked nothing needlessly. We cannot say from this test that it works.
- **The one missed batch** was read as `14020115` in both looks. The paper says `24020111`. When Patram makes the same mistake twice, nothing here notices.
- **Bad photos are the problem.** 21 of the 30 mistakes nobody was asked about are on the 12 bad pages, and only 2 are on the 12 fair ones. Half of the 30 are batch numbers, mostly look-alikes such as O for 0.
- **A third fault, fixed after this test.** Every wrong distributor name in both tests was the buyer's name, and nobody was asked. The register now asks once about each distributor it has never bought from (`app/store.py`). That is not in these tables, and it is not tested on new pages.
- These pages were easier for Patram than those of the first test, so the two tables should not be read as an improvement from one to the other.
- **What changed after the freeze.** `app/lists.py` and `app/reader.py` changed only for the public demo: where files are kept, and remembering an answer instead of working it out again. `eval/second_test.py` gained only the line that adds this section. `eval/after.py` now reads the columns Patram was not asked for from `eval/hidden.json`, because drawing them again needed the fonts of a Mac, and scoring stopped on other computers. The frozen version (commit `976cb73`) gives the same tables from the same replies.

## Failed batches the app still missed
| Page | Kind | Row | Printed | Patram read | What went wrong |
|---|---|---|---|---|---|
| test2_015 | bad | 1 | `24020111` | `14020115` | Batch number: other misread |

## How well Patram read these pages
| Value | 4-bit | fair pages | poor pages | bad pages |
|---|---|---|---|---|
| Medicine name | 293 of 320 (91.6%) | 102 of 107 (95.3%) | 108 of 112 (96.4%) | 83 of 101 (82.2%) |
| Batch number | 256 of 320 (80.0%) | 102 of 107 (95.3%) | 101 of 112 (90.2%) | 53 of 101 (52.5%) |
| Expiry | 306 of 320 (95.6%) | 107 of 107 (100.0%) | 112 of 112 (100.0%) | 87 of 101 (86.1%) |
| Quantity | 305 of 320 (95.3%) | 107 of 107 (100.0%) | 111 of 112 (99.1%) | 87 of 101 (86.1%) |
| Rate | 297 of 320 (92.8%) | 107 of 107 (100.0%) | 112 of 112 (100.0%) | 78 of 101 (77.2%) |
| Amount | 306 of 320 (95.6%) | 107 of 107 (100.0%) | 111 of 112 (99.1%) | 88 of 101 (87.1%) |
| Distributor | 34 of 36 (94.4%) | 12 of 12 (100.0%) | 11 of 12 (91.7%) | 11 of 12 (91.7%) |
| Bill number | 34 of 36 (94.4%) | 12 of 12 (100.0%) | 12 of 12 (100.0%) | 10 of 12 (83.3%) |
| Bill date | 36 of 36 (100.0%) | 12 of 12 (100.0%) | 12 of 12 (100.0%) | 12 of 12 (100.0%) |
| Bill total | 36 of 36 (100.0%) | 12 of 12 (100.0%) | 12 of 12 (100.0%) | 12 of 12 (100.0%) |

## What went wrong
| What went wrong | Values | Nobody asked, before the fixes | Nobody asked, now |
|---|---|---|---|
| Batch number: other misread | 45 | 7 | 6 |
| Quantity, rate or amount: misread | 40 | 8 | 8 |
| Medicine name: misread | 26 | 3 | 3 |
| Batch number: look-alikes only, such as O for 0 or I for 1 | 18 | 10 | 9 |
| Expiry: misread | 13 | 0 | 0 |
| Value from another row | 10 | 0 | 0 |
| Left blank | 4 | 0 | 0 |
| Bill details: misread | 4 | 4 | 4 |
| MRP taken as the rate | 1 | 0 | 0 |

## Every value Patram got wrong
| Page | Kind | Value | Printed | Patram read | Raised by |
|---|---|---|---|---|---|
| test2_001 | fair | row 5, batch number | `AKZ28O23` | `AKZ28023` | **nothing** |
| test2_003 | fair | row 5, batch number | `TSFDO897` | `TSFD0897` | list or name |
| test2_005 | fair | row 1, batch number | `8186O` | `81860` | **nothing** |
| test2_007 | poor | row 4, medicine name | `Pantoprazole Gastro-Resistant Tablets IP 40 mg` | `Panlopazole Gastro-Resistant Tablets IP 40mg` | enlarged re-read, list or name |
| test2_008 | poor | row 7, batch number | `YAY13S03` | `YAY13503` | enlarged re-read |
| test2_009 | poor | row 1, batch number | `Z25147` | `225147` | no second look |
| test2_009 | poor | row 9, batch number | `5773Q` | `8773Q` | no second look |
| test2_010 | poor | row 10, batch number | `FPX42T50` | `FPX42150` | enlarged re-read |
| test2_013 | bad | row 1, medicine name | `Torsemide Tablets 10mg` | `Torsamide Tablets 10mg` | enlarged re-read |
| test2_013 | bad | row 7, batch number | `FHZ06R05` | `FH206R05` | **nothing** |
| test2_013 | bad | row 8, batch number | `584903` | `584003` | enlarged re-read |
| test2_013 | bad | row 8, rate | `380.40` | `475.49` | maths |
| test2_013 | bad | row 12, batch number | `P90596` | `P90506` | enlarged re-read |
| test2_014 | bad | row 5, batch number | `YNI75179` | `YN175179` | enlarged re-read |
| test2_014 | bad | row 6, batch number | `BY9641` | `BV9641` | enlarged re-read |
| test2_014 | bad | row 8, batch number | `S29467` | `529467` | enlarged re-read |
| test2_015 | bad | row 1, medicine name | `Pomol-650 (Paracetamol Tablets I.P. 650mg)` | `Pamol-650 (Paracetamol Tablets) 1.9. 650mg` | enlarged re-read |
| test2_015 | bad | row 1, batch number | `24020111` | `14020115` | **nothing** |
| test2_015 | bad | row 1, expiry | `01/27` | `01/12` | enlarged re-read, maths |
| test2_015 | bad | row 1, quantity | `30` | `30 1X10` | maths |
| test2_015 | bad | row 1, rate | `101.52` | `101.92` | maths |
| test2_015 | bad | row 2, batch number | `132807` | `31551` | enlarged re-read |
| test2_015 | bad | row 2, expiry | `05/27` | `07/24` | enlarged re-read, maths |
| test2_015 | bad | row 2, quantity | `100` | `100 1X8` | maths |
| test2_015 | bad | row 2, rate | `110.12` | `327.35` | maths |
| test2_015 | bad | row 2, amount | `11012.00` | `32735.00` | maths |
| test2_015 | bad | row 3, batch number | `3155I` | `AHT1428` | enlarged re-read |
| test2_015 | bad | row 3, expiry | `07/27` | `03/24` | enlarged re-read, maths |
| test2_015 | bad | row 3, quantity | `25` | `25 1X8` | maths |
| test2_015 | bad | row 3, rate | `327.35` | `83.14` | maths |
| test2_015 | bad | row 3, amount | `8183.75` | `2078.50` | maths |
| test2_015 | bad | row 4, medicine name | `Paracetamol Phenylephrine HCl, Diphenh` | `Paracetamol Phenyphenazine Hcl. Diphen` | enlarged re-read |
| test2_015 | bad | row 4, batch number | `ANT1425` | `KPS98C11` | enlarged re-read |
| test2_015 | bad | row 4, expiry | `06/27` | `03/24` | enlarged re-read, maths |
| test2_015 | bad | row 4, quantity | `25` | `25 60ML` | maths |
| test2_015 | bad | row 4, rate | `83.14` | `78.18` | maths |
| test2_015 | bad | row 4, amount | `2078.50` | `3909.00` | maths |
| test2_015 | bad | row 5, medicine name | `Spironolactone Tablets 25mg` | `Spironeclorone Tablets 25mg` | enlarged re-read |
| test2_015 | bad | row 5, batch number | `KPB98C11` | `A9S43` | enlarged re-read |
| test2_015 | bad | row 5, expiry | `03/28` | `03/24` | enlarged re-read, maths |
| test2_015 | bad | row 5, quantity | `50` | `50 1X8` | maths |
| test2_015 | bad | row 5, rate | `78.18` | `271.68` | maths |
| test2_015 | bad | row 5, amount | `3909.00` | `6792.00` | maths |
| test2_015 | bad | row 6, batch number | `Q89543` | `UXD04239` | enlarged re-read |
| test2_015 | bad | row 6, expiry | `07/28` | `03/24` | enlarged re-read, maths |
| test2_015 | bad | row 6, quantity | `25` | `20 1X10` | maths |
| test2_015 | bad | row 6, rate | `271.68` | `298.94` | maths |
| test2_015 | bad | row 6, amount | `6792.00` | `7471.50` | maths |
| test2_015 | bad | row 7, batch number | `UXO40230` | blank | blank |
| test2_015 | bad | row 7, expiry | `03/28` | blank | blank |
| test2_015 | bad | row 7, quantity | `25` | `35 1X8` | blank, maths |
| test2_015 | bad | row 7, rate | `298.86` | blank | blank, maths |
| test2_015 | bad | row 7, amount | `7471.50` | blank | blank, maths |
| test2_015 | bad | bill number | `E944/015` | `R944/015` | **nothing** |
| test2_016 | bad | row 1, batch number | `B250895` | `B2G2/06` | enlarged re-read |
| test2_016 | bad | row 1, amount | `782.55` | `782.56` | maths |
| test2_016 | bad | row 2, medicine name | `Carvedilol Tablets 6.25mg` | `Carvedilol Tablets 0.25mg` | **nothing** |
| test2_016 | bad | row 2, batch number | `ZDT71624` | `Z07/1624` | enlarged re-read |
| test2_016 | bad | row 2, expiry | `Oct-28` | `Oct-26` | maths |
| test2_016 | bad | row 3, batch number | `WKP92718` | `W9P02/18` | enlarged re-read |
| test2_016 | bad | row 3, expiry | `Aug-28` | `Aug-26` | enlarged re-read, maths |
| test2_016 | bad | row 4, batch number | `T45T291` | `T45/291` | enlarged re-read |
| test2_016 | bad | row 4, expiry | `Feb-28` | `Feb-26` | maths |
| test2_016 | bad | row 4, quantity | `25` | `5` | maths |
| test2_016 | bad | row 4, rate | `88.23` | `88.28` | maths |
| test2_016 | bad | row 4, amount | `2095.46` | `2066.40` | maths |
| test2_016 | bad | row 5, batch number | `AE-92452` | `AE-00452` | enlarged re-read |
| test2_016 | bad | row 5, expiry | `Nov-29` | `Nov-26` | maths |
| test2_016 | bad | row 5, rate | `143.19` | `143.16` | maths |
| test2_016 | bad | row 6, batch number | `KXI56061` | `KX05/061` | enlarged re-read |
| test2_016 | bad | row 6, quantity | `50` | `5` | maths |
| test2_016 | bad | row 6, rate | `42.89` | `42.90` | maths |
| test2_016 | bad | row 7, batch number | `640347` | `64034` | enlarged re-read |
| test2_016 | bad | row 7, expiry | `Jul-28` | `Jul-26` | maths |
| test2_016 | bad | row 7, rate | `356.33` | `366.33` | maths |
| test2_016 | bad | row 8, batch number | `45552R` | `455/291` | enlarged re-read |
| test2_016 | bad | distributor | `DRAFT MEDICAL HALL` | `Sample Hospital Store` | **nothing** |
| test2_016 | bad | bill number | `E994/016` | `E904/016` | **nothing** |
| test2_017 | bad | row 3, batch number | `M36O879` | `M360879` | **nothing** |
| test2_017 | bad | row 4, batch number | `VP9850` | `VP9859` | enlarged re-read |
| test2_017 | bad | row 7, medicine name | `Meropenem Injection 1g` | `Paracetamol Dispersible Tablets BP 500mg` | enlarged re-read |
| test2_017 | bad | row 8, medicine name | `Paracetamol DispersibleTablets BP 500mg` | `Paracetamol Tablets 650mg` | enlarged re-read |
| test2_017 | bad | row 9, batch number | `C16817` | `C16812` | enlarged re-read |
| test2_018 | bad | row 1, medicine name | `Aceclofenac & Paraceatamol Tablets` | `Aceclofenac & Paracetamol Tablets` | **nothing** |
| test2_018 | bad | row 3, quantity | `25+1` | `25` | **nothing** |
| test2_018 | bad | row 5, quantity | `30+2` | `30` | maths |
| test2_018 | bad | row 5, rate | `159.51` | `159.31` | maths |
| test2_020 | fair | row 6, medicine name | `Nebulizer Mask Peaditric with Chamber and Tubing.` | `Ihebulizer Mask Peadtric with Chamber and Tubing.` | enlarged re-read |
| test2_020 | fair | row 6, batch number | `R26NMCG801` | `R26NMC6801` | enlarged re-read, list or name |
| test2_021 | fair | row 4, medicine name | `Ramipril Tablets IP 2.5 mg` | `Ranipril Tablets IP 2.5 mg` | enlarged re-read, list or name |
| test2_023 | fair | row 6, medicine name | `Torsemide Tablets 10mg` | `Torsamide Tablets 10mg` | enlarged re-read |
| test2_023 | fair | row 7, batch number | `YQT61O64` | `YQT61064` | enlarged re-read |
| test2_024 | fair | row 2, medicine name | `Torsemide Tablets 10mg` | `Torsamide Tablets 10mg` | enlarged re-read |
| test2_024 | fair | row 9, medicine name | `Spironolactone Tablets 25mg` | `Spiroclonactone Tablets 25mg` | enlarged re-read |
| test2_025 | poor | row 9, batch number | `6193I` | `61931` | **nothing** |
| test2_026 | poor | row 1, batch number | `KLX24S48` | `KLX24548` | **nothing** |
| test2_026 | poor | row 6, medicine name | `Dicyclomine Hydrochloride & Paracetamol Tablets` | `Bicyclomine Hydrochloride & Paracetamol Tablets` | enlarged re-read, list or name |
| test2_026 | poor | row 7, batch number | `O50M525` | `050M525` | **nothing** |
| test2_027 | poor | row 4, batch number | `XTM40I56` | `XTM40156` | **nothing** |
| test2_027 | poor | row 7, batch number | `03BF2462` | `03BP2462` | enlarged re-read, list or name |
| test2_028 | poor | row 5, batch number | `3295P` | `3296P` | **nothing** |
| test2_028 | poor | row 8, medicine name | `Ramipril Tablets 5mg` | `Ranpiril Tablets 5mg` | enlarged re-read |
| test2_029 | poor | row 3, batch number | `UJ-96138` | `UJ-96198` | enlarged re-read |
| test2_029 | poor | row 4, quantity | `10` | `40` | maths |
| test2_029 | poor | distributor | `DRAFT MEDICAL HALL` | `Sample Hospital Store` | **nothing** |
| test2_030 | poor | row 2, amount | `11405.70` | `11408.70` | maths |
| test2_030 | poor | row 6, medicine name | `Sodium Chloride Injection I.P. (0.9% w/v).. (NS)` | `Sodium Chloride Injection I.P. (0.9% w/v). (NS)` | **nothing** |
| test2_031 | bad | row 1, medicine name | `Spironolactone Tablets 25mg` | `Spirinolactone Tablets 25mg` | enlarged re-read |
| test2_031 | bad | row 2, batch number | `580722` | `560722` | **nothing** |
| test2_031 | bad | row 3, medicine name | `Infusion Set (BMD)` | `Infusion Set (BMO)` | enlarged re-read |
| test2_031 | bad | row 4, batch number | `I61T466` | `6117466` | enlarged re-read |
| test2_031 | bad | row 4, expiry | `07/28` | `07/26` | maths |
| test2_031 | bad | row 5, batch number | `TJ3980` | `TJ3880` | enlarged re-read |
| test2_031 | bad | row 6, batch number | `WA9932` | `WA9032` | **nothing** |
| test2_031 | bad | row 7, medicine name | `Pantoprazole Gastro-Resistant Tablets IP` | `Pantoprazole Gastro Resistant Tablets 1P` | enlarged re-read |
| test2_031 | bad | row 7, batch number | `HT25293` | `HT25203` | list or name |
| test2_032 | bad | row 5, batch number | `JZO70A35` | `JZ070A35` | **nothing** |
| test2_032 | bad | row 6, batch number | `050725SPB1` | `0507255PB1` | list or name |
| test2_033 | bad | row 1, rate | `79.28` | `78.28` | **nothing** |
| test2_033 | bad | row 1, amount | `1585.60` | `1565.60` | **nothing** |
| test2_033 | bad | row 2, batch number | `BW4670` | `B34570` | enlarged re-read |
| test2_033 | bad | row 2, expiry | `01/28` | `08/28` | enlarged re-read |
| test2_033 | bad | row 2, quantity | `10+2` | `10+1` | maths |
| test2_033 | bad | row 2, rate | `276.21` | `276.22` | maths |
| test2_033 | bad | row 3, medicine name | `Folic Acid Tablets IP` | `Folic Acid Tablets 1P` | enlarged re-read |
| test2_033 | bad | row 3, batch number | `F0L1T6010` | `VOLIT6010` | enlarged re-read |
| test2_033 | bad | row 3, quantity | `10+2` | `10+1` | **nothing** |
| test2_033 | bad | row 5, batch number | `P62766` | `B62766` | enlarged re-read |
| test2_033 | bad | row 5, rate | `125.50` | `125.30` | **nothing** |
| test2_033 | bad | row 5, amount | `1255.00` | `1253.00` | **nothing** |
| test2_033 | bad | row 6, rate | `245.44` | `246.44` | maths |
| test2_033 | bad | row 7, medicine name | `Tranexamic Acid Tablets 500mg` | `Tramadol Acid Tablets 500mg` | enlarged re-read |
| test2_033 | bad | row 7, batch number | `H18982` | `H19882` | enlarged re-read |
| test2_033 | bad | row 7, rate | `22.58` | `32.50` | **nothing** |
| test2_033 | bad | row 7, amount | `225.80` | `325.00` | **nothing** |
| test2_033 | bad | row 9, medicine name | `Glimepiride Tablets IP 1mg` | `Glimepiride Tablets 1P 1mg` | enlarged re-read |
| test2_033 | bad | row 9, batch number | `SPD250373` | `WJ-10073` | enlarged re-read |
| test2_033 | bad | row 9, rate | `319.19` | `319.10` | maths |
| test2_033 | bad | row 10, batch number | `IX-64382` | `EX-64382` | enlarged re-read |
| test2_034 | bad | row 1, medicine name | `Montelukast and Levocetirizine Tablet (Dumont-L )` | `Montelukast and Levocetirizine Tablet (Domestil)` | enlarged re-read |
| test2_034 | bad | row 1, batch number | `DML062` | `FYN0 GML062` | enlarged re-read |
| test2_034 | bad | row 2, medicine name | `Lamotrigine Dispersible Tablets IP 25 mg` | `Lamotrigine Dispersible Tablets 25 mg` | enlarged re-read |
| test2_034 | bad | row 2, batch number | `L160006` | `DNPL CH0004` | enlarged re-read |
| test2_034 | bad | row 3, batch number | `V20D463` | `KYRA V200483` | enlarged re-read |
| test2_034 | bad | row 3, amount | `1646.96` | `1846.96` | maths |
| test2_034 | bad | row 4, batch number | `2703W` | `EVPRM 2203W` | enlarged re-read |
| test2_034 | bad | row 5, batch number | `9501G` | `DNPL 9501G` | enlarged re-read |
| test2_034 | bad | row 5, rate | `12.36` | `12.38` | maths |
| test2_034 | bad | row 6, batch number | `7513B` | `FYN0 7513B` | enlarged re-read |
| test2_034 | bad | row 7, batch number | `8642N` | `DNPL 8642N` | enlarged re-read |
| test2_035 | bad | row 1, medicine name | `Torsemide Tablets 10mg` | `Torsamid Tablets 10mg` | enlarged re-read |
| test2_035 | bad | row 1, rate | `260.69` | `266.69` | maths |
| test2_035 | bad | row 1, amount | `3128.28` | `3188.28` | maths |
| test2_035 | bad | row 2, batch number | `G85U986` | `G85U086` | **nothing** |
| test2_035 | bad | row 3, batch number | `7057O` | `70570` | enlarged re-read |
| test2_035 | bad | row 4, medicine name | `Ramipril Tablets 5mg` | `Ranipril Tablets 5mg` | enlarged re-read, list or name |
| test2_035 | bad | row 5, rate | `172.23` | `172.83` | maths |
| test2_035 | bad | row 8, batch number | `EG8600` | `EG8000` | **nothing** |
| test2_036 | bad | row 4, batch number | `MT250998` | `MT250995` | enlarged re-read |
| test2_036 | bad | row 7, rate | `324.42` | `524.42` | maths |
| test2_036 | bad | row 8, quantity | `10+2` | `0+2` | maths |
