"""Bake the v10 surface-class texture set to PNG.

Eight classes cover all 39 scene materials.  Each class ships an albedo grime map
(multiplied against the material's own colour, so one image serves many materials),
a metal/rough map packed the way glTF wants it, and where it matters a normal map.

Albedo maps sit around 0.80 mean rather than 1.0: that headroom is what lets a
scratch or a clean patch read as *brighter* than its dirty surroundings.  The
material's base colour is scaled back up by BRIGHT_COMP in the aging pass.
"""
import sys, zlib, struct, json
from functools import partial
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from texlib import (fbm, ridged, drips, blotches, scratches, speckle, cracks,
                    height_to_normal, norm01, smoothstep, patch_mask, hairlines)

OUT = Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else \
      Path(__file__).resolve().parents[1] / 'textures'
OUT.mkdir(parents=True, exist_ok=True)

RUST = np.array([1.00, 0.62, 0.42], np.float32)   # multiply tint -> oxide brown
DUST = np.array([1.00, 0.86, 0.68], np.float32)   # Mars fines settling on things
OIL  = np.array([0.55, 0.52, 0.50], np.float32)


def write_png(path, arr):
    """8-bit RGB PNG, no dependencies."""
    a = np.clip(arr, 0, 1)
    if a.ndim == 2:
        a = np.repeat(a[..., None], 3, -1)
    a = (a * 255.0 + 0.5).astype(np.uint8)
    h, w, _ = a.shape
    raw = b''.join(b'\x00' + a[y].tobytes() for y in range(h))
    def chunk(tag, data):
        c = tag + data
        return struct.pack('>I', len(data)) + c + struct.pack('>I', zlib.crc32(c))
    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 6))
           + chunk(b'IEND', b''))
    path.write_bytes(png)
    return path.stat().st_size


def tint(base, mask, colour, strength=1.0):
    """Multiply `colour` into `base` where `mask` is hot."""
    m = (np.clip(mask, 0, 1) * strength)[..., None]
    return base * (1.0 - m) + base * colour[None, None, :] * m


def darken(base, mask, amount):
    return base * (1.0 - np.clip(mask, 0, 1)[..., None] * amount)


def lighten(base, mask, amount):
    m = np.clip(mask, 0, 1)[..., None] * amount
    return base + (1.0 - base) * m


def orm(rough, metal, ao=None):
    """glTF packs roughness in G and metalness in B; R is free so AO rides there."""
    return np.stack([np.ones_like(rough) if ao is None else ao,
                     np.clip(rough, 0, 1), np.clip(metal, 0, 1)], -1)


# --------------------------------------------------------------- classes
# Art direction: weathering is *low contrast at texel scale and clustered at metre
# scale*.  A coarse mask decides where a surface is dirty at all; the fine mask only
# decides the shape of the dirt inside those zones.  Uniform sprinkling is what made
# the first pass read as camouflage.

def cls_concrete(S, rng):
    coarse = fbm(S, rng, 4, 3, 0.5)
    grain = fbm(S, rng, 6, 24, 0.55)
    a = np.repeat((0.90 + 0.055 * norm01(grain) - 0.05 * norm01(coarse))[..., None], 3, -1)
    a = lighten(a, speckle(S, rng, 0.0018, 1.1) * 0.7, 0.10)        # exposed aggregate
    a = darken(a, speckle(S, rng, 0.0010, 0.9), 0.09)               # air voids
    crk = hairlines(S, rng, 11, 0.0009, 0.06)
    a = darken(a, crk, 0.20)
    oil = patch_mask(S, rng, 0.035, 6, 0.20, modulate=coarse, mod_bias=0.7)
    a = darken(a, oil, 0.20)
    a = tint(a, oil * 0.55, OIL, 1.0)
    dust = patch_mask(S, rng, 0.30, 4, 0.30)
    a = tint(a, dust * 0.45, DUST, 1.0)
    a = darken(a, scratches(S, rng, 40, 4.0) * 0.35, 0.14)          # tyre scuffs
    h = 0.45 * norm01(grain) + 0.5 * speckle(S, rng, 0.0018, 1.1) - 0.55 * crk
    r = 0.92 + 0.06 * norm01(grain) - 0.10 * oil
    return a, orm(r, np.zeros((S, S), np.float32)), height_to_normal(h, 0.75)


def cls_paintedmetal(S, rng, wear=1.0, soft=0.06):
    """`wear` scales only the damage layers, not the base paint, so a low-wear
    variant stays the same colour and roughness family as the worn one - the
    aircraft and the service arm are in service, the hangar around them is not."""
    coarse = fbm(S, rng, 4, 3, 0.5)
    mottle = fbm(S, rng, 5, 9, 0.5)
    a = np.repeat((0.93 + 0.05 * norm01(mottle))[..., None], 3, -1)
    # Chipping concentrates where the coarse field is hot: edges and handled zones.
    # A low-wear surface needs soft-edged mottling, not faint hard-edged chips:
    # scaling a crisp chip mask down just makes pale peeling-paint shapes.
    chip = patch_mask(S, rng, 0.055, 13, soft, 5, modulate=coarse, mod_bias=0.55) * wear
    edge = smoothstep(0.60, 0.95, scratches(S, rng, 70, 6.0)) * wear
    bare = np.clip(chip + edge * 0.55, 0, 1)
    a = darken(a, bare, 0.20)
    # Rust haloes the chips rather than living on its own.
    halo = patch_mask(S, rng, 0.11, 13, max(0.20, soft), 5,
                      modulate=chip + coarse * 0.4, mod_bias=0.6) * wear
    a = tint(a, np.clip(halo * 0.45 + chip * 0.30, 0, 1), RUST, 1.0)
    a = darken(a, halo, 0.06)
    a = darken(a, drips(S, rng, 9, 0.26, 0.006) * 0.5 * wear, 0.15)
    a = tint(a, patch_mask(S, rng, 0.35, 4, 0.30) * 0.32 * (0.45 + 0.55 * wear), DUST, 1.0)
    a = darken(a, speckle(S, rng, 0.0008, 0.9) * wear, 0.13)
    h = -0.8 * chip - 0.3 * edge + 0.2 * norm01(mottle) - 0.35 * halo
    r = 0.42 + 0.22 * norm01(mottle) + 0.30 * bare + 0.28 * halo
    m = np.clip(bare * 0.6 - halo * 0.45, 0, 1)
    return a, orm(r, m), height_to_normal(h, 1.0)


def cls_baremetal(S, rng, wear=1.0, soft=0.20):
    coarse = fbm(S, rng, 4, 3, 0.5)
    brush = fbm(S, rng, 5, 16, 0.55, aniso=10.0)
    a = np.repeat((0.82 + 0.10 * norm01(brush))[..., None], 3, -1)
    sc = scratches(S, rng, 110, 8.0) * wear
    a = lighten(a, sc * 0.8, 0.18)                                   # rubbed clean
    grime = patch_mask(S, rng, 0.40, 5, 0.35, modulate=coarse,
                       mod_bias=0.5) * (0.40 + 0.60 * wear)
    a = darken(a, grime, 0.20)
    rustp = patch_mask(S, rng, 0.045, 11, soft, 5, modulate=coarse, mod_bias=0.85) * wear
    a = tint(a, rustp * 0.55, RUST, 1.0)
    a = darken(a, rustp, 0.06)
    a = darken(a, drips(S, rng, 12, 0.30, 0.006) * 0.7 * wear, 0.20)
    a = darken(a, speckle(S, rng, 0.0012, 1.0) * wear, 0.12)
    h = 0.25 * norm01(brush) + 0.14 * sc - 0.9 * rustp - 0.4 * speckle(S, rng, 0.0012, 1.0) * wear
    r = 0.32 + 0.16 * norm01(brush) + 0.30 * grime + 0.42 * rustp - 0.14 * sc
    m = np.clip(0.96 - rustp * 0.85 - grime * 0.15, 0, 1)
    return a, orm(r, m), height_to_normal(h, 0.9)


def cls_rustymetal(S, rng):
    coarse = fbm(S, rng, 4, 4, 0.5)
    fine = fbm(S, rng, 5, 12, 0.55)
    a = np.repeat((0.78 + 0.16 * norm01(fine))[..., None], 3, -1)
    heavy = patch_mask(S, rng, 0.55, 6, 0.30, modulate=coarse, mod_bias=0.6)
    a = tint(a, np.clip(heavy * 0.9 + 0.25, 0, 1), RUST, 1.0)
    a = darken(a, heavy, 0.18)
    pit = speckle(S, rng, 0.0045, 1.6)
    a = darken(a, pit, 0.34)
    a = darken(a, drips(S, rng, 16, 0.40, 0.008), 0.24)
    a = lighten(a, scratches(S, rng, 30, 5.0) * 0.45, 0.14)
    h = 0.45 * norm01(fine) - 0.9 * pit - 0.35 * heavy
    r = 0.80 + 0.16 * norm01(fine)
    m = np.clip(0.35 - heavy * 0.30, 0, 1)
    return a, orm(r, m), height_to_normal(h, 1.3)


def cls_wallpanel(S, rng):
    coarse = fbm(S, rng, 4, 3, 0.5, aniso=0.5)                       # horizontal bands
    panel = fbm(S, rng, 5, 10, 0.5, aniso=1.5)
    a = np.repeat((0.91 + 0.06 * norm01(panel))[..., None], 3, -1)
    # Drips only below the wet band, so they read as coming from real seams.
    band = smoothstep(0.45, 0.85, norm01(coarse))
    dr = drips(S, rng, 40, 0.60, 0.0060, wobble=0.014) * (0.35 + 0.9 * band)
    dr = np.clip(dr, 0, 1)
    a = darken(a, dr, 0.28)
    a = tint(a, dr * 0.9, RUST, 0.8)
    a = tint(a, patch_mask(S, rng, 0.38, 4, 0.32) * 0.40, DUST, 1.0)
    a = darken(a, patch_mask(S, rng, 0.10, 6, 0.22, modulate=coarse, mod_bias=0.7), 0.16)
    a = darken(a, hairlines(S, rng, 10, 0.0018, 0.03), 0.22)
    h = 0.3 * norm01(panel) - 0.45 * dr
    r = 0.52 + 0.22 * norm01(panel) + 0.26 * dr
    m = np.full((S, S), 0.30, np.float32) * (1.0 - dr * 0.75)
    return a, orm(r, m), height_to_normal(h, 0.7)


def cls_rubber(S, rng):
    g = fbm(S, rng, 6, 20, 0.55)
    a = np.repeat((0.86 + 0.10 * norm01(g))[..., None], 3, -1)
    ck = hairlines(S, rng, 16, 0.0012, 0.10)
    a = darken(a, ck, 0.18)
    a = tint(a, patch_mask(S, rng, 0.30, 5, 0.30) * 0.34, DUST, 1.0)
    a = darken(a, speckle(S, rng, 0.0012, 1.0), 0.16)
    h = 0.3 * norm01(g) - 0.4 * ck
    r = 0.90 + 0.08 * norm01(g)
    return a, orm(r, np.zeros((S, S), np.float32)), height_to_normal(h, 0.8)


def cls_marsdust(S, rng):
    ripple = fbm(S, rng, 5, 9, 0.5, aniso=4.0)
    g = fbm(S, rng, 6, 28, 0.6)
    a = np.repeat((0.88 + 0.09 * norm01(ripple) + 0.04 * norm01(g))[..., None], 3, -1)
    peb = speckle(S, rng, 0.0025, 1.8)
    a = darken(a, peb, 0.26)
    a = tint(a, patch_mask(S, rng, 0.45, 5, 0.35) * 0.40, DUST, 1.0)
    h = 0.5 * norm01(ripple) + 0.45 * peb + 0.15 * norm01(g)
    r = np.full((S, S), 0.97, np.float32) - 0.05 * norm01(ripple)
    return a, orm(r, np.zeros((S, S), np.float32)), height_to_normal(h, 1.1)


def cls_glassgrime(S, rng):
    a = np.ones((S, S, 3), np.float32) * 0.98
    dust = patch_mask(S, rng, 0.35, 4, 0.35)
    a = darken(a, dust, 0.12)
    a = tint(a, dust * 0.5, DUST, 1.0)
    a = darken(a, drips(S, rng, 10, 0.45, 0.010), 0.10)
    a = darken(a, scratches(S, rng, 22, 8.0) * 0.35, 0.05)
    r = 0.05 + 0.30 * dust
    return a, orm(r, np.zeros((S, S), np.float32)), None


# The *_clean variants are the same generators at 30% wear, for assets that are in
# service rather than mothballed: the ARES-07 and the maintenance arm.  512 px is
# enough at their 0.8-1.3 m tiles and keeps the VRAM cost of two extra sets down.
CLASSES = {
    'concrete':          (cls_concrete,    1024, 11),
    'paintedmetal':      (cls_paintedmetal, 1024, 22),
    'paintedmetal_clean':(partial(cls_paintedmetal, wear=0.18, soft=0.26), 512, 23),
    'baremetal':         (cls_baremetal,   1024, 33),
    'baremetal_clean':   (partial(cls_baremetal, wear=0.22, soft=0.30), 512, 34),
    'rustymetal':  (cls_rustymetal,   512, 44),
    'wallpanel':   (cls_wallpanel,   1024, 55),
    'rubber':      (cls_rubber,       512, 66),
    'marsdust':    (cls_marsdust,     512, 77),
    'glassgrime':  (cls_glassgrime,   512, 88),
}

if __name__ == '__main__':
    manifest = {}
    total = 0
    for name, (fn, S, seed) in CLASSES.items():
        rng = np.random.default_rng(seed)
        alb, mr, nrm = fn(S, rng)
        entry = {'size': S, 'albedo_mean': round(float(alb.mean()), 4),
                 'orm_rough_mean': round(float(mr[..., 1].mean()), 4),
                 'orm_metal_mean': round(float(mr[..., 2].mean()), 4)}
        for suffix, arr in (('albedo', alb), ('orm', mr), ('normal', nrm)):
            if arr is None:
                continue
            p = OUT / f'{name}_{suffix}.png'
            sz = write_png(p, arr)
            total += sz
            entry[suffix] = {'file': p.name, 'bytes': sz}
        manifest[name] = entry
        print(f'{name:14s} {S:5d}px  mean={entry["albedo_mean"]:.3f}  '
              f'{sum(v["bytes"] for k, v in entry.items() if isinstance(v, dict))/1024:8.1f} KB')
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    print(f'TEXTURES_OK total={total/1024/1024:.2f} MB -> {OUT}')
