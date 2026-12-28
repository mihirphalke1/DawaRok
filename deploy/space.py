"""Make the folder for a Hugging Face Space that runs the public demo. It holds only what the demo needs: no test pages, no keys.
Hugging Face asks for a paid plan to run a Docker Space. render.yaml is the free way.
  python deploy/space.py <empty folder>
  hf auth login                                                        your own account
  hf repos create <your name>/dawa-rok --type space --space-sdk docker
  hf upload <your name>/dawa-rok <folder> . --type space"""
import pathlib, shutil, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
PARTS = ["Dockerfile", ".dockerignore", "requirements.txt", "common.py", "1_get_list.py", "3_read_bills.py", "app", "data", "bills/dev", "bills/practice", "bills/eval_practice", "reads/app", "reads/pretend", "web"]
CARD = """---
title: Dawa Rok
sdk: docker
app_port: 7860
colorFrom: green
colorTo: gray
short_description: Medicine stock from paper bills, read by Patram 1.5
---
A stock register for small hospital stores and chemists that fills itself from paper purchase bills, and finds failed medicines after they have reached the ward.
All bills here are synthetic. Patram 1.5 read them, and its saved replies are used unchanged. Every visitor gets a private copy that is deleted after a day.
"""


def pack(out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()): raise SystemExit(f"{out} is not empty")
    files = subprocess.run(["git", "ls-files", "--", *PARTS], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()      # only what is committed, so no key or real bill can slip in
    for f in files: (out / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy(ROOT / f, out / f)
    (out / "README.md").write_text(CARD, encoding="utf-8"); return len(files) + 1


if __name__ == "__main__":
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    print("Ready:", pack(sys.argv[1]), "files in", sys.argv[1])
