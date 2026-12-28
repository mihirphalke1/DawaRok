"""Ask about a medicine name that is almost, but not exactly, a known one. It asks a person. It never corrects the name.
The known words come from the names on the government's failed-batch lists (data/medicine_words.txt).
  python -m app.names        rebuild that file from data/failed_batches.csv"""
import collections, csv, functools, pathlib, re
from rapidfuzz.distance import OSA

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORDS = ROOT / "data" / "medicine_words.txt"
SHORTEST, OFTEN, TYPO = 6, 5, 20          # shorter words have too many neighbours; a rare word beside a common one is a typo in the list


def words(s):
    """Words of a name in capitals, without strengths like 500MG. A digit inside a word stays, because it is a misread letter."""
    out = (re.sub(r"^\d+|\d+(?:MG|MCG|ML|GM|G|IU)?$", "", w) for w in re.findall(r"[A-Z0-9]+", str(s or "").upper()))
    return [w for w in out if len(w) >= SHORTEST and sum(c.isalpha() for c in w) >= SHORTEST - 1]


def slips(w): return 2 if len(w) >= 10 else 1
def apart(a, b, most): return OSA.distance(a, b, score_cutoff=most)
def singular(w): return w[:-1] if w.endswith("S") else w


@functools.lru_cache
def known():
    return frozenset(w for w in WORDS.read_text(encoding="utf-8").split("\n") if w and not w.startswith("#")) if WORDS.exists() else frozenset()


def near_known(product, seen=frozenset()):
    """[(word as read, closest known word)]. `seen` holds words from names this store has already accepted."""
    have = known(); out = []
    for w in dict.fromkeys(words(product)):
        if w in have or w in seen or singular(w) in have or w + "S" in have: continue
        best = min(((apart(w, k, slips(w)), k) for k in have if abs(len(k) - len(w)) <= slips(w)), default=(99, ""))
        if best[0] <= slips(w): out.append((w, best[1]))
    return out


def main():
    n = collections.Counter()
    with open(ROOT / "data" / "failed_batches.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f): n.update({w for w in words(f"{r['product']} {r['brand']}") if w.isalpha()})
    often = {w: c for w, c in n.items() if c >= OFTEN}
    keep = sorted(w for w, c in often.items() if c >= TYPO or not any(k >= 10 * c and apart(w, o, 1) <= 1 for o, k in often.items()))
    WORDS.write_text(f"# Words printed at least {OFTEN} times in the medicine names of the CDSCO failed-batch lists. See data/SOURCE.txt.\n" + "\n".join(keep) + "\n", encoding="utf-8")
    print(f"Kept {len(keep)} words")


if __name__ == "__main__": main()
