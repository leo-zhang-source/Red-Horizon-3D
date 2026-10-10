"""Tileable procedural texture library for the v10 aging pass.

Every generator returns float32 arrays in [0,1] that wrap seamlessly, so the same
image can tile across a 260 m floor and across a 0.2 m wrench without a visible
seam.  Nothing here touches Blender, so it can be unit-tested with plain numpy.
"""
import numpy as np

# ---------------------------------------------------------------- noise cores

def _smooth(t):
    return t * t * (3.0 - 2.0 * t)


def value_noise(size, res, rng, aniso=1.0):
    """Periodic bilinear-smooth value noise.  `aniso` > 1 stretches along Y,
    which is what turns a blotch field into a run-down drip."""
    ry = max(1, int(round(res / aniso)))
    g = rng.random((ry, res)).astype(np.float32)
    def axis(n, r):
        c = np.arange(n, dtype=np.float32) * r / n
        i0 = np.floor(c).astype(np.int64) % r
        return i0, (i0 + 1) % r, _smooth(c - np.floor(c))
    y0, y1, fy = axis(size, ry)
    x0, x1, fx = axis(size, res)
    a = g[np.ix_(y0, x0)]; b = g[np.ix_(y0, x1)]
    c = g[np.ix_(y1, x0)]; d = g[np.ix_(y1, x1)]
    top = a + (b - a) * fx[None, :]
    bot = c + (d - c) * fx[None, :]
    return top + (bot - top) * fy[:, None]


def fbm(size, rng, octaves=5, base=4, gain=0.5, aniso=1.0):
    out = np.zeros((size, size), dtype=np.float32)
    amp, tot, res = 1.0, 0.0, base
    for _ in range(octaves):
        if res > size:
            break
        out += amp * value_noise(size, res, rng, aniso)
        tot += amp
        amp *= gain
        res *= 2
    return out / max(tot, 1e-6)


def ridged(size, rng, octaves=4, base=3, aniso=1.0):
    """1 - |2n-1|: sharp creases, the basis for cracks and scratch lines."""
    n = fbm(size, rng, octaves, base, 0.55, aniso)
    return 1.0 - np.abs(2.0 * n - 1.0)


def norm01(a):
    lo, hi = float(a.min()), float(a.max())
    return (a - lo) / (hi - lo) if hi - lo > 1e-9 else np.zeros_like(a)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / max(e1 - e0, 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------- patterns

def drips(size, rng, count=26, length=0.42, width=0.010, wobble=0.010):
    """Vertical run-down streaks that fade as they fall.  V is 'down' in UV, and
    the box projection below keeps V world-vertical on walls, so these read as
    real gravity streaks rather than random scratches.

    Two details separate a drip from a scratch: it eases *in* below its source
    instead of starting at full strength, and it wanders sideways as it runs."""
    out = np.zeros((size, size), dtype=np.float32)
    xs = np.arange(size, dtype=np.float32) / size
    ys = np.arange(size, dtype=np.float32) / size
    for _ in range(count):
        cx = rng.random()
        w = width * (0.4 + 1.9 * rng.random())
        top = rng.random()
        ln = length * (0.25 + 1.5 * rng.random())
        t = np.clip(((ys - top) % 1.0) / ln, 0.0, 1.0)
        # sideways wander, and the trail widens as it slows near the bottom
        wander = wobble * np.sin((ys * (2.0 + 4.0 * rng.random()) + rng.random()) * 2 * np.pi)
        wid = w * (1.0 + 1.4 * t)
        dx = np.abs(((xs[None, :] - (cx + wander[:, None]) + 0.5) % 1.0) - 0.5)
        prof = np.exp(-(dx / wid[:, None]) ** 2)
        fall = ((1.0 - t) ** 1.6) * smoothstep(0.0, 0.18, t)
        out = np.maximum(out, fall[:, None] * prof * (0.45 + 0.55 * rng.random()))
    return np.clip(out, 0, 1)


def blotches(size, rng, count=18, radius=0.11, softness=1.7):
    """Irregular rust/stain islands: soft radial falloff warped by fbm."""
    out = np.zeros((size, size), dtype=np.float32)
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float32) / size
    warp = (fbm(size, rng, 4, 5) - 0.5) * 0.12
    for _ in range(count):
        cx, cy = rng.random(), rng.random()
        r = radius * (0.35 + 1.7 * rng.random())
        dx = np.abs(((xs - cx + 0.5) % 1.0) - 0.5) + warp
        dy = np.abs(((ys - cy + 0.5) % 1.0) - 0.5) + warp.T
        d = np.sqrt(dx * dx + dy * dy) / r
        out = np.maximum(out, np.clip(1.0 - d ** softness, 0, 1))
    return out


def scratches(size, rng, count=90, aniso=6.0):
    """Thin bright/dark linear marks in mixed directions."""
    out = np.zeros((size, size), dtype=np.float32)
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float32) / size
    for _ in range(count):
        ang = rng.random() * np.pi
        ca, sa = np.cos(ang), np.sin(ang)
        cx, cy = rng.random(), rng.random()
        px = ((xs - cx + 0.5) % 1.0) - 0.5
        py = ((ys - cy + 0.5) % 1.0) - 0.5
        perp = np.abs(px * sa - py * ca)
        along = np.abs(px * ca + py * sa)
        ln = 0.03 + 0.22 * rng.random()
        w = 0.0012 + 0.0035 * rng.random()
        m = np.exp(-(perp / w) ** 2) * np.clip(1.0 - along / ln, 0, 1)
        out = np.maximum(out, m * (0.3 + 0.7 * rng.random()))
    return out


def speckle(size, rng, density=0.0016, radius=1.8):
    """Pitting / grit dots."""
    out = np.zeros((size, size), dtype=np.float32)
    n = int(size * size * density)
    ys = rng.integers(0, size, n); xs = rng.integers(0, size, n)
    out[ys, xs] = rng.random(n)
    k = int(radius * 2) | 1
    off = k // 2
    acc = np.zeros_like(out)
    for dy in range(-off, off + 1):
        for dx in range(-off, off + 1):
            w = np.exp(-(dx * dx + dy * dy) / (2 * radius * radius))
            acc = np.maximum(acc, np.roll(np.roll(out, dy, 0), dx, 1) * w)
    return acc


def cracks(size, rng, thresh=0.86, sharp=26.0):
    r = ridged(size, rng, 4, 3)
    return np.clip((norm01(r) - thresh) * sharp, 0, 1)


def height_to_normal(h, strength=1.0):
    """Tangent-space normal map from a periodic height field."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength * h.shape[0] / 64.0
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * strength * h.shape[0] / 64.0
    n = np.stack([-gx, gy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def warp(size, rng, amount=0.15, res=5):
    """Domain-warp offsets; kills the give-away circular look of blob stamps."""
    dx = (fbm(size, rng, 4, res) - 0.5) * amount
    dy = (fbm(size, rng, 4, res) - 0.5) * amount
    return dx, dy


def patch_mask(size, rng, coverage=0.20, res=6, softness=0.10, octaves=4,
               aniso=1.0, modulate=None, mod_bias=0.5):
    """Organic islands covering ~`coverage` of the surface.

    Thresholding fbm at the right quantile beats stamping circles: the islands
    come out lobed and connected the way real corrosion does, and `coverage`
    stays exact regardless of the noise's own histogram.  `modulate` biases the
    field so patches cluster where another (usually coarser) mask is hot.
    """
    n = fbm(size, rng, octaves, res, 0.55, aniso)
    n = norm01(n)
    if modulate is not None:
        n = n * (1.0 - mod_bias) + n * norm01(modulate) * mod_bias * 2.0
        n = norm01(n)
    thr = float(np.quantile(n, 1.0 - np.clip(coverage, 0.001, 0.999)))
    return smoothstep(thr, min(thr + softness, 1.0), n)


def hairlines(size, rng, count=26, width=0.0016, wobble=0.05):
    """Thin wandering lines - hairline cracks, weld seams, cable scars."""
    out = np.zeros((size, size), dtype=np.float32)
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float32) / size
    wx, wy = warp(size, rng, wobble, 6)
    for _ in range(count):
        ang = rng.random() * np.pi
        ca, sa = np.cos(ang), np.sin(ang)
        cx, cy = rng.random(), rng.random()
        px = (((xs + wx) - cx + 0.5) % 1.0) - 0.5
        py = (((ys + wy) - cy + 0.5) % 1.0) - 0.5
        perp = np.abs(px * sa - py * ca)
        along = np.abs(px * ca + py * sa)
        ln = 0.10 + 0.35 * rng.random()
        w = width * (0.5 + 1.5 * rng.random())
        out = np.maximum(out, np.exp(-(perp / w) ** 2) *
                         np.clip(1.0 - along / ln, 0, 1) ** 0.6)
    return out
