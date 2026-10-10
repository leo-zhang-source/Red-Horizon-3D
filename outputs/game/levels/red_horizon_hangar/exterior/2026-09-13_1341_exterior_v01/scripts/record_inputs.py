#!/usr/bin/env python3
"""Record SHA-256 of the files this plan batch reads, and of the files a later
implementation batch must not change behind another session's back.

Usage: record_inputs.py [--out data/inputs.json]
"""
from pathlib import Path
import argparse, datetime, hashlib, json

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists())
BATCH = Path(__file__).resolve().parents[1]
FILES = [
    'godot_project/project.godot',
    'godot_project/main.tscn',
    'godot_project/player/quality.gd',
    'godot_project/场景/机库开场3D/hangar_intro_3d.tscn',
    'godot_project/场景/机库开场3D/hangar_intro_3d.gd',
    'godot_project/场景/机库开场3D/launch_assist_3d.gd',
    'godot_project/场景/机库开场3D/free_flight_3d.gd',
    'godot_project/场景/机库开场3D/flight_chase_3d.gd',
    'godot_project/场景/机库开场3D/boarding_camera_3d.gd',
    'godot_project/场景/机库开场3D/boarding_interaction_3d.gd',
    'godot_project/场景/机库开场3D/preflight_3d.gd',
    'godot_project/场景/机库开场3D/ground_player_3d.gd',
    'godot_project/场景/机库开场3D/art/Red_Horizon_ARES07_v11_gameplay.glb',
    'godot_project/场景/机库开场3D/data/v11_reference.json',
    'godot_project/场景/机库开场3D/data/stage2_layout_v11.json',
    'godot_project/场景/机库开场3D/data/launch/route.json',
    'godot_project/场景/机库开场3D/data/collisions_v11/Hangar_Static_Root.res',
    'godot_project/场景/火星地表/mars_terrain.tscn',
    'godot_project/场景/火星地表/mars_terrain_settings.gd',
    'godot_project/场景/火星地表/default_mars_terrain.tres',
]
TEXTURE_GLOB = 'godot_project/场景/机库开场3D/art/Red_Horizon_ARES07_v11_gameplay_*.png'


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='data/inputs.json')
    args = parser.parse_args()
    rels = FILES + sorted(str(p.relative_to(ROOT)) for p in ROOT.glob(TEXTURE_GLOB))
    files = {}
    for rel in rels:
        p = ROOT / rel
        if not p.exists():
            files[rel] = {'missing': True}
            continue
        st = p.stat()
        files[rel] = {
            'sha256': digest(p),
            'bytes': st.st_size,
            'mtime_local': datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec='seconds'),
        }
    out = {
        'recorded_at': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
        'project_root': str(ROOT),
        'purpose': 'Exterior implementation batch v01: user approved plan A (2026-09-13) with a temporary-repair breach.',
        'concurrency_note': 'Another session (free_flight_v11) is editing 场景/机库开场3D/ at the same time; '
                            'this batch changes no file under godot_project/.',
        'files': files,
    }
    dest = BATCH / args.out
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'recorded {len(files)} files -> {dest}')


if __name__ == '__main__':
    main()
