"""Make the folder that kaggle/eval_pages.ipynb reads: the pages, the prompts and the code, taken from this project. No answer key goes in.
  python kaggle/pack.py <empty folder>      then add that folder to the notebook as a private dataset"""
import pathlib, shutil, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from app import closer, reader


def pack(out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()): raise SystemExit(f"{out} is not empty")
    for f in ("eval/kaggle_go.py", "eval/kaggle_read.py", "eval/prompts.py", "eval/FROZEN.json", "eval/kaggle_second.py", "eval/FROZEN_2.json", "app/lines.py"): shutil.copy(ROOT / f, out)
    (out / "app_prompt.txt").write_text(reader.PROMPT, encoding="utf-8"); (out / "closer_prompt.txt").write_text(closer.PROMPT, encoding="utf-8")
    for name in ("practice", "test", "test2"):
        (out / name).mkdir()
        for p in sorted((ROOT / f"bills/eval_{name}").glob("*.jpg")): shutil.copy(p, out / name)
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    print("Ready:", pack(sys.argv[1]))
