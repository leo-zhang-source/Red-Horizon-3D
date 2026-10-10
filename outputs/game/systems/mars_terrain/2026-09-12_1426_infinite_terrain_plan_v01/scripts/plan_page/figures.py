#!/usr/bin/env python3
"""To-scale SVG figures for previews/plan_explained.html (styled by the page CSS)."""
import math
from pathlib import Path

BATCH = Path(__file__).resolve().parents[2]
OUT = BATCH / 'temp' / 'figures'
C = 128.0  # chunk size, metres


def n(v):
    return f'{v:.1f}'.rstrip('0').rstrip('.')


def smoothstep(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def smin(a, b, k):
    h = min(max(0.5 + 0.5 * (b - a) / k, 0.0), 1.0)
    return b + (a - b) * h - k * h * (1 - h)


# ---------------------------------------------------------------- chunks
def fig_chunks():
    px, half, ox, oy = 26, 9, 24, 24
    ax, az = 0.45 * C, 0.5 * C
    rings = [200, 450, 800, 1100]

    def near(i, j, x=ax, z=az):
        dx = max(i * C - x, 0, x - (i + 1) * C)
        dz = max(j * C - z, 0, z - (j + 1) * C)
        return math.hypot(dx, dz)

    def lod(d):
        return next((k for k, r in enumerate(rings) if d < r), None)

    def P(i):
        return ox + (i + half) * px

    size = (2 * half + 1) * px
    cells, marks = [], []
    for j in range(-half, half + 1):
        for i in range(-half, half + 1):
            x, y, d = P(i), P(j), near(i, j)
            k, ahead = lod(d), lod(near(i, j, ax + C))
            cells.append(f'<rect class="cell" x="{x}" y="{y}" width="{px}" height="{px}"/>')
            if k is None:
                if ahead is not None:
                    marks.append(f'<rect class="queued" x="{x + 2}" y="{y + 2}" width="{px - 4}" height="{px - 4}"/>')
                continue
            cells.append(f'<rect class="lod{k}" x="{x}" y="{y}" width="{px}" height="{px}"/>')
            sub = {0: 4, 1: 2}.get(k, 1)
            for s in range(1, sub):
                t = s * px / sub
                cells.append(f'<path class="mesh" d="M{n(x + t)} {y}v{px}M{x} {n(y + t)}h{px}"/>')
            if ahead is None:
                marks.append(f'<rect class="unload" x="{x + 2}" y="{y + 2}" width="{px - 4}" height="{px - 4}"/>')
    cx, cy = ox + (half + ax / C) * px, oy + (half + az / C) * px
    rings_svg = []
    for r in rings:
        rp = r * px / C
        rings_svg.append(f'<circle class="ring" cx="{n(cx)}" cy="{n(cy)}" r="{n(rp)}"/>')
        rings_svg.append(f'<text class="ring-t" x="{n(cx)}" y="{n(cy - rp - 4)}" text-anchor="middle">{r} m</text>')
    plane = (f'<polygon class="plane" points="{n(cx + 10)},{n(cy)} {n(cx - 7)},{n(cy - 7)} '
             f'{n(cx - 3)},{n(cy)} {n(cx - 7)},{n(cy + 7)}"/>'
             f'<line class="dir" x1="{n(cx + 14)}" y1="{n(cy)}" x2="{n(cx + 64)}" y2="{n(cy)}" marker-end="url(#fa)"/>'
             f'<text class="dir-t" x="{n(cx + 16)}" y="{n(cy - 8)}">飞行方向</text>')
    lx = ox + size + 30
    legend = [('lod0', 'LOD0', '200 m 内 · 每 2 m 一格'), ('lod1', 'LOD1', '450 m 内 · 每 4 m 一格'),
              ('lod2', 'LOD2', '800 m 内 · 每 8 m 一格'), ('lod3', 'LOD3', '1.1 km 内 · 每 16 m 一格'),
              ('queued', '排队生成', '飞机前方刚进入视距的块'), ('unload', '准备卸载', '离开视距的块，再退 1 块就删掉')]
    leg = []
    for idx, (cls, name, sub) in enumerate(legend):
        y = oy + 8 + idx * 52
        leg.append(f'<rect class="{cls}" x="{lx}" y="{y}" width="18" height="18"/>')
        leg.append(f'<text class="leg" x="{lx + 28}" y="{y + 13}">{name}</text>')
        leg.append(f'<text class="leg-s" x="{lx + 28}" y="{y + 32}">{sub}</text>')
    sy = oy + size + 22
    scale = (f'<path class="scale" d="M{ox} {sy}v6h{px}v-6"/>'
             f'<text class="leg-s" x="{ox + px + 8}" y="{sy + 7}">128 m = 1 个地块</text>')
    w, h = lx + 250, oy + size + 44
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="飞机周围约 260 个地块按距离分四档精度，前方刚进入视距的块排队生成，后方离开视距的块被卸载" class="fig-svg">'
            '<defs><marker id="fa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            '<path d="M0 0L10 5L0 10z" class="arrowhead"/></marker></defs>'
            + ''.join(cells) + ''.join(marks) + ''.join(rings_svg) + plane + ''.join(leg) + scale + '</svg>')


# ---------------------------------------------------------------- hangar map
RIDGES = [  # x_lo, z_lo, x_hi, z_hi, basalt?  (measured from the v11 gameplay GLB)
    (-16.3, 100.3, 16.1, 113.8, 1), (17.4, 86.2, 45.5, 106.9, 0), (-63.9, 101.7, -32.4, 119.8, 0),
    (-57.3, 50.5, -19.9, 74.1, 1), (61.1, 49.6, 84.3, 72.3, 0), (36.8, 71.2, 60.0, 92.3, 0),
    (-27.4, 73.7, -6.3, 96.2, 1), (-71.5, 60.3, -45.9, 74.1, 0), (48.1, 54.2, 72.1, 69.6, 0),
    (42.6, 92.2, 76.8, 106.6, 1), (-48.2, 101.7, -27.1, 125.8, 0), (9.2, 51.9, 36.6, 67.2, 0),
    (-88.9, 59.4, -58.0, 85.8, 1), (-91.8, 96.1, -62.4, 118.2, 0), (24.1, 73.6, 54.4, 95.9, 0),
    (-49.1, 58.4, -19.5, 72.2, 1), (43.9, 60.0, 76.5, 75.7, 0), (49.1, 78.0, 79.8, 94.8, 0),
    (-4.6, 46.3, 28.0, 60.7, 1), (-30.3, 68.9, -11.6, 82.5, 0)]


def fig_hangar():
    s, mx, my = 1.3, 20, 16
    x0, x1, z0, z1 = -250.0, 250.0, -160.0, 290.0
    X = lambda x: mx + (x - x0) * s
    Y = lambda z: my + (z - z0) * s

    def rect(cls, xa, za, xb, zb, r=0.0, extra=''):
        return (f'<rect class="{cls}" x="{n(X(xa))}" y="{n(Y(za))}" width="{n((xb - xa) * s)}" '
                f'height="{n((zb - za) * s)}" rx="{n(r * s)}"{extra}/>')

    band = 90.0
    slab, flat = (-130, 25, 130, 175), (-38.5, -50.5, 38.5, 25)
    g = [rect('m-new', x0, z0, x1, z1)]
    for a in (slab, flat):
        g.append(rect('m-band', a[0] - band, a[1] - band, a[2] + band, a[3] + band, band))
    g.append(rect('m-flat', *flat))
    g.append(rect('m-slab', *slab))
    for xa, za, xb, zb, basalt in RIDGES:
        cx, cz = (xa + xb) / 2, (za + zb) / 2
        pts = [(cx, za), (xb, cz), (cx, zb), (xa, cz)]
        g.append(f'<polygon class="{"m-basalt" if basalt else "m-ridge"}" points="'
                 + ' '.join(f'{n(X(p[0]))},{n(Y(p[1]))}' for p in pts) + '"/>')
    g.append(rect('m-apron', -14, 30, 14, 46))
    g.append(rect('m-hangar', -18.5, -30.5, 18.5, 30.5))
    g.append(f'<line class="m-door" x1="{n(X(-10))}" y1="{n(Y(26.4))}" x2="{n(X(10))}" y2="{n(Y(26.4))}"/>')
    g.append(f'<line class="dir" x1="{n(X(0))}" y1="{n(Y(-12))}" x2="{n(X(0))}" y2="{n(Y(21))}" marker-end="url(#ha)"/>')

    def label(x, z, text, cls='m-t', anchor='middle'):
        return f'<text class="{cls}" x="{n(X(x))}" y="{n(Y(z))}" text-anchor="{anchor}">{text}</text>'
    g += [label(0, -2, '机库', 'm-t strong'),
          label(0, 150, '旧沙地平板 260 × 150 m · 保留'),
          label(0, 162, '20 座低多边形尖山也保留', 'm-s'),
          label(-44, -40, '平地区 · 机库外扩 20 m', 'm-s', 'end'),
          label(0, 232, '90 m 过渡带：从平地慢慢长成起伏地形', 'm-s'),
          label(-240, -145, '新地形 · 按种子生成，四周无限延伸', 'm-t', 'start'),
          label(18, 41, '门外 = +Z，起飞方向', 'm-s', 'start')]
    for ax_, az_, bx, bz in [(0, 262, 0, 284), (236, 60, 248, 60), (-236, 60, -248, 60), (0, -128, 0, -152)]:
        g.append(f'<line class="out" x1="{n(X(ax_))}" y1="{n(Y(az_))}" x2="{n(X(bx))}" y2="{n(Y(bz))}" marker-end="url(#ha)"/>')
    sy = Y(z1) + 18
    g.append(f'<path class="scale" d="M{n(X(x0))} {n(sy)}v6h{n(100 * s)}v-6"/>'
             f'<text class="leg-s" x="{n(X(x0) + 100 * s + 8)}" y="{n(sy + 7)}">100 m</text>')
    w, h = X(x1) + mx, sy + 20
    return (f'<svg viewBox="0 0 {n(w)} {n(h)}" role="img" aria-label="俯视图：机库和门外旧沙地保持原样，四周先压平，再经 90 米过渡带接上新生成的地形" class="fig-svg">'
            '<defs><marker id="ha" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            '<path d="M0 0L10 5L0 10z" class="arrowhead"/></marker></defs>' + ''.join(g) + '</svg>')


# ---------------------------------------------------------------- landform profiles
def dune(u):
    p = u / 90 + 0.35 * math.sin(u / 140)
    f = p - math.floor(p)
    prof = smoothstep(0, 0.75, f) if f < 0.75 else 1 - smoothstep(0.75, 1, f)
    return prof * 12 * (0.75 + 0.25 * math.sin(u / 230))


def mesa(u):
    m = max(1.5 + 1.4 * math.sin(u / 260) + 0.45 * math.sin(u / 97 + 1), 0)
    lv = math.floor(m)
    return (lv + smoothstep(0.8, 1, m - lv)) * 18


def crater(u):
    d = abs(u) / 120
    shape = smin(d * d - 1, 0.35 * min(d - 1.7, 0) ** 2, 0.25)
    return -smin(-shape, 0.55, 0.25) * 36


def canyon(u):
    return 2 * math.sin(u / 50) - 45 * (1 - smoothstep(35, 75, abs(u - 300)))


def mountain(u):
    r = 1 - abs(0.8 * math.sin(u / 600 + 0.3) + 0.35 * math.sin(u / 210 + 1.1) + 0.15 * math.sin(u / 80 + 2))
    return max(r, 0) ** 2 * 180


PROFILES = [  # key, fn, u range, y range, tick heights
    ('dune', dune, (0, 360), (-2, 16), (0, 12)),
    ('mesa', mesa, (0, 1200), (-4, 68), (0, 54)),
    ('crater', crater, (-240, 240), (-26, 10), (-20, 0, 5)),
    ('canyon', canyon, (0, 600), (-52, 8), (-45, 0)),
    ('mountain', mountain, (0, 3000), (-8, 200), (0, 180))]


def fig_profile(key, fn, ur, yr, ticks):
    W, H, L, R, T, B = 300, 124, 40, 292, 10, 100
    sx = (R - L) / (ur[1] - ur[0])
    sy = (B - T) / (yr[1] - yr[0])
    pts = []
    for k in range(241):
        u = ur[0] + (ur[1] - ur[0]) * k / 240
        pts.append((L + (u - ur[0]) * sx, B - (fn(u) - yr[0]) * sy))
    line = ' '.join(f'{n(x)},{n(y)}' for x, y in pts)
    area = f'M{L},{B} L' + line + f' L{R},{B} Z'
    g = [f'<path class="pf-fill" d="{area}"/>', f'<polyline class="pf-line" points="{line}"/>']
    for t in ticks:
        y = B - (t - yr[0]) * sy
        g.append(f'<line class="pf-grid" x1="{L}" y1="{n(y)}" x2="{R}" y2="{n(y)}"/>')
        g.append(f'<text class="pf-t" x="{L - 5}" y="{n(y + 3.5)}" text-anchor="end">{t:+d} m</text>'.replace('+0 m', '0 m'))
    span = ur[1] - ur[0]
    bar = 100 if span <= 600 else (200 if span <= 1500 else 500)
    g.append(f'<path class="scale" d="M{L} {B + 10}v5h{n(bar * sx)}v-5"/>'
             f'<text class="pf-t" x="{n(L + bar * sx + 6)}" y="{B + 16}">{bar} m</text>')
    ex = sy / sx
    g.append(f'<text class="pf-t" x="{R}" y="{B + 16}" text-anchor="end">纵向放大 ×{ex:.0f}</text>')
    return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{key} 剖面" class="pf-svg">' + ''.join(g) + '</svg>'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'chunks.svg').write_text(fig_chunks(), encoding='utf-8')
    (OUT / 'hangar.svg').write_text(fig_hangar(), encoding='utf-8')
    for key, fn, ur, yr, ticks in PROFILES:
        (OUT / f'pf_{key}.svg').write_text(fig_profile(key, fn, ur, yr, ticks), encoding='utf-8')
    print('figures:', sorted(p.name for p in OUT.iterdir()))


if __name__ == '__main__':
    main()
