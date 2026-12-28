"""Find where each table row sits on the page, so the app can outline it. This looks for lines of ink only.
It does not read any text. If the lines do not match the number of rows, it returns nothing rather than guess."""
import math

import numpy as np
from PIL import Image, ImageFilter, ImageOps

W = 900


def _ink(im, dark):
    """Thin dark strokes only. The band where paper meets the table top is thick, so it is dropped."""
    im = im.filter(ImageFilter.GaussianBlur(0.8)); back = im.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(12))
    ink = np.asarray(im, float) < np.asarray(back, float) * dark
    thick = Image.fromarray((ink * 255).astype("uint8")).filter(ImageFilter.BoxBlur(6)).point(lambda v: 255 * (v > 200)).filter(ImageFilter.MaxFilter(25))
    return ink & (np.asarray(thick) == 0)


def _level(ys, xs, h):
    """The tilt of the text lines, and how much it changes down the page because the photo was taken at an angle.
    No line counts for more than a text line does, so a fold or the edge of the paper cannot decide it."""
    u, v, best = xs - W / 2, ys / h - 0.5, (-1.0, 0.0, 0.0)
    def search(tilts, fans):
        nonlocal best
        for t in tilts:
            for f in fans:
                y = np.round(ys - u * (t + f * v)).astype(int); p = np.minimum(np.bincount(y[(y >= 0) & (y < h)], minlength=h), 130).astype(float); score = float(np.square(p[2:] - p[:-2]).sum())
                if score > best[0]: best = (score, t, f)
    search(np.arange(-0.14, 0.1401, 0.01), np.arange(-0.12, 0.121, 0.03)); _, t, f = best
    search(np.arange(t - 0.01, t + 0.0101, 0.002), np.arange(f - 0.03, f + 0.0301, 0.01)); return best[1:]


def _grid(line, count):
    """A heading and `count` evenly spaced rows: the grid with the most ink on its lines and the least between them.
    Rows lower on an angled photo may be a little closer together or further apart. One row in five may be hidden by a fold or a stamp."""
    h = len(line); k = np.arange(-1, count + 2); best = (0.0, None, None, 0, 0, 0); pad = 160; wide = np.concatenate([np.zeros(pad), line, np.zeros(pad)])
    def search(steps, drifts, starts):
        nonlocal best
        for step in steps:
            for drift in drifts:
                off = step * (k + drift * k * (k - count) / count); a = starts[(starts >= 15) & (starts + off[-2] < h - 5)][:, None]
                if not len(a): continue
                at = lambda y: wide[np.minimum(np.rint(a + y).astype(int) + pad, len(wide) - 1)]; on, gap = at(off), at((off[1:-2] + off[2:-1]) / 2)
                score = on[:, 1:-1].mean(1) - gap.mean(1) - 0.5 * np.maximum(on[:, 0], on[:, -1]); i = int(score.argmax())
                if score[i] > best[0]: best = (float(score[i]), a[i, 0] + off, (on[i], gap[i]), step, drift, a[i, 0])
    search(np.arange(14, min(80, (h - 20) / count), 0.5), (-0.08, 0.0, 0.08), np.arange(15, h, 3))
    if best[1] is not None: _, _, _, s0, d0, a0 = best; search(np.arange(s0 - 0.5, s0 + 0.51, 0.125), np.arange(d0 - 0.06, d0 + 0.061, 0.03), np.arange(a0 - 5, a0 + 6))
    if best[1] is None: return None
    y, (on, gap) = best[1], best[2]; rows = on[1:-1]; usual = np.median(rows); seen = rows > usual * 0.4; step = float(np.median(np.diff(y)))
    beyond = max(wide[int(v - step * 0.25) + pad: int(v + step * 0.25) + pad + 1].max(initial=0) for v in (y[0], y[-1]))      # another line there means the table is longer
    good = usual > 0.25 and seen[0] and seen[1] and seen[-2:].all() and (~seen).sum() <= count / 5 and np.median(gap) < usual * 0.35 and beyond < usual * 0.5
    return (best[0], y[2:-1], step) if good else None


def row_outlines(path, count):
    """Return {row number: [[x, y] * 4]} as fractions of the page, for the rows under one header line.
    `count` is the highest row number that was read. Patram may have left out the last row, so one more is tried."""
    if not 3 <= count <= 60: return {}
    im = ImageOps.exif_transpose(Image.open(path)).convert("L"); h = round(im.height * W / im.width); im = im.resize((W, h)); best = {}
    for dark in (0.8, 0.72, 0.65):
        ys, xs = np.nonzero(_ink(im, dark))
        if len(ys) < 300: continue
        t, f = _level(ys, xs, h); y0 = np.round(ys - (xs - W / 2) * (t + f * (ys / h - 0.5))).astype(int); ok = (y0 >= 0) & (y0 < h)
        flat = np.zeros((h, W), bool); flat[y0[ok], xs[ok]] = True
        flat[flat.mean(1) > 0.45] = False                               # ruled lines across the table
        def full(part):                                                 # text is several pixels tall, a printed rule is not
            p = np.minimum(part.sum(1) / 25, 1); p = np.lib.stride_tricks.sliding_window_view(np.pad(p, 2), 5).min(1); return np.lib.stride_tricks.sliding_window_view(np.pad(p, 2), 5).max(1)
        line = np.minimum(full(flat[:, : W // 2]), full(flat[:, W // 2:]))     # a table row has ink on both halves of the page
        for n in (count, count + 1):
            if (got := _grid(line, n)) and (n not in best or got[0] > best[n][0]): best[n] = (*got, t, f)
        if count in best and best[count][0] > 0.7: break                  # clear enough, no need to look harder
    if not best: return {}
    _, rows, gap, t, f = best[min(best)]
    y = lambda yy, xx: (yy + (xx - W / 2) * (t - f / 2)) / (1 - (xx - W / 2) * f / h) / h
    l, r = 0.02 * W, 0.98 * W; hh = gap * 0.48
    return {k: [[round(px / W, 4), round(float(y(cy + dy, px)), 4)] for px, dy in ((l, -hh), (r, -hh), (r, hh), (l, hh))] for k, cy in enumerate(rows, 1)}


def strips(im, outlines, most=6, wide=1800):
    """Cut the rows out along their outlines, straighten them, and stack up to `most` of them under the heading line."""
    w, h = im.size; n = len(outlines); q = {k: [(x * w, y * h) for x, y in v] for k, v in outlines.items()}
    q[0] = [(x, 2 * y - q[2][i][1]) for i, (x, y) in enumerate(q[1])]; each = math.ceil(n / math.ceil(n / most)); out = []
    for a in range(1, n + 1, each):
        cut = []
        for k in [0, *range(a, min(a + each, n + 1))]:
            ul, ur, lr, ll = q[k]; tall = round((ll[1] - ul[1] + lr[1] - ur[1]) / 2 * wide / (ur[0] - ul[0])); cut.append(im.transform((wide, tall), Image.QUAD, (*ul, *ll, *lr, *ur), Image.BICUBIC))
        c = Image.new("RGB", (wide, sum(x.height for x in cut))); y = 0
        for x in cut: c.paste(x, (0, y)); y += x.height
        out.append(c)
    return out
