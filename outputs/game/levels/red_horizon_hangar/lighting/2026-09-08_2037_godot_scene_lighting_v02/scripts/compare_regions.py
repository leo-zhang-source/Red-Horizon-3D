"""Region-mean comparison between the Blender Cycles reference and a Godot capture."""
import sys
from PIL import Image

REGIONS = {
    '前景地面':   (300, 850, 700, 960),
    '中景地面':   (600, 700, 1000, 780),
    '后墙':       (380, 300, 470, 430),
    '机身红':     (820, 545, 930, 600),
    '天花桁架':   (400,  30, 900, 120),
    'OPS 玻璃':   (1000, 350, 1120, 420),
    '楼梯黄':     (270, 560, 400, 700),
    '标线前景':   (250, 800, 700, 850),
    '标线中景':   (600, 700, 1100, 745),
}

def stats(path):
    im = Image.open(path).convert('RGB')
    return im, {k: tuple(round(c) for c in
                         im.crop(r).resize((1, 1), Image.BOX).getpixel((0, 0)))
                for k, r in REGIONS.items()}

ref_p, god_p = sys.argv[1], sys.argv[2]
_, ref = stats(ref_p)
_, god = stats(god_p)
print('%-12s %-18s %-18s %s' % ('区域', 'Blender Cycles', 'Godot', '偏差 (G-B)'))
for k in REGIONS:
    r, g = ref[k], god[k]
    d = tuple(g[i] - r[i] for i in range(3))
    flag = '  <<<' if max(abs(x) for x in d) > 45 else ''
    print('%-12s %-18s %-18s %-18s%s' % (k, str(r), str(g), str(d), flag))
# Overall warmth: R-B difference tells us how orange the image is.
rw = sum(ref[k][0] - ref[k][2] for k in REGIONS) / len(REGIONS)
gw = sum(god[k][0] - god[k][2] for k in REGIONS) / len(REGIONS)
rl = sum(sum(ref[k]) / 3 for k in REGIONS) / len(REGIONS)
gl = sum(sum(god[k]) / 3 for k in REGIONS) / len(REGIONS)
print('\n平均亮度  Blender %.1f  Godot %.1f  (比值 %.2f)' % (rl, gl, gl / max(rl, 1)))
print('暖偏 R-B  Blender %.1f  Godot %.1f' % (rw, gw))
