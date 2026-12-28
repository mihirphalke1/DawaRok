"""The one script that runs the whole evaluation and prints the results.
  python eval/run.py
It scores every reply Patram gave on both test sets and the public benchmark. No GPU and no key.
It also says whether the results are the same as the ones saved in this repository."""
import pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
same = True
for name, script in (("RESULTS.md", "write_results.py"), ("RESULTS_2.md", "second_test.py")):
    f = ROOT / name; before = f.read_text(encoding="utf-8") if f.exists() else ""
    subprocess.run([sys.executable, str(ROOT / "eval" / script)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    now = f.read_text(encoding="utf-8"); print(now.split("\n## Every value")[0].strip(), "\n"); same = same and now == before
print("Every value Patram got wrong is listed in RESULTS.md and RESULTS_2.md.")
print("These results are the same as the saved ones." if same else "THESE RESULTS DIFFER from the saved ones. See: git diff RESULTS.md RESULTS_2.md")
sys.exit(0 if same else 1)
