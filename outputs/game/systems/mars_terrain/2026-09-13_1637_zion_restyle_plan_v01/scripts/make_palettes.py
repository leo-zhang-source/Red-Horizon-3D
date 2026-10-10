#!/usr/bin/env python3
"""Build candidate terrain palettes from the photo palette and the measured light response (chart r2).

Chart r2: albedo 1.0 on flat ground under the unchanged main.tscn light renders as sRGB (0.706, 0.490, 0.361).
  P   "faithful hue": photo colours scaled by one factor (all channels in reach), inverted per channel.
      Needs bluish albedos to cancel the orange sun -> rendered khaki/olive in r3. Rejected.
  W   "brighter, warmer": red/green in reach, half the blue compensation given back -> uniform tan, bands lost (r3).
  R   "same rock, Mars light": a photo pixel is roughly rock colour x white daylight, so the photo colours ARE
      the albedo (normalised so the cream layer peaks at 0.95). The orange light then tints it, as it would.
  Rp  R with the layer colours' chroma pushed 1.35x around their luma, to offset the light flattening contrast.
Writes data/palette_<name>.json (generator format, albedo sRGB), data/swatches_to_verify.json (R, Rp),
renders/concept/palette_swatches.png and data/palette_summary.json.
Usage: python3 make_palettes.py <batch> <chart mode> [--verify <verify mode>]
"""
from pathlib import Path
import json, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solve_chart import sample_patches, srgb_to_linear, linear_to_srgb  # noqa: E402

# role, photo, key, cluster hex (None = use the key directly), target multiplier
ROLES = [
    ('band_deep', 'bryce_badlands', 'vivid3', None, 0.80),
    ('band_salmon', 'bryce_badlands', 'clusters', '#c69f81', 1.0),
    ('band_pink', 'zion_slickrock', 'vivid3', None, 1.0),
    ('band_orange', 'bryce_badlands', 'vivid3', None, 1.0),
    ('band_cream', 'bryce_badlands', 'clusters', '#f2d7b6', 1.0),
    ('debris', 'bryce_badlands', 'clusters', '#e7c09d', 1.0),
    ('slick_low', 'zion_slickrock', 'clusters', '#c59e83', 1.0),
    ('slick_high', 'zion_slickrock', 'clusters', '#deb89c', 1.0),
    ('gully', 'zion_slickrock', 'clusters', '#9d765f', 1.0),
    ('rock', 'bryce_badlands', 'clusters', '#ab8d73', 1.0),
]
BAND_ORDER = ['band_deep', 'band_salmon', 'band_pink', 'band_orange', 'band_cream']
LUMA = np.array([0.2126, 0.7152, 0.0722])
ORDER = ['P', 'W', 'R', 'Rp']


def main():
    batch = Path(sys.argv[1]).resolve()
    chart = sys.argv[2]
    sol = json.loads((batch / f'data/albedo_solution_{chart}.json').read_text())
    g = np.array([r['albedo_linear'] for r in sol['ramp']])
    R = np.array([r['rendered_srgb'] for r in sol['ramp']])
    top = R[-1]

    def fwd(a):
        return np.array([np.interp(a[c], g, R[:, c]) for c in range(3)])

    def inv(t):
        return np.array([float(np.interp(t[c], np.maximum.accumulate(R[:, c]), g)) for c in range(3)])

    pal = json.loads((batch / 'data/photo_palette.json').read_text())
    targets = {}
    for role, photo, key, hexv, mul in ROLES:
        info = pal['photos'][photo]
        c = next(c for c in info['clusters'] if c['hex'] == hexv) if hexv else info[key]
        targets[role] = np.array(c['srgb']) * mul
    ref = targets['debris']
    s_all = 0.95 * float(np.min(top / ref))
    s_rg = 0.95 * float(np.min(top[:2] / ref[:2]))
    k_r = 0.95 / float(np.max(targets['band_cream']))
    out = {}

    def entry(t, a_lin, extra=None):
        e = {'target_srgb': [round(float(x), 4) for x in t], 'albedo_linear': [round(float(x), 4) for x in a_lin],
             'albedo_srgb': [round(float(x), 4) for x in linear_to_srgb(a_lin)], 'predicted_render_srgb': [round(float(x), 4) for x in fwd(a_lin)]}
        e.update(extra or {})
        return e

    for name in ORDER:
        roles = {}
        for role, t in targets.items():
            if name in ('P', 'W'):
                s = s_all if name == 'P' else s_rg
                warm = 0.0 if name == 'P' else 0.5
                a = np.clip(inv(np.minimum(t * s, top)), g[0], 1.0)
                a = a * (1 - warm) + a.mean() * warm
                roles[role] = entry(t, a, {'scaled_target_srgb': [round(float(x), 4) for x in t * s]})
            else:
                a_s = np.clip(t * k_r, 0.0, 1.0)
                if name == 'Rp' and (role.startswith('band_') or role == 'slick_low'):
                    lum = float(a_s @ LUMA)
                    a_s = np.clip(lum + (a_s - lum) * 1.35, 0.0, 1.0)
                roles[role] = entry(t, srgb_to_linear(a_s))
        gen = {'name': name, 'chart': chart, 'band_colors': [roles[r]['albedo_srgb'] for r in BAND_ORDER], 'band_edges': [0.30, 0.43, 0.55, 0.66],
               'debris': roles['debris']['albedo_srgb'], 'slick_low': roles['slick_low']['albedo_srgb'], 'slick_high': roles['slick_high']['albedo_srgb'],
               'gully': roles['gully']['albedo_srgb'], 'rock': roles['rock']['albedo_srgb'], 'roles': roles}
        (batch / f'data/palette_{name}.json').write_text(json.dumps(gen, indent=1))
        out[name] = gen
        print(name, {r: roles[r]['albedo_srgb'] for r in roles})
    v01 = {'dust': [0.50, 0.30, 0.20], 'sand': [0.66, 0.43, 0.27], 'rock': [0.35, 0.25, 0.20], 'pale': [0.63, 0.47, 0.34]}
    v01_render = {k: fwd(srgb_to_linear(np.array(v))) for k, v in v01.items()}
    sw = [{'name': f'{n}_{r}', 'srgb': out[n]['roles'][r]['albedo_srgb']} for n in ('R', 'Rp') for r in targets]
    (batch / 'data/swatches_to_verify.json').write_text(json.dumps(sw, indent=1))

    # Sheet: photo colour, then each palette as predicted to render under the unchanged light.
    cell, pad, left = 90, 14, 150
    heads = ['photo'] + [f'{n} render' for n in ORDER]
    img = Image.new('RGB', (left + pad + len(heads) * (cell + pad), 26 + (len(targets) + 1) * (cell // 2 + 8) + 20), (245, 242, 238))
    d = ImageDraw.Draw(img)
    for k, head in enumerate(heads):
        d.text((left + pad + k * (cell + pad), 6), head, fill=(20, 20, 20))
    for i, role in enumerate(targets):
        y = 26 + i * (cell // 2 + 8)
        d.text((8, y + 14), role, fill=(20, 20, 20))
        cols = [targets[role]] + [np.array(out[n]['roles'][role]['predicted_render_srgb']) for n in ORDER]
        for k, c in enumerate(cols):
            x = left + pad + k * (cell + pad)
            d.rectangle([x, y, x + cell, y + cell // 2], fill=tuple(int(round(v * 255)) for v in np.clip(c, 0, 1)))
    y = 26 + len(targets) * (cell // 2 + 8) + 6
    d.text((8, y + 14), 'v01 (render)', fill=(20, 20, 20))
    for k, (name, c) in enumerate(v01_render.items()):
        x = left + pad + k * (cell // 2 + 10)
        d.rectangle([x, y, x + cell // 2, y + cell // 2], fill=tuple(int(round(v * 255)) for v in np.clip(c, 0, 1)))
    img.save(batch / 'renders/concept/palette_swatches.png')
    summary = {'scale_P': s_all, 'scale_W': s_rg, 'k_R': k_r, 'white_albedo_renders_as': top.tolist(),
               'v01_render': {k: v.round(4).tolist() for k, v in v01_render.items()},
               'predicted_render': {n: {r: out[n]['roles'][r]['predicted_render_srgb'] for r in targets} for n in ORDER}}
    if '--verify' in sys.argv:
        vmode = sys.argv[sys.argv.index('--verify') + 1]
        _, patches = sample_patches(batch, vmode)
        errs = []
        for s in sw:
            p = patches.get('sw_' + s['name'])
            if p is None:
                continue
            n, role = s['name'].split('_', 1)
            pred = np.array(out[n]['roles'][role]['predicted_render_srgb'])
            got = np.array(p['rendered_srgb'])
            errs.append({'name': s['name'], 'predicted': pred.round(4).tolist(), 'rendered': got.round(4).tolist(), 'max_abs_err': round(float(np.abs(got - pred).max()), 4)})
        summary['verification'] = {'mode': vmode, 'swatches': errs}
        print('verify max err', max(e['max_abs_err'] for e in errs), 'mean', round(float(np.mean([e['max_abs_err'] for e in errs])), 4), 'n', len(errs))
    (batch / 'data/palette_summary.json').write_text(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
