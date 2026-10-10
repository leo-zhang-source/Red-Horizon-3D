#!/usr/bin/env python3
"""Add the HangarExterior instance to hangar_intro_3d.tscn (idempotent).

Refuses to touch the file unless its SHA-256 equals the value recorded in data/inputs.json at the start
of this batch, so a concurrent edit by another session is never overwritten.
Usage: patch_hangar_tscn.py <godot project dir>
"""
import hashlib
import json
import sys
from pathlib import Path

BATCH = Path(__file__).resolve().parents[1]
REL = '场景/机库开场3D/hangar_intro_3d.tscn'
ANCHOR = '[ext_resource type="PackedScene" path="res://场景/火星地表/mars_terrain.tscn" id="4_terrain"]'
EXT = '[ext_resource type="PackedScene" path="res://场景/机库外观/hangar_exterior.tscn" id="5_exterior"]'
NODE = '[node name="HangarExterior" parent="." instance=ExtResource("5_exterior")]'


def main():
    path = Path(sys.argv[1]) / REL
    text = path.read_text(encoding='utf-8')
    if EXT in text and NODE in text:
        print('already patched:', path)
        return
    recorded = json.loads((BATCH / 'data' / 'inputs.json').read_text(encoding='utf-8'))['files']['godot_project/' + REL]['sha256']
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != recorded:
        sys.exit(f'refusing to patch: {path} changed since it was recorded ({actual[:12]} != {recorded[:12]})')
    if text.count(ANCHOR) != 1 or not text.startswith('[gd_scene load_steps=5 format=3]'):
        sys.exit('refusing to patch: unexpected scene layout')
    text = text.replace('[gd_scene load_steps=5 format=3]', '[gd_scene load_steps=6 format=3]', 1)
    text = text.replace(ANCHOR, ANCHOR + '\n' + EXT, 1)
    text = text.rstrip('\n') + '\n\n' + NODE + '\n'
    path.write_text(text, encoding='utf-8')
    print('patched:', path, hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
