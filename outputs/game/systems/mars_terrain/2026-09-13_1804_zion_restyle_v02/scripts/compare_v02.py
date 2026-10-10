#!/usr/bin/env python3
"""v02 comparisons.

1. Implementation == approved prototype: height maps new_*_v02 vs plan new_*_r4 (bit for bit).
2. Hangar interior unchanged: capture v02_<tag> vs v01_<tag> (same script, same window, robot frozen).
   i2_platform looks out of the door, so only its door opening may change; the other four must be 0.000%.
3. Outdoor views vs the R+ prototype renders (plan zion_r4Rp): changed-pixel share and mean ground colour.
   Expected differences: slickrock views only (cracks removed in the implementation).
4. Frame metrics v02 vs v01 at the same window.
Usage: python3 compare_v02.py <batch> <tag>
"""
from pathlib import Path
import json, sys
import numpy as np
from PIL import Image

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists())
PLAN = ROOT / 'outputs/game/systems/mars_terrain/2026-09-13_1637_zion_restyle_plan_v01'
INTERIOR = ['i2_platform', 'i4_ceiling', 'i5_overview', 'i7_breach_from_floor', 'i8_breach_looking_up']
SKY = np.array([0.878, 0.714, 0.627])


def load(p):
    return np.asarray(Image.open(p).convert('RGB'), dtype=np.int16)


def ground_mean(a):
    f = a / 255.0
    m = np.abs(f - SKY).sum(-1) > 0.06
    m[: f.shape[0] // 3] = False
    return f[m].mean(0).round(4).tolist() if m.any() else None


def main():
    batch = Path(sys.argv[1]).resolve()
    tag = sys.argv[2]
    out = {'tag': tag}

    hm = {}
    for name in ['badland', 'dune_site', 'slickrock']:
        a = np.fromfile(batch / f'data/heightmaps/new_{name}_v02.f32', dtype='<f4')
        b = np.fromfile(PLAN / f'data/heightmaps/new_{name}_r4.f32', dtype='<f4')
        hm[name] = {'identical': bool(np.array_equal(a, b)), 'max_abs_m': float(np.abs(a.astype(np.float64) - b).max())}
    out['heightmap_vs_prototype_r4'] = hm

    comp = batch / 'renders/comparison'
    interior = {}
    for vid in INTERIOR:
        pa, pb = comp / f'{vid}_v02_{tag}.png', comp / f'{vid}_v01_{tag}.png'
        if not (pa.exists() and pb.exists()):
            interior[vid] = 'missing'
            continue
        a, b = load(pa), load(pb)
        if a.shape != b.shape:
            interior[vid] = {'size_mismatch': [a.shape, b.shape]}
            continue
        d = np.abs(a - b).max(-1)
        changed = d > 2
        entry = {'changed_share': round(float(changed.mean()), 6), 'max_diff': int(d.max())}
        if changed.any():
            ys, xs = np.nonzero(changed)
            entry['changed_bbox_xyxy'] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
            vis = (b.astype(np.float64) * 0.35).astype(np.uint8)
            vis[changed] = [255, 60, 30]
            Image.fromarray(vis).save(comp / f'diff_{vid}_{tag}.png')
        interior[vid] = entry
    out['interior_v02_vs_v01'] = interior

    proto = {}
    for p in sorted(comp.glob(f'*_v02_{tag}.png')):
        vid = p.name[: -len(f'_v02_{tag}.png')]
        if vid in INTERIOR:
            continue
        folder = 'comparison' if vid[:2] in ('01', '03', '05', '06', '13', '14', '16') else 'concept'
        q = PLAN / f'renders/{folder}/{vid}_zion_r4Rp.png'
        if not q.exists():
            continue
        a, b = load(p), load(q)
        entry = {}
        if a.shape != b.shape:
            entry['resized_from'] = [list(a.shape), list(b.shape)]
            b = np.asarray(Image.fromarray(b.astype(np.uint8)).resize((a.shape[1], a.shape[0]), Image.LANCZOS), dtype=np.int16)
        d = np.abs(a - b).max(-1)
        entry.update({'changed_share_gt8': round(float((d > 8).mean()), 5), 'mean_ground_v02': ground_mean(a), 'mean_ground_r4Rp': ground_mean(b)})
        proto[vid] = entry
    out['outdoor_v02_vs_prototype_r4Rp'] = proto

    metrics = {}
    for mode in (f'v02_{tag}', f'v01_{tag}'):
        f = batch / f'data/capture_{mode}.json'
        if not f.exists():
            continue
        d = json.loads(f.read_text())
        metrics[mode] = {'window': d.get('window'), 'undrawn_waits': d.get('undrawn_waits'), 'stale': [v['id'] for v in d['views'] if v.get('stale')],
                         'views': {v['id']: v['metrics'] for v in d['views'] if v.get('metrics')}}
    out['metrics'] = metrics
    (batch / f'data/compare_{tag}.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({'heightmaps': hm, 'interior': interior}, indent=1))
    for vid, e in proto.items():
        print(f"{vid:28s} changed>{8}: {e['changed_share_gt8']:.4f}  ground v02 {e['mean_ground_v02']}  r4Rp {e['mean_ground_r4Rp']}")
    for mode, m in metrics.items():
        print(mode, m['window'], 'undrawn', m['undrawn_waits'], 'stale', m['stale'])
        for vid, v in m['views'].items():
            print(f"   {vid:20s} {v['frame_ms']:6.2f} ms draws {v['draw_visible']:6.0f} shadow {v['draw_shadow']:6.0f} prims {v['primitives_visible'] / 1e6:5.2f}M")


if __name__ == '__main__':
    main()
