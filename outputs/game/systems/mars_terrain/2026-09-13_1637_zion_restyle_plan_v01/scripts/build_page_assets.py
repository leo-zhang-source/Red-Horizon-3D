#!/usr/bin/env python3
"""Web-size copies of the plan renders for the explainer page (previews/assets/*.jpg, 1600 px wide).

The v01 baseline is v01_r4, shot at the same 1280x720 window as the r3/r4 prototype runs (the earlier v01
runs were 3420x2146 and are not pixel-comparable). P / W are the rejected r3 palettes, R / Rp the r4 candidates.
Also reports per-image mean terrain colour (below the horizon, sky pixels excluded) for the page captions.
Usage: python3 build_page_assets.py <batch>
"""
from pathlib import Path
import json, sys
import numpy as np
from PIL import Image

MODES = {'v01': 'v01_r4', 'P': 'zion_r3P', 'W': 'zion_r3W', 'R': 'zion_r4R', 'Rp': 'zion_r4Rp'}
COMPARE = ['01_door_eye', '03_apron_out', '05_back_at_hangar', '06_overview_300m', '13_flight_low', '14_flight_high', '16_side_700m']
CONCEPT = ['20_badlands_close', '21_badlands_mid', '20_slickrock_close', '21_slickrock_mid', '20_mesa_close', '21_mesa_mid',
           '20_canyon_close', '21_canyon_mid', '20_old_dune_site_close', '21_old_dune_site_mid', '20_crater_close', '21_crater_mid']
SKY = np.array([0.878, 0.714, 0.627])  # main.tscn background as rendered (measured from the v01 frames)


def main():
    batch = Path(sys.argv[1]).resolve()
    out = batch / 'previews/assets'
    out.mkdir(parents=True, exist_ok=True)
    stats = {}
    for key, mode in MODES.items():
        for vid in COMPARE + CONCEPT:
            folder = 'comparison' if vid in COMPARE else 'concept'
            src = batch / f'renders/{folder}/{vid}_{mode}.png'
            if not src.exists():
                continue
            im = Image.open(src).convert('RGB')
            a = np.asarray(im, dtype=np.float64) / 255.0
            ground = np.abs(a - SKY).sum(-1) > 0.06
            ground[: a.shape[0] // 3] = False
            m = a[ground].mean(0) if ground.any() else np.zeros(3)
            stats[f'{key}/{vid}'] = {'mean_ground_srgb': m.round(4).tolist(), 'ground_px_share': round(float(ground.mean()), 3)}
            im.thumbnail((1600, 1600))
            im.save(out / f'{key}_{vid}.jpg', quality=84, optimize=True)
    for name in ['heightmap_repetition_r4.png', 'palette_swatches.png', 'photo_palette_sheet.png']:
        for folder in ('comparison', 'concept'):
            p = batch / f'renders/{folder}/{name}'
            if p.exists():
                im = Image.open(p).convert('RGB')
                im.thumbnail((1900, 1900))
                im.save(out / (Path(name).stem + '.png'), optimize=True)
    for name in ['bryce_badlands_thumb_from_attempt1_sheet.png', 'zion_slickrock_thumb_from_attempt1_sheet.png']:
        p = batch / 'backups/reference_photos' / name
        if p.exists():
            Image.open(p).convert('RGB').save(out / (name.split('_thumb')[0] + '.jpg'), quality=88)
    (batch / 'data/page_asset_stats.json').write_text(json.dumps(stats, indent=1))
    print(len(list(out.iterdir())), 'assets;', json.dumps({k: v['mean_ground_srgb'] for k, v in stats.items() if k.split('/')[1] in ('13_flight_low', '01_door_eye', '20_badlands_close')}, indent=0))


if __name__ == '__main__':
    main()
