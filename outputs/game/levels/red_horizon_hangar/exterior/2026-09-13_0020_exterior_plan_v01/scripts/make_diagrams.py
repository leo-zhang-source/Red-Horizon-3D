#!/usr/bin/env python3
"""To-scale SVG figures for previews/plan_explained.html.

Shapes use the same constants as scripts/concept_arch_a.gd (Godot metres, front view looking -Z).
Colours come from CSS classes defined in the page, so both themes work.
Writes previews/fig_front.svg (front elevation, numbered to the page legend) and
previews/fig_option_{a,b,c}.svg (roof options at one shared scale).
"""
from pathlib import Path
import math

BATCH = Path(__file__).resolve().parents[1]
OUT = BATCH / 'previews'

WALL_X, SKIN, EAVE_Y, RISE, OVER_SIDE, SHELL_T = 18.44, 0.06, 15.32, 6.0, 0.8, 0.35
OLD_TOP = 15.24
DOOR_X, DOOR_TOP, JAMB_X, HEADER_TOP, WALL_TOP, PLINTH_TOP = 10.0, 10.2, 11.4, 13.0, 14.9, 1.2
SKIN_X = WALL_X + SKIN
HALF = SKIN_X + OVER_SIDE
R = (HALF ** 2 + RISE ** 2) / (2 * RISE)
CY = EAVE_Y + RISE - R
CROWN = CY + R + SHELL_T


def arch_y(x):
    return CY + math.sqrt(max(R * R - x * x, 0.0))


def frange(a, b, step):
    v = a
    while v < b:
        yield v
        v += step


class Fig:
    def __init__(self, scale, ox, oy):
        self.s, self.ox, self.oy, self.parts = scale, ox, oy, []

    def X(self, x):
        return round(self.ox + x * self.s, 1)

    def Y(self, y):
        return round(self.oy - y * self.s, 1)

    def rect(self, cls, x0, x1, y0, y1):
        x, w = self.X(min(x0, x1)), round(abs(x1 - x0) * self.s, 1)
        y, h = self.Y(max(y0, y1)), round(abs(y1 - y0) * self.s, 1)
        self.parts.append(f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}"/>')

    def poly(self, cls, pts):
        coords = ' '.join(f'{self.X(x)},{self.Y(y)}' for x, y in pts)
        self.parts.append(f'<polygon class="{cls}" points="{coords}"/>')

    def line(self, cls, x0, y0, x1, y1):
        self.parts.append(f'<line class="{cls}" x1="{self.X(x0)}" y1="{self.Y(y0)}" x2="{self.X(x1)}" y2="{self.Y(y1)}"/>')

    def text(self, cls, x, y, s, anchor='middle'):
        self.parts.append(f'<text class="{cls}" x="{self.X(x)}" y="{self.Y(y)}" text-anchor="{anchor}">{s}</text>')

    def circle(self, cls, x, y, r_px):
        self.parts.append(f'<circle class="{cls}" cx="{self.X(x)}" cy="{self.Y(y)}" r="{r_px}"/>')

    def marker(self, n, x, y):
        self.parts.append(f'<g class="mk"><circle cx="{self.X(x)}" cy="{self.Y(y)}" r="11"/>'
                          f'<text x="{self.X(x)}" y="{round(self.Y(y) + 4.2, 1)}" text-anchor="middle">{n}</text></g>')

    def svg(self, w, h, label, cls):
        return (f'<svg class="{cls}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}" '
                f'xmlns="http://www.w3.org/2000/svg">' + ''.join(self.parts) + '</svg>\n')


def arch_band(f, cls, inner, outer, n=72):
    xs = [-HALF + 2 * HALF * i / n for i in range(n + 1)]
    f.poly(cls, [(x, arch_y(x) + outer) for x in xs] + [(x, arch_y(x) + inner) for x in reversed(xs)])


def gable(f, n=48):
    xs = [-SKIN_X + 2 * SKIN_X * i / n for i in range(n + 1)]
    f.poly('g-clad', [(-SKIN_X, WALL_TOP - 0.02)] + [(x, arch_y(x)) for x in xs] + [(SKIN_X, WALL_TOP - 0.02)])


def front():
    f = Fig(17, 510, 590)
    f.parts.append('<defs><pattern id="hz" width="9" height="9" patternUnits="userSpaceOnUse" '
                   'patternTransform="rotate(45)"><rect class="hz-a" width="4.5" height="9"/>'
                   '<rect class="hz-b" x="4.5" width="4.5" height="9"/></pattern></defs>')
    # Set-back items first: flood-light masts, roof plant, mast, east workshop, west airlock.
    for sx in (-1, 1):
        f.rect('g-far', sx * 27 - 0.2, sx * 27 + 0.2, 0, 13.7)
        f.rect('g-steel', sx * 27 - 1.0, sx * 27 + 1.0, 13.7, 14.4)
        f.rect('g-lamp', sx * 27 - 0.9, sx * 27 + 0.9, 13.55, 13.72)
    mb = arch_y(8) + SHELL_T
    f.rect('g-far', -8.18, -7.82, mb - 1.0, mb + 9.0)
    f.poly('g-far', [(-9.5, mb + 6.4), (-6.9, mb + 6.4), (-7.9, mb + 5.8), (-8.5, mb + 5.8)])
    f.circle('g-beacon', -8, mb + 9.25, 4)
    for ux in (-7.5, 7.5):
        base = arch_y(abs(ux) + 1.5) + SHELL_T - 0.05
        f.rect('g-far', ux - 1.5, ux + 1.5, base - 0.8, base + 1.9)
    f.rect('g-far', 18.8, 26.5, 0, 7.0)
    f.rect('g-roof', 18.6, 26.9, 7.0, 7.45)
    for wx in (21.0, 24.4):
        f.rect('g-win', wx - 1.0, wx + 1.0, 3.4, 4.8)
    f.rect('g-door', 22.2, 23.6, 0, 2.4)
    f.rect('g-far', -22.2, -18.8, 0, 3.8)
    f.rect('g-roof', -22.45, -18.8, 3.8, 4.1)
    f.circle('g-amber', -20.5, 3.35, 3)
    # Facade.
    for sx in (-1, 1):
        f.rect('g-plinth', sx * JAMB_X, sx * (SKIN_X + 0.3), -0.1, PLINTH_TOP)
        f.rect('g-clad', sx * JAMB_X, sx * SKIN_X, PLINTH_TOP, WALL_TOP)
    f.rect('g-clad', -JAMB_X, JAMB_X, HEADER_TOP, WALL_TOP)
    gable(f)
    for x in frange(-SKIN_X + 0.45, SKIN_X, 0.9):
        f.line('g-rib', x, WALL_TOP, x, arch_y(x) - 0.05)
        if abs(x) > JAMB_X + 0.1:
            f.line('g-rib', x, PLINTH_TOP, x, WALL_TOP)
        elif abs(x) < JAMB_X - 0.1:
            f.line('g-rib', x, HEADER_TOP, x, WALL_TOP)
    for sx in (-1, 1):
        f.rect('g-accent', sx * JAMB_X, sx * SKIN_X, 4.4, 5.0)
        f.rect('g-steel', sx * (SKIN_X - 0.05), sx * (SKIN_X + 0.31), PLINTH_TOP, arch_y(SKIN_X))
    f.rect('g-door', -DOOR_X, DOOR_X, 0, DOOR_TOP)
    for k in range(4):
        f.rect('g-doorpanel', -DOOR_X + 0.25, DOOR_X - 0.25, 6.9 + k * 0.8, 7.55 + k * 0.8)
    for sx in (-1, 1):
        f.rect('g-steel', sx * DOOR_X, sx * JAMB_X, 0, DOOR_TOP)
        f.rect('g-hz', sx * DOOR_X, sx * JAMB_X, 0, 2.4)
    f.rect('g-steel', -JAMB_X, JAMB_X, DOOR_TOP, HEADER_TOP)
    f.rect('g-hz', -DOOR_X, DOOR_X, DOOR_TOP, DOOR_TOP + 0.55)
    for x in (-6.5, 0.0, 6.5):
        f.rect('g-steel', x - 0.7, x + 0.7, 9.85, DOOR_TOP)
        f.rect('g-lamp', x - 0.6, x + 0.6, 9.74, 9.86)
    f.text('g-hdr', 0, 11.35, 'RED HORIZON · ARES FLIGHT OPS')
    f.text('g-doort', 0, 4.4, '大门 20 × 10.2 m')
    arch_band(f, 'g-accent', -0.7, SHELL_T + 0.3)
    f.text('g-num', 0, 15.95, '07')
    for sx in (-1, 1):
        f.circle('g-beacon', sx * HALF, EAVE_Y + 0.55, 4)
    f.circle('g-beacon', 0, CROWN + 0.6, 4)
    # Reference: where the old flat roof ended.
    f.line('g-old', -WALL_X, OLD_TOP, WALL_X, OLD_TOP)
    f.text('g-lbl', -20.3, OLD_TOP - 0.25, '原平顶 15.2 m', anchor='end')
    f.text('g-lbl', HALF + 0.7, EAVE_Y + 0.3, '檐口 15.3 m', anchor='start')
    f.text('g-lbl', 2.3, CROWN + 1.3, f'屋脊 {CROWN:.1f} m', anchor='start')
    # Ground, scale ruler and span.
    f.line('g-ground', -29.5, 0, 29.5, 0)
    f.line('g-dim', 29.4, 0, 29.4, 30)
    for v in range(0, 31, 5):
        f.line('g-dim', 29.4, v, 29.9, v)
        f.text('g-dimt', 30.2, v - 0.28, f'{v} m' if v == 30 else f'{v}', anchor='start')
    f.line('g-dim', -HALF, -1.5, HALF, -1.5)
    for sx in (-1, 1):
        f.line('g-dim', sx * HALF, -1.0, sx * HALF, -2.0)
    f.text('g-dimt', 0, -2.55, f'拱跨 {2 * HALF:.1f} m（原墙宽 {2 * WALL_X:.1f} m）')
    for n, (x, y) in enumerate([
        (-12.0, arch_y(-12.0) + 1.9),    # 1 arched roof
        (15.2, arch_y(15.2) - 1.5),      # 2 fascia
        (4.9, 18.4),                     # 3 07
        (-8.6, 11.6),                    # 4 header + floods
        (-10.7, 3.6),                    # 5 hazard jambs
        (15.0, 8.4),                     # 6 cladding + band
        (15.0, 0.55),                    # 7 plinth
        (HALF + 1.0, EAVE_Y + 2.2),      # 8 obstruction lights
        (-8.0, mb + 10.9),               # 9 comms mast
        (22.7, 6.0),                     # 10 east workshop
        (-20.5, 5.6),                    # 11 west airlock
        (-27.0, 16.0),                   # 12 flood-light mast
    ], start=1):
        f.marker(n, x, y)
    return f.svg(1060, 640, '方案 A 正立面，按比例绘制', 'fig-svg')


def option(kind):
    f = Fig(4.4, 165, 168)
    f.line('g-ground', -36, 0, 36, 0)
    if kind == 'a':
        f.rect('g-clad', -SKIN_X, SKIN_X, 0, WALL_TOP)
        gable(f)
        arch_band(f, 'g-accent', -0.7, SHELL_T + 0.3)
        f.rect('g-door', -DOOR_X, DOOR_X, 0, DOOR_TOP)
        f.rect('g-steel', -JAMB_X, JAMB_X, DOOR_TOP, HEADER_TOP)
        f.text('g-lbl', 0, CROWN + 1.6, f'屋脊 {CROWN:.1f} m')
    elif kind == 'b':
        f.rect('g-clad', -SKIN_X, SKIN_X, 0, 16.5)
        f.rect('g-steel', -SKIN_X - 0.1, SKIN_X + 0.1, 16.2, 16.5)
        f.rect('g-steel', -14.0, 14.0, 10.2, 19.0)
        for sx in (-1, 1):
            f.rect('g-steel', sx * 12.0, sx * 14.0, 0, 19.0)
        f.rect('g-hz', -DOOR_X, DOOR_X, DOOR_TOP, DOOR_TOP + 0.6)
        f.rect('g-door', -DOOR_X, DOOR_X, 0, DOOR_TOP)
        f.text('g-lbl', 0, 20.3, '门头 19 m')
    else:
        a, b = 26.0, 22.0
        ts = [math.pi * i / 72 for i in range(73)]
        f.poly('g-concrete', [(a * math.cos(t), b * math.sin(t)) for t in ts])
        for sx in (-1, 1):
            side = [(sx * a * math.cos(t), b * math.sin(t)) for t in ts if b * math.sin(t) <= 9.2 and sx * math.cos(t) > 0]
            side.sort(key=lambda p: p[1])
            f.poly('g-berm', [(sx * 34.0, 0.0)] + side[::-1] + [(sx * a, 0.0)])
        f.rect('g-door', -DOOR_X, DOOR_X, 0, DOOR_TOP)
        f.rect('g-steel', -JAMB_X, JAMB_X, DOOR_TOP, HEADER_TOP)
        f.text('g-lbl', 0, b + 1.6, '宽 52 m · 高 22 m')
    f.rect('g-oldbox', -WALL_X, WALL_X, 0, OLD_TOP)
    names = {'a': '方案 A 拱顶', 'b': '方案 B 平顶加高门头', 'c': '方案 C 火星掩体'}
    return f.svg(330, 186, names[kind] + '，虚线为现有机库轮廓', 'opt-svg')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'fig_front.svg').write_text(front(), encoding='utf-8')
    for k in 'abc':
        (OUT / f'fig_option_{k}.svg').write_text(option(k), encoding='utf-8')
    print(f'arch radius {R:.2f} m, centre y {CY:.2f}, crown top {CROWN:.2f} m, soffit at wall {arch_y(SKIN_X):.2f} m')


if __name__ == '__main__':
    main()
