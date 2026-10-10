#!/usr/bin/env python3
"""Measure screenshot regions instead of judging dark renders by eye.

Usage: sample_render.py <png> name:x0,y0,x1,y1 [name:x0,y0,x1,y1 ...]
Prints JSON per region: mean sRGB (0-1), mean linear RGB, relative luminance (linear), HSV saturation.
"""
import json
import sys

import numpy as np
from PIL import Image


def stats(img, box):
    x0, y0, x1, y1 = box
    px = np.asarray(img.crop((x0, y0, x1, y1)).convert('RGB')).astype(np.float64) / 255.0
    flat = px.reshape(-1, 3)
    lin = np.where(flat <= 0.04045, flat / 12.92, ((flat + 0.055) / 1.055) ** 2.4)
    mx, mn = flat.max(axis=1), flat.min(axis=1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0.0)
    lum = lin[:, 0] * 0.2126 + lin[:, 1] * 0.7152 + lin[:, 2] * 0.0722
    return {
        'srgb': [round(v, 4) for v in flat.mean(axis=0)],
        'linear': [round(v, 4) for v in lin.mean(axis=0)],
        'luminance': round(float(lum.mean()), 4),
        'saturation': round(float(sat.mean()), 4),
        'pixels': int(flat.shape[0]),
    }


def main():
    img = Image.open(sys.argv[1])
    out = {'image': sys.argv[1], 'size': img.size, 'regions': {}}
    for spec in sys.argv[2:]:
        name, coords = spec.split(':')
        out['regions'][name] = stats(img, [int(v) for v in coords.split(',')])
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
