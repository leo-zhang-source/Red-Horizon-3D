import sys, struct, zlib
from pathlib import Path
import numpy as np
B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B / 'scripts'))
from make_textures import write_png

def read_png(p):
    d = p.read_bytes(); pos = 8; w = h = None; idat = b''
    while pos < len(d):
        ln = struct.unpack('>I', d[pos:pos + 4])[0]; tag = d[pos + 4:pos + 8]
        body = d[pos + 8:pos + 8 + ln]
        if tag == b'IHDR': w, h = struct.unpack('>II', body[:8])
        elif tag == b'IDAT': idat += body
        pos += 12 + ln
    raw = zlib.decompress(idat); out = np.zeros((h, w, 3), np.uint8); st = w * 3
    for y in range(h):
        out[y] = np.frombuffer(raw[y * (st + 1) + 1:(y + 1) * (st + 1)], np.uint8).reshape(w, 3)
    return out.astype(np.float32) / 255.0

names = ['concrete', 'paintedmetal', 'baremetal', 'rustymetal', 'wallpanel', 'rubber', 'marsdust', 'glassgrime']
T = 256
rows = []
for kind in ('albedo', 'orm', 'normal'):
    row = []
    for n in names:
        p = B / 'textures' / f'{n}_{kind}.png'
        if not p.exists(): row.append(np.zeros((T, T, 3), np.float32)); continue
        a = read_png(p); s = a.shape[0] // T
        row.append(a[::s, ::s][:T, :T])
    rows.append(np.concatenate(row, 1))
write_png(B / 'renders/concept/00_texture_contact_sheet.png', np.concatenate(rows, 0))
print('sheet ok')
