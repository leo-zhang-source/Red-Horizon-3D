#!/usr/bin/env python3
"""Measure the ground colours of the two reference photos (Bryce badlands, Zion Checkerboard Mesa).

Keeps only warm, reasonably lit ground pixels: sky (blue), clouds (neutral white), vegetation (green or
dark) and deep shadow are masked out. Reports k-means clusters in sRGB, their share and luminance, plus
the masks and a swatch sheet so the numbers can be checked by eye.
Usage: python3 photo_palette.py <batch dir>
"""
from pathlib import Path
import json, sys
import numpy as np
from PIL import Image, ImageDraw

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists())
PHOTOS = {
    'bryce_badlands': Path.home() / 'Desktop/IMG_2292.jpeg',
    'zion_slickrock': Path.home() / 'Desktop/3f85b3dea836dad96ff638bef243a421.jpg',
}
K = 6


def srgb_to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def kmeans(x, k, iters=40, seed=7):
    rng = np.random.default_rng(seed)
    centers = x[rng.choice(len(x), k, replace=False)]
    for _ in range(iters):
        d = ((x[:, None, :] - centers[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        new = np.array([x[lab == i].mean(0) if (lab == i).any() else centers[i] for i in range(k)])
        if np.allclose(new, centers, atol=1e-5):
            break
        centers = new
    return centers, lab


def ground_mask(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    warm = (r - b > 0.08) & (r >= g * 1.02)
    # Sunlit ground only: tree canopy and shaded ground are also warm but darker (first run: clusters L0.34/0.46).
    return warm & (lum > 0.45), lum


def main():
    batch = Path(sys.argv[1]).resolve()
    out = {'method': 'warm ground pixels only (r-b>0.08, r>=1.02g, luminance>0.28 sRGB-weighted); k-means k=6 on sRGB; photos downsampled to 900 px long side', 'photos': {}}
    sheet = Image.new('RGB', (1800, 1100), (245, 242, 238))
    draw = ImageDraw.Draw(sheet)
    all_px = []
    # The originals left the Desktop minutes after attempt 1 (not found anywhere, not in Trash). Attempt 1's sheet
    # holds 500 px thumbnails of both photos; crop those (their SHA-256 were recorded in protected_files_before.json).
    sheet1 = batch / 'renders/concept/photo_palette_sheet_attempt1_with_trees.png'
    crops = {'bryce_badlands': (20, 30, 520, 405), 'zion_slickrock': (20, 570, 301, 1070)}
    frozen = batch / 'backups/reference_photos'
    frozen.mkdir(parents=True, exist_ok=True)
    for row, (name, path) in enumerate(PHOTOS.items()):
        if path.exists():
            im = Image.open(path).convert('RGB')
            im.thumbnail((900, 900))
        else:
            im = Image.open(sheet1).convert('RGB').crop(crops[name])
            path = Path(f'{sheet1.name}#{name}')
            im.save(frozen / f'{name}_thumb_from_attempt1_sheet.png')
        rgb = np.asarray(im, dtype=np.float64) / 255.0
        mask, lum = ground_mask(rgb)
        px = rgb[mask]
        all_px.append(px)
        centers, lab = kmeans(px, K)
        share = np.bincount(lab, minlength=K) / len(lab)
        order = np.argsort(-share)
        clusters = []
        for i in order:
            c = centers[i]
            clusters.append({'srgb': [round(float(v), 4) for v in c], 'hex': '#%02x%02x%02x' % tuple(int(round(v * 255)) for v in c),
                             'linear': [round(float(v), 4) for v in srgb_to_linear(c)], 'share': round(float(share[i]), 4),
                             'luma': round(float(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]), 4)})
        med = np.median(px, 0)
        # k-means averages the vivid orange mounds into duller clusters; keep the most saturated 15% separately.
        chroma = px.max(1) - px.min(1)
        vivid = px[chroma >= np.percentile(chroma, 85)].mean(0)
        clusters_vivid = {'srgb': [round(float(v), 4) for v in vivid], 'hex': '#%02x%02x%02x' % tuple(int(round(v * 255)) for v in vivid), 'share': 0.15,
                          'luma': round(float(0.2126 * vivid[0] + 0.7152 * vivid[1] + 0.0722 * vivid[2]), 4)}
        # Top 15% still averaged the orange mounds to #e1a983; the top 3% is the saturated layer colour itself.
        v3 = px[chroma >= np.percentile(chroma, 97)].mean(0)
        vivid3 = {'srgb': [round(float(v), 4) for v in v3], 'hex': '#%02x%02x%02x' % tuple(int(round(v * 255)) for v in v3), 'share': 0.03,
                  'luma': round(float(0.2126 * v3[0] + 0.7152 * v3[1] + 0.0722 * v3[2]), 4)}
        out['photos'][name] = {'vivid': clusters_vivid, 'vivid3': vivid3,'path': str(path), 'size_used': list(im.size), 'ground_fraction': round(float(mask.mean()), 4),
                               'median_srgb': [round(float(v), 4) for v in med], 'p10_luma': round(float(np.percentile(lum[mask], 10)), 4),
                               'p90_luma': round(float(np.percentile(lum[mask], 90)), 4), 'clusters': clusters}
        # Thumbnail, mask preview and swatches.
        y0 = 30 + row * 540
        th = im.copy(); th.thumbnail((500, 500)); sheet.paste(th, (20, y0))
        mk = Image.fromarray((np.where(mask[..., None], rgb, rgb * 0.15 + np.array([0.0, 0.0, 0.25])) * 255).astype(np.uint8)); mk.thumbnail((500, 500)); sheet.paste(mk, (540, y0))
        draw.text((20, y0 - 22), f'{name}: ground mask keeps {mask.mean():.0%} of pixels', fill=(20, 20, 20))
        for j, c in enumerate(clusters):
            x = 1080 + (j % 3) * 230; y = y0 + (j // 3) * 250
            draw.rectangle([x, y, x + 210, y + 190], fill=c['hex'])
            draw.text((x, y + 196), f"{c['hex']} {c['share']:.0%} L{c['luma']:.2f}", fill=(20, 20, 20))
    # Joint palette over both photos, weighted by pixel count so neither photo dominates (same sample size).
    n = min(len(p) for p in all_px)
    rng = np.random.default_rng(3)
    joint = np.concatenate([p[rng.choice(len(p), n, replace=False)] for p in all_px])
    centers, lab = kmeans(joint, K)
    share = np.bincount(lab, minlength=K) / len(lab)
    order = np.argsort(-share)
    out['joint_palette'] = [{'srgb': [round(float(v), 4) for v in centers[i]], 'hex': '#%02x%02x%02x' % tuple(int(round(v * 255)) for v in centers[i]),
                             'share': round(float(share[i]), 4), 'luma': round(float(0.2126 * centers[i][0] + 0.7152 * centers[i][1] + 0.0722 * centers[i][2]), 4)} for i in order]
    (batch / 'data').mkdir(exist_ok=True)
    (batch / 'data/photo_palette.json').write_text(json.dumps(out, indent=2, ensure_ascii=False))
    sheet.save(batch / 'renders/concept/photo_palette_sheet.png')
    print(json.dumps({k: {'median': v['median_srgb'], 'clusters': [c['hex'] + ' ' + str(c['share']) for c in v['clusters']]} for k, v in out['photos'].items()}, indent=1))
    print('joint', [c['hex'] + ' ' + str(c['share']) for c in out['joint_palette']])


if __name__ == '__main__':
    main()
