"""Read PNG patches so review decisions rest on numbers, not on how a dark image
looks next to a bright one."""
import sys, struct, zlib
from pathlib import Path
import numpy as np


def read_png(p):
    d = p.read_bytes(); pos = 8; w = h = None; idat = b''; bitd = 8; ctype = 2
    while pos < len(d):
        ln = struct.unpack('>I', d[pos:pos + 4])[0]; tag = d[pos + 4:pos + 8]
        body = d[pos + 8:pos + 8 + ln]
        if tag == b'IHDR': w, h, bitd, ctype = struct.unpack('>IIBB', body[:10])
        elif tag == b'IDAT': idat += body
        pos += 12 + ln
    ch = {0: 1, 2: 3, 4: 2, 6: 4}[ctype]; bpp = ch * (bitd // 8)
    raw = np.frombuffer(zlib.decompress(idat), np.uint8)
    st = w * bpp
    out = np.zeros((h, st), np.int16); prev = np.zeros(st, np.int16); i = 0
    for y in range(h):
        f = raw[i]; i += 1
        line = raw[i:i + st].astype(np.int16).copy(); i += st
        if f == 1:
            for x in range(bpp, st): line[x] = (line[x] + line[x - bpp]) & 255
        elif f == 2: line = (line + prev) & 255
        elif f == 3:
            for x in range(st):
                a = line[x - bpp] if x >= bpp else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 255
        elif f == 4:
            for x in range(st):
                a = int(line[x - bpp]) if x >= bpp else 0
                b = int(prev[x]); c = int(prev[x - bpp]) if x >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 255
        out[y] = line; prev = line
    return (out.reshape(h, w, bpp)[:, :, :3].astype(np.float32)) / 255.0


def srgb_to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def sat(rgb):
    mx, mn = rgb.max(), rgb.min()
    return 0.0 if mx <= 1e-6 else (mx - mn) / mx


if __name__ == '__main__':
    a = ARG = sys.argv[1:]
    shot = a[0]; y0, y1, x0, x1 = (int(v) for v in a[1:5])
    base = Path(__file__).resolve().parents[1] / 'renders/preview'
    for tag in ('v08', 'v10'):
        p = base / tag / f'{shot}.png'
        if not p.exists():
            print(f'{tag}: missing'); continue
        img = read_png(p)[y0:y1, x0:x1]
        m = img.mean(axis=(0, 1))
        lin = srgb_to_linear(m)
        print(f'  {tag} {shot}[{y0}:{y1},{x0}:{x1}] sRGB={m.round(3)} lin={lin.round(4)} '
              f'lum={float(0.2126*lin[0]+0.7152*lin[1]+0.0722*lin[2]):.4f} sat={sat(m):.3f}')
