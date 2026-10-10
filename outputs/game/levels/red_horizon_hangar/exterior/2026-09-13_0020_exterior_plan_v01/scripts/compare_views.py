#!/usr/bin/env python3
"""Pixel and render-cost comparison between two runs of capture_exterior.gd.

Usage: compare_views.py <modes_a> <modes_b> [--heatmaps] [--web now,concept]
  A side may merge runs, e.g. before2+before2b: later runs replace views of earlier ones
  (a re-shoot of views that timed out keeps its own mode name and files).
  data/compare_<a>_vs_<b>.json            per-view pixel difference and render counters
  --heatmaps  renders/comparison/diff_<id>_<a>_vs_<b>.png (max channel difference x4)
  --web A,B   previews/img/<id>_<A>.jpg and <id>_<B>.jpg, 1280 px wide, for the explanation page
Comparing two runs of the same scene gives the run-to-run noise floor.
"""
from pathlib import Path
import argparse, json
import numpy as np
from PIL import Image

BATCH = Path(__file__).resolve().parents[1]
SHOTS = BATCH / 'renders' / 'comparison'
COUNTERS = ('draw_visible', 'draw_shadow', 'primitives_visible', 'primitives_shadow', 'frame_ms')


def capture(modes):
    """Views keyed by id -> (mode that shot it, view entry); plus per-run metadata.

    Stale views are dropped so a later re-shoot can stand in: entries flagged 'stale' by the capture
    script, and (for runs made before that flag existed) images identical to the view shot just before.
    """
    views, meta = {}, {}
    for mode in modes.split('+'):
        r = json.loads((BATCH / 'data' / f'capture_{mode}.json').read_text())
        meta[mode] = {k: r[k] for k in r if k != 'views'}
        meta[mode]['stale_views'] = []
        prev = None
        for v in r['views']:
            if v.get('stale'):
                meta[mode]['stale_views'].append(v['id'])
                continue
            cur = pixels(v['id'], mode)
            if prev is not None and float(np.abs(cur - prev).mean()) < 0.05:
                meta[mode]['stale_views'].append(v['id'])
                print(f"stale (identical to previous shot), ignored: {mode}:{v['id']}")
            else:
                views[v['id']] = (mode, v)
            prev = cur
    return views, meta


def pixels(view_id, mode):
    return np.asarray(Image.open(SHOTS / f'{view_id}_{mode}.png').convert('RGB'), dtype=np.int16)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('a')
    ap.add_argument('b')
    ap.add_argument('--heatmaps', action='store_true')
    ap.add_argument('--web', default='')
    args = ap.parse_args()
    va, meta_a = capture(args.a)
    vb, meta_b = capture(args.b)
    tag = f"{args.a}_vs_{args.b}".replace('+', '_')
    rows = []
    for vid in [k for k in va if k in vb]:
        mode_a, entry_a = va[vid]
        mode_b, entry_b = vb[vid]
        a, b = pixels(vid, mode_a), pixels(vid, mode_b)
        if a.shape != b.shape:
            # Window size differed between runs; a pixel diff would be meaningless. Re-shoot one side.
            print(f"size mismatch, skipped: {vid} {mode_a} {a.shape[1]}x{a.shape[0]} vs {mode_b} {b.shape[1]}x{b.shape[0]}")
            continue
        diff = np.abs(a - b)
        peak = diff.max(axis=2)
        row = {
            'id': vid, 'mode_a': mode_a, 'mode_b': mode_b,
            'mean_abs_diff': round(float(diff.mean()), 3),
            'pct_pixels_diff_gt10': round(float((peak > 10).mean() * 100), 3),
            'pct_pixels_diff_gt30': round(float((peak > 30).mean() * 100), 3),
        }
        for k in COUNTERS:
            row[f'{k}_a'] = entry_a['metrics'][k]
            row[f'{k}_b'] = entry_b['metrics'][k]
            row[f'{k}_delta'] = round(row[f'{k}_b'] - row[f'{k}_a'], 2)
        rows.append(row)
        if args.heatmaps:
            heat = np.clip(peak * 4, 0, 255).astype(np.uint8)
            Image.fromarray(heat).save(SHOTS / f'diff_{vid}_{tag}.png')
    concept = next((m for m in meta_b.values() if 'concept_stats' in m), {})
    out = {
        'a': args.a, 'b': args.b, 'runs_a': meta_a, 'runs_b': meta_b,
        'concept_build_ms': concept.get('concept_build_ms'), 'concept_stats': concept.get('concept_stats'),
        'views': rows,
    }
    (BATCH / 'data' / f'compare_{tag}.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n')
    for r in rows:
        print(f"{r['id']:24s} mad={r['mean_abs_diff']:7.3f} >10={r['pct_pixels_diff_gt10']:7.3f}% >30={r['pct_pixels_diff_gt30']:7.3f}%  "
              f"draw {r['draw_visible_a']:.0f}->{r['draw_visible_b']:.0f}  shadow {r['draw_shadow_a']:.0f}->{r['draw_shadow_b']:.0f}  "
              f"ms {r['frame_ms_a']:.2f}->{r['frame_ms_b']:.2f}")
    if args.web:
        names = args.web.split(',')
        dst = BATCH / 'previews' / 'img'
        dst.mkdir(parents=True, exist_ok=True)
        for r in rows:
            for mode, name in ((r['mode_a'], names[0]), (r['mode_b'], names[1])):
                im = Image.open(SHOTS / f"{r['id']}_{mode}.png").convert('RGB')
                w = 1280
                im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(
                    dst / f"{r['id']}_{name}.jpg", quality=84, optimize=True)


if __name__ == '__main__':
    main()
