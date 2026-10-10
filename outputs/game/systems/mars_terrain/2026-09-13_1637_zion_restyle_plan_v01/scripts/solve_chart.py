#!/usr/bin/env python3
"""Solve terrain albedos that render like the photo colours under the UNCHANGED main.tscn light.

Reads a chart capture (capture_zion.gd --set=chart): a flat grey ramp of known linear albedo, tilted mid-grey
patches, and optional candidate swatches. Per channel it builds rendered-sRGB = f_c(albedo) from the ramp,
then inverts f_c for every photo target colour. Channels the light cannot reach even at albedo 1 are flagged.
AgX mixes channels a little, so a verification capture of the solved swatches reports the residual error.
Usage: python3 solve_chart.py <batch dir> <chart mode> [--verify]
"""
from pathlib import Path
import json, sys
import numpy as np
from PIL import Image


def srgb_to_linear(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c):
    c = np.clip(np.asarray(c, dtype=np.float64), 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def sample_patches(batch, mode):
    cap = json.loads((batch / f'data/capture_{mode}.json').read_text())
    view = next(v for v in cap['views'] if v['id'] == 'chart')
    img = np.asarray(Image.open(batch / view['file']).convert('RGB'), dtype=np.float64) / 255.0
    sx = img.shape[1] / view['viewport_size'][0]
    sy = img.shape[0] / view['viewport_size'][1]
    r = max(3, int(round(img.shape[1] / 1280 * 7)))
    out = {}
    for p in view['patches']:
        x, y = int(round(p['screen'][0] * sx)), int(round(p['screen'][1] * sy))
        box = img[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].reshape(-1, 3)
        out[p['id']] = {'rendered_srgb': np.median(box, 0).tolist(), 'albedo_linear': p['albedo_linear'], 'normal': p['normal']}
    return cap, out


def lum(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def main():
    batch = Path(sys.argv[1]).resolve()
    mode = sys.argv[2]
    verify = '--verify' in sys.argv
    cap, patches = sample_patches(batch, mode)
    ramp = sorted([(v['albedo_linear'][0], v['rendered_srgb']) for k, v in patches.items() if k.startswith('gray_')])
    g = np.array([a for a, _ in ramp])
    R = np.array([c for _, c in ramp])
    result = {'chart_mode': mode, 'sun': cap.get('sun'), 'environment': cap.get('environment'),
              'ramp': [{'albedo_linear': float(a), 'rendered_srgb': [round(float(x), 4) for x in c]} for a, c in zip(g, R)]}
    flat = patches.get('tilt_flat')
    if flat:
        base = lum(flat['rendered_srgb'])
        result['tilt_luma_vs_flat'] = {k[5:]: round(lum(v['rendered_srgb']) / base, 3) for k, v in patches.items() if k.startswith('tilt_')}

    def forward(albedo_lin):
        return np.array([np.interp(albedo_lin[c], g, R[:, c]) for c in range(3)])

    def inverse(target_srgb):
        a, reach = [], []
        for c in range(3):
            col = np.maximum.accumulate(R[:, c])  # enforce monotone for interpolation
            if target_srgb[c] > col[-1]:
                a.append(1.0); reach.append(False)
            else:
                a.append(float(np.interp(target_srgb[c], col, g))); reach.append(True)
        return np.array(a), reach

    pal = json.loads((batch / 'data/photo_palette.json').read_text())
    targets = []
    for photo, info in pal['photos'].items():
        for k, c in enumerate(info['clusters']):
            targets.append((f'{photo}_{k}', c['srgb'], c['share']))
        for key in ('vivid', 'vivid3'):
            if key in info:
                targets.append((f'{photo}_{key}', info[key]['srgb'], info[key]['share']))
    solved = []
    for name, t, share in targets:
        a_lin, reach = inverse(np.array(t))
        solved.append({'name': name, 'target_srgb': [round(float(x), 4) for x in t], 'share': share,
                       'albedo_linear': [round(float(x), 4) for x in a_lin], 'albedo_srgb': [round(float(x), 4) for x in linear_to_srgb(a_lin)],
                       'reachable_per_channel': reach, 'predicted_srgb': [round(float(x), 4) for x in forward(a_lin)]})
    result['solved'] = solved
    # What v01's five settings colours render as under the same light (sRGB colours in the .tres).
    v01 = {'dust': [0.50, 0.30, 0.20], 'sand': [0.66, 0.43, 0.27], 'rock': [0.35, 0.25, 0.20], 'pale': [0.63, 0.47, 0.34], 'crater_floor': [0.40, 0.25, 0.18]}
    result['v01_colours_rendered_flat'] = {k: [round(float(x), 4) for x in forward(srgb_to_linear(v))] for k, v in v01.items()}
    if verify:
        errs = []
        for k, v in patches.items():
            if not k.startswith('sw_'):
                continue
            s = next(x for x in solved if 'sw_' + x['name'] == k)
            e = np.array(v['rendered_srgb']) - np.array(s['target_srgb'])
            errs.append({'name': s['name'], 'target_srgb': s['target_srgb'], 'rendered_srgb': [round(float(x), 4) for x in v['rendered_srgb']], 'max_abs_err': round(float(np.abs(e).max()), 4)})
        result['verification'] = errs
    out = batch / f'data/albedo_solution_{mode}.json'
    out.write_text(json.dumps(result, indent=2))
    (batch / 'data/swatches_to_verify.json').write_text(json.dumps([{'name': s['name'], 'srgb': s['albedo_srgb']} for s in solved], indent=1))
    print('ramp', [(round(float(a), 2), [round(float(x), 3) for x in c]) for a, c in zip(g, R)])
    print('tilt', result.get('tilt_luma_vs_flat'))
    for s in solved:
        print(s['name'], 'target', s['target_srgb'], '-> albedo sRGB', s['albedo_srgb'], 'reach', s['reachable_per_channel'])
    print('v01 rendered', result['v01_colours_rendered_flat'])
    if verify:
        print('verify', [(e['name'], e['max_abs_err']) for e in result['verification']])


if __name__ == '__main__':
    main()
