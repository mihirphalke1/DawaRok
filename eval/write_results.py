"""Write RESULTS.md: the tables come from report.py, the words around them are here.
  python eval/write_results.py"""
import json, sys
import after, report as r, score as s

which = (sys.argv[1:] or ["test"])[0]; out, pages, four, sec, sec4 = r.build(which)
frozen_at, moved = r.changed() if r.FROZEN.exists() else ("not frozen", [])
d = next((s.load(f"eval_{which}", "first", p["page"]) for p in pages), {}); f = next((s.load(f"eval_{which}_4bit", "first", p["page"]) for p in four), {}) if four else {}
kind = {"fp16": "full weights in 16-bit (fp16)", "bf16": "full weights in 16-bit (bf16)"}[d["precision"]]
notes = s.ROOT / "eval" / "NOTES.md"; answer, limits = (notes.read_text(encoding="utf-8").split("\n---\n") + ["", ""])[:2] if notes.exists() else ("", "")
why = ""
if which == "test":
    a = after.build(); n, right, quiet = a["digitless"]; share = lambda *k: f"{a['share'][k][0]} of 50 ({a['share'][k][1]:.0%} to {a['share'][k][2]:.0%})"
    why = f"""## Why it went wrong
Looked at after the test, by `eval/after.py`. It explains the mistakes and changes none of the numbers above.

{a['causes']}

**Failed batches the app missed.** Full weights: {share('full weights', 'the app')}, against {share('full weights', 'Patram alone')} for Patram alone. 4-bit: {share('4-bit', 'the app')}, against {share('4-bit', 'Patram alone')}.

{a['missed']}

One layout has a maker column (`Mfg`) beside the batch column. On its 6 pages Patram gave the maker code as the batch number {n} times, even on clear photos, and {quiet} times nobody was asked.
Those codes have no digit in them, and among 7,562 batch numbers on the CDSCO list we found no real one without a digit. Asking about every such batch would have caught all {n}. That rule was not in the app when it was tested, so it is not counted here.
Look-alike characters did not hide any failed batch from the app, because the list check treats O and 0, or I and 1, as the same.

**Do the methods really differ?** Each line compares two methods on the same pages. Below zero means worse.

{a['gaps']}

"""
text = f"""# Results

{answer.strip()}

## What was tested
- **Our pages:** {out['counts']}. Every page is a different synthetic bill, drawn by `eval/make_pages.py`, in six layouts that were not used for practice. A third are fair phone photos, a third poor, a third bad: folded, faded, tilted, ticked and stamped. The failed batches are real entries from the CDSCO list.
- **The model:** `{d['model']}`, revision `{d['revision'][:12]}`, {kind} on {d['gpu'].replace('Tesla T4, Tesla T4', '2 × Tesla T4')}{', and 4-bit (NF4) on one Tesla T4, with the picture part and the last layer kept in 16-bit' if four else ''}. Transformers {d['transformers']}, torch {d['torch']}, no sampling.
- **Frozen first:** every rule, prompt and page was fingerprinted at {frozen_at}, before any test page was read. Each page was read once per method. {'Nothing has changed since.' if not moved else 'Changed since then: ' + ', '.join(f'`{m}`' for m in moved) + '.'}
- **The 95% intervals** resample whole pages, because mistakes on one page tend to come together.

## How well Patram reads
{out['fields']}

Spacing, capitals and `190.8` for `190.80` are not counted as mistakes. A blank is counted as not right, but it is never accepted in silence.

## Which evidence catches the silent errors
A silent error is a wrong value that nobody is asked about. Each line adds one more kind of evidence.
- **Read twice:** the same question on the same photo, shifted and 7% smaller, so Patram cuts it into different tiles.
- **Bill maths and dates:** quantity × rate = amount, the total, row numbers, impossible or past expiry.
- **Failed list and medicine names:** a batch one slip away from a failed one, or a name almost like a known medicine.
- **Enlarged re-read:** the table rows cut out, straightened, enlarged and read again. Patram is not told what it said before. {'The rows were found on every page.' if not out['unseen'] else f"The rows could not be found on {len(out['unseen'])} of {len(pages)} pages, so there was no second look there: {', '.join(out['unseen'])}{' (the same with 4-bit)' if out['unseen4'] == out['unseen'] else ''}."}

{out['ways']}

Each kind alone, next to Patram's own blanks, and the app as it is:

{out['alone']}

"Exact discounts and GST" was fixed before the test: a row that is off by exactly a whole-percent discount, or a total that is off by exactly 5, 12 or 18% GST, would raise no question. The app does ask about them.

What raised a question on each value Patram got wrong:

{out['evidence']}

Rows invented by Patram: {out['extra']}.

{why}## Full weights against 4-bit
{out.get('four', 'Not run.')}

## Speed and cost
{out['speed']}

Cost is time multiplied by ${r.T4:.2f} per T4 per hour, [Google Cloud's on-demand price for Iowa](https://cloud.google.com/products/compute/gpus-pricing), read on 27 December 2026. It leaves out the machine around the GPU, idle time and start-up. Pages were read one at a time.

## Public benchmark: CORD v2 receipts
""" + (f"""The first {out['receipt_count']} receipts of the test split of [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) by NAVER CLOVA (CC BY 4.0), one read each with the full weights and one prompt written on the validation split.

{out['receipts']}
""" if out.get("receipts") else "Not run.\n") + f"""
## What these numbers do not show
{limits.strip()}

## Every value Patram got wrong on our pages, full weights
{out['failures']}
""" + (f"""
## Every value the 4-bit model got wrong
{out['failures4']}
""" if four else "") + (f"""
## Every receipt value that did not match
{out['receipt_fails']}
""" if out.get("receipts") else "")
if which == "test": (s.ROOT / "RESULTS.md").write_text(text, encoding="utf-8"); print("Wrote RESULTS.md")
else: print(text)
