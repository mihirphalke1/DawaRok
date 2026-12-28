**The question:** which kind of evidence catches the mistakes Patram makes without knowing it?

**The answer:** no single kind does. A second read catches the most, bill maths catches prices but never a batch number, and an enlarged second look at the rows catches batch mistakes as well as a full second read at half the time.

- **Patram alone** got 229 of 2,010 values wrong without a sign of doubt (11.4%), and with only an exact match to the failed list, 11 of 50 failed batches would have gone into stock.
- **The app** cut that to 73 (3.6%) and 5 failed batches. It asked a person about 19% of the values. More than half of those questions were about values that were right.
- **It is not good enough to trust blindly.** 4 of the 5 missed batches have one cause: on bills with a maker column, Patram gave the maker code as the batch number. The fifth is on the one page where the rows could not be found for a second look.
- **The 4-bit version** was not clearly better or worse than the full weights (4 failed batches missed, 79 wrong values), on one T4 instead of two, for $5.52 instead of $15.30 per 1,000 pages.
- **No good batch was stopped** in 261.
---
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
