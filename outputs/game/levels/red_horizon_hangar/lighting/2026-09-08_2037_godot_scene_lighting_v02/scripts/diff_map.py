"""Block-wise difference against the Cycles reference: find where the render is wrong."""
import sys
from PIL import Image, ImageDraw

ref = Image.open(sys.argv[1]).convert('RGB')
god = Image.open(sys.argv[2]).convert('RGB')
if god.size != ref.size:
    god = god.resize(ref.size)
BW = 80
W, H = ref.size
blocks = []
for y in range(0, H - BW + 1, BW):
    for x in range(0, W - BW + 1, BW):
        box = (x, y, x + BW, y + BW)
        a = ref.crop(box).resize((1, 1), Image.BOX).getpixel((0, 0))
        b = god.crop(box).resize((1, 1), Image.BOX).getpixel((0, 0))
        d = [b[i] - a[i] for i in range(3)]
        blocks.append((sum(abs(v) for v in d) / 3, x, y, a, b, d))
blocks.sort(reverse=True)
print('%-12s %-18s %-18s %-18s %s' % ('位置', 'Blender', 'Godot', '偏差', '判读'))
for err, x, y, a, b, d in blocks[:12]:
    if b[0] > 200 and a[0] < 140:
        tag = '过曝/漏光'
    elif sum(b) < sum(a) - 90:
        tag = '偏暗(缺间接光)'
    elif d[2] > 20 and d[0] < 5:
        tag = '偏冷'
    else:
        tag = ''
    print('(%4d,%4d) %-18s %-18s %-18s %s' % (x, y, str(a), str(b), str(tuple(d)), tag))
# heat map so the problem areas are visible at a glance
out = god.copy()
dr = ImageDraw.Draw(out, 'RGBA')
for err, x, y, a, b, d in blocks:
    if err > 45:
        dr.rectangle((x, y, x + BW, y + BW), outline=(255, 0, 0, 255), width=2)
    elif err > 28:
        dr.rectangle((x, y, x + BW, y + BW), outline=(255, 190, 0, 180), width=1)
out.save(sys.argv[3])
print('\n热区图 ->', sys.argv[3])
