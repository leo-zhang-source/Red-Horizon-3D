#!/usr/bin/env python3
"""Assemble previews/plan_explained.html from previews/plan_explained.src.html.

Inlines the to-scale SVG figures (make_diagrams.py) and fills {{NAME}} placeholders with numbers
measured in this batch, so no figure on the page is typed by hand:
  data/compare_before_vs_before2_before2b.json          run-to-run noise (same scene shot twice)
  data/compare_before2_before2b_vs_concept_a_concept_a2.json   now vs concept blockout
Writes data/page_numbers.json alongside the page.
"""
from pathlib import Path
import json
import re
import sys

BATCH = Path(__file__).resolve().parents[1]
PRE = BATCH / 'previews'
NOISE = BATCH / 'data' / 'compare_before_vs_before2_before2b.json'            # 3420×2146, exterior + interior
NOISE_INTERIOR = BATCH / 'data' / 'compare_before3_vs_before3b.json'           # 1280×720 interior, same size as concept_a5
CONCEPT = BATCH / 'data' / 'compare_before2_before2b_before3_vs_concept_a_concept_a4_concept_a6.json'
# After concept_a4 the external display went away and later runs render 1280×720, so interior pairs are
# before3 vs concept_a5 (both 1280×720) and exterior pairs stay at 3420×2146. Later runs take precedence.
NOW_RUNS = ['before', 'before2', 'before2b', 'before3']
# Interior history: a2/a3 hid nothing while the camera is inside; a4 hid undersides (breach views 0.45% off);
# a5 hid the roof level (still 0.3-0.4%); a6 keeps only what is visible through the door (door frame, apron,
# ground props). Exterior views come from concept_a (plus a4 for e3/e8, with the breach-side pilaster fix).
CONCEPT_RUNS = ['concept_a', 'concept_a4', 'concept_a6']
# Render counters only count when the view really rendered (samples > 0, not stale); frames an occluded
# window skipped report zeros. Rows appear only for views measured on both sides.
PERF_VIEWS = [
    ('e1_front_approach', '空中进场'), ('e2_front_ground', '门前地面'), ('e3_west_sunlit', '西侧'),
    ('e4_east_shade', '东侧'), ('e6_top_140m', '140 米俯视'),
    ('i1_door_eye', '机库内 · 看门外'), ('i2_platform', '机库内 · 登机平台'), ('i3_chase_cam', '机库内 · 登机镜头'),
    ('i5_overview', '机库内 · 高处总览'), ('i7_breach_from_floor', '机库内 · 看破口'),
]


def measured(runs):
    best = {}
    for mode in runs:
        path = BATCH / 'data' / f'capture_{mode}.json'
        if not path.exists():
            continue
        for v in json.loads(path.read_text())['views']:
            if not v.get('stale') and v['metrics'].get('samples', 0) > 0:
                best[v['id']] = v['metrics']
    return best
INTERIOR = [
    ('i1_door_eye', '门口平视门外'), ('i2_platform', '登机平台'), ('i3_chase_cam', '登机镜头'),
    ('i4_ceiling', '仰视屋顶'), ('i5_overview', '高处总览'), ('i6_apron_out', '门外往外看'),
    ('i7_breach_from_floor', '地面看破口'), ('i8_breach_looking_up', '破口下仰视'),
]


def views(path):
    return {v['id']: v for v in json.loads(path.read_text())['views']}


def fmt(v, nd=1):
    return f'{v:,.{nd}f}'


def main():
    concept = json.loads(CONCEPT.read_text())
    cv, nv = views(CONCEPT), views(NOISE)
    nv.update(views(NOISE_INTERIOR))  # interior noise measured at the same 1280×720 as the interior pairs
    stats = concept.get('concept_stats') or {}
    noise_interior = [nv[k]['pct_pixels_diff_gt10'] for k, _ in INTERIOR if k in nv]
    nums = {
        'BUILD_MS': fmt(concept.get('concept_build_ms') or 0, 0),
        'SHELL_TRIS': fmt(stats.get('shell_triangles', 0), 0),
        'EXTRA_NODES': str(stats.get('extra_nodes', 0)),
        'NOISE_MAX': fmt(max(noise_interior), 2),
        'I7_PCT': fmt(cv['i7_breach_from_floor']['pct_pixels_diff_gt10'], 2),
        'I8_PCT': fmt(cv['i8_breach_looking_up']['pct_pixels_diff_gt10'], 2),
    }
    now_m, concept_m = measured(NOW_RUNS), measured(CONCEPT_RUNS)
    rows = []
    for vid, label in PERF_VIEWS:
        if vid not in now_m or vid not in concept_m:
            continue
        a, b = now_m[vid], concept_m[vid]
        rows.append(
            f'<tr><td>{label}</td>'
            f'<td class="num">{fmt(a["draw_visible"], 0)} → {fmt(b["draw_visible"], 0)}</td>'
            f'<td class="num">{fmt(a["draw_shadow"], 0)} → {fmt(b["draw_shadow"], 0)}</td>'
            f'<td class="num">{fmt(a["frame_ms"], 1)} → {fmt(b["frame_ms"], 1)}</td></tr>')
    nums['PERF_ROWS'] = '\n      '.join(rows)
    rows = []
    for vid, label in INTERIOR:
        r = cv[vid]
        noise = nv.get(vid, {}).get('pct_pixels_diff_gt10')
        rows.append(
            f'<tr><td>{label}</td><td class="num">{fmt(r["pct_pixels_diff_gt10"], 2)}%</td>'
            f'<td class="num">{fmt(r["pct_pixels_diff_gt30"], 2)}%</td>'
            f'<td class="num">{"—" if noise is None else fmt(noise, 2) + "%"}</td></tr>')
    nums['INTERIOR_ROWS'] = '\n      '.join(rows)
    # Sentences that interpret measurements. Within noise they are generated; otherwise a person must
    # look at the heatmaps and write the real cause into data/page_text.json before the page builds.
    text_path = BATCH / 'data' / 'page_text.json'
    overrides = json.loads(text_path.read_text()) if text_path.exists() else {}
    i7 = cv['i7_breach_from_floor']['pct_pixels_diff_gt10']
    i8 = cv['i8_breach_looking_up']['pct_pixels_diff_gt10']
    noise_max = max(noise_interior)
    if 'BREACH_SENTENCE' in overrides:
        nums['BREACH_SENTENCE'] = overrides['BREACH_SENTENCE']
    elif max(i7, i8) <= max(noise_max * 1.5, 0.5):
        nums['BREACH_SENTENCE'] = (f'实测：室内看破口的两个机位，改前改后分别只有 {fmt(i7, 2)}% 和 {fmt(i8, 2)}% 的像素有明显变化，'
                                   f'和同一场景重拍两次本身的差异（最多 {fmt(noise_max, 2)}%）是一个量级。')
    else:
        sys.exit(f'breach views differ beyond noise (i7 {i7}%, i8 {i8}%, noise {noise_max}%): review the heatmaps '
                 f'and write BREACH_SENTENCE into {text_path}')
    if 'INTERIOR_NOTE' not in overrides:
        sys.exit(f'write INTERIOR_NOTE into {text_path} after reviewing the interior heatmaps')
    nums['INTERIOR_NOTE'] = overrides['INTERIOR_NOTE']
    html = (PRE / 'plan_explained.src.html').read_text(encoding='utf-8')
    for key, name in {'FIG_FRONT': 'fig_front.svg', 'FIG_A': 'fig_option_a.svg',
                      'FIG_B': 'fig_option_b.svg', 'FIG_C': 'fig_option_c.svg'}.items():
        html = html.replace(f'<!--{key}-->', (PRE / name).read_text(encoding='utf-8').strip())
    for key, value in nums.items():
        html = html.replace('{{' + key + '}}', value)
    left = re.findall(r'\{\{[A-Z0-9_]+\}\}|<!--FIG_[A-Z]+-->', html)
    if left:
        sys.exit(f'unfilled placeholders: {sorted(set(left))}')
    (PRE / 'plan_explained.html').write_text(html, encoding='utf-8')
    (BATCH / 'data' / 'page_numbers.json').write_text(
        json.dumps({k: v for k, v in nums.items() if not k.endswith('_ROWS')}, ensure_ascii=False, indent=2) + '\n')
    print('wrote', PRE / 'plan_explained.html', {k: v for k, v in nums.items() if not k.endswith('_ROWS')})


if __name__ == '__main__':
    main()
