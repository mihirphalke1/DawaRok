"""The strips cut from the photo must sit on the right row, or not be shown at all."""
import json
from pathlib import Path

import pytest
from PIL import Image

from app import lines

PAGES = Path(__file__).resolve().parent.parent / "bills" / "eval_practice"
KEY = json.loads((PAGES / "answers.json").read_text(encoding="utf-8"))
count = lambda name: len(KEY[name]["rows"])


@pytest.mark.parametrize("name", sorted(KEY))
def test_every_row_of_a_folded_or_tilted_photo_gets_its_strip(name):
    o = lines.row_outlines(PAGES / name, count(name)); middle = [(o[k][0][1] + o[k][3][1]) / 2 for k in o]
    assert list(o) == list(range(1, count(name) + 1)) and middle == sorted(middle) and all(0 < y < 1 for q in o.values() for _, y in q)


def test_the_strips_of_a_tilted_photo_sit_where_a_person_marked_the_rows():
    o = lines.row_outlines(PAGES / "practice_004.jpg", 6); at = lambda k, side: (o[k][side][1] + o[k][3 - side][1]) / 2      # side 0 is the left edge, 1 the right
    assert [round(at(k, s), 2) for k, s in ((1, 0), (1, 1), (6, 0), (6, 1))] == pytest.approx([0.34, 0.44, 0.54, 0.64], abs=0.015)


@pytest.mark.parametrize("name", ["practice_004.jpg", "practice_006.jpg"])
def test_a_wrong_row_count_never_puts_a_strip_on_the_wrong_row(name):
    n = count(name)
    assert len(lines.row_outlines(PAGES / name, n - 1)) == n            # the last row was not read: the table still shows it
    assert lines.row_outlines(PAGES / name, n + 1) == {} == lines.row_outlines(PAGES / name, n - 4)


def test_the_enlarged_strips_hold_every_row_under_the_heading():
    name = "practice_006.jpg"; im = Image.open(PAGES / name).convert("RGB"); got = lines.strips(im, lines.row_outlines(PAGES / name, 10))
    assert [x.width for x in got] == [1800, 1800] and abs(got[0].height - got[1].height) < 8       # ten rows make two pictures of five
    assert len(lines.strips(im, dict(list(lines.row_outlines(PAGES / name, 10).items())[:6]))) == 1
