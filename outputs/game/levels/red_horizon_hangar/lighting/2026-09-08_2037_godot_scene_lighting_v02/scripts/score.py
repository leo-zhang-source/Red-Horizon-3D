"""Mean absolute sRGB error between a Godot capture and the Cycles reference."""
import sys
from PIL import Image
REGIONS = {'前景地面': (300, 850, 700, 960), '中景地面': (600, 700, 1000, 780),
           '后墙': (380, 300, 470, 430), '机身红': (820, 545, 930, 600),
           '天花桁架': (400, 30, 900, 120), 'OPS 玻璃': (1000, 350, 1120, 420),
           '楼梯黄': (270, 560, 400, 700),
           '标线前景': (250, 800, 700, 850), '标线中景': (600, 700, 1100, 745)}
def px(p):
    im = Image.open(p).convert('RGB')
    return {k: im.crop(r).resize((1, 1), Image.BOX).getpixel((0, 0)) for k, r in REGIONS.items()}
a, b = px(sys.argv[1]), px(sys.argv[2])
err = sum(abs(a[k][i] - b[k][i]) for k in REGIONS for i in range(3)) / (3 * len(REGIONS))
print('%.2f' % err)
