"""Stack the v08 baseline against the v10 result at identical camera positions."""
import sys
from pathlib import Path
import numpy as np
B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B / 'scripts'))
from sample_patch import read_png
from make_textures import write_png

import sys as _sys
def _arg(n, d):
    return _sys.argv[_sys.argv.index(n) + 1] if n in _sys.argv else d

SHOTS = _arg('--shots', '01_toolwall,04_player,03_racks,09_cart').split(',')
BEFORE = _arg('--before', 'renders/preview/v08')
AFTER = _arg('--after', 'renders/final')
AFTER_FALLBACK = _arg('--after-fallback', 'renders/preview/v10')
OUT = _arg('--out', 'renders/concept/01_before_after_v08_v10.png')
GAP = 6


def fit(a, w, h):
    """Area-average resize; the final v10 pass renders at 1280x720 and the v08
    baseline at 1120x630."""
    if a.shape[0] == h and a.shape[1] == w:
        return a
    ys = (np.arange(h) * a.shape[0] / h).astype(int)
    xs = (np.arange(w) * a.shape[1] / w).astype(int)
    return a[np.ix_(ys, xs)]


rows = []
for s in SHOTS:
    before = read_png(B / BEFORE / f'{s}.png')
    after_p = B / AFTER / f'{s}.png'
    after = read_png(after_p if after_p.exists() else B / AFTER_FALLBACK / f'{s}.png')
    h, w = before.shape[:2]
    after = fit(after, w, h)
    sep = np.full((h, GAP, 3), 0.06, np.float32)
    rows.append(np.concatenate([before, sep, after], 1))
    rows.append(np.full((GAP, rows[-1].shape[1], 3), 0.06, np.float32))
sheet = np.concatenate(rows[:-1], 0)
out = B / OUT
write_png(out, sheet)
print('COMPARE_OK', sheet.shape, out)
