"""Put Patram's replies from a Kaggle run where the app looks for saved replies, so the public demo shows what Patram really read.
  python eval/save_demo.py reads/eval_practice bills/eval_practice
  python eval/save_demo.py <downloaded demo_4bit folder> bills/dev bills/practice"""
import hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from app import closer, reader


def save(folder, pictures):
    here = {hashlib.sha256(p.read_bytes()).hexdigest() for d in pictures for p in pathlib.Path(d).iterdir() if p.suffix in (".png", ".jpg")}; reader.REAL.mkdir(parents=True, exist_ok=True); n = 0
    for pas, sig in (("first", reader.PROMPT_SIG), ("zoom", closer.SIG)):
        for f in sorted((pathlib.Path(folder) / pas).glob("*.json")):
            d = json.loads(f.read_text(encoding="utf-8"))
            if d["sha"] not in here or d["prompt"] != sig: raise SystemExit(f"{f} is not a reply to this page with the app's own prompt")
            new = {"source": "patram", "model": d["model"], "revision": d["revision"], "precision": d["precision"], "gpu": d["gpu"], "page": d["page"]}
            new |= {"raw": d["parts"][0]["raw"], "seconds": d["seconds"]} if pas == "first" else {"parts": [{k: p[k] for k in ("raw", "seconds")} for p in d["parts"]]}
            (reader.REAL / f"{d['sha'][:16]}_{sig}.json").write_text(json.dumps(new, indent=1, ensure_ascii=False), encoding="utf-8"); n += 1
    print("Saved", n, "replies in", reader.REAL)


if __name__ == "__main__":
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    save(sys.argv[1], sys.argv[2:])
