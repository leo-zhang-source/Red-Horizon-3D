#!/usr/bin/env python3
"""Static facts for the hub analysis: mesh/triangle counts per hangar zone, tiny parts,
and rough walking routes between stations. Read-only over godot_project; writes data/ only."""
from pathlib import Path
import collections, json, math, re, struct

HERE = Path(__file__).resolve()
ROOT = next(p for p in HERE.parents if (p / 'AGENTS.md').exists())
BATCH = HERE.parents[1]
GLB = ROOT / 'godot_project/场景/机库开场3D/art/Red_Horizon_ARES07_v11_gameplay.glb'
REF = ROOT / 'godot_project/场景/机库开场3D/data/v11_reference.json'
WALK, SPRINT = 3.4, 6.2  # godot_project/player/player.gd walk_speed / sprint_speed
TINY_DIAG_M = 0.35

ZONES = [  # first matching name prefix wins; aircraft is taken from the gameplay assignment
    ('Door', '机库大门（失效开启）'), ('Robot', '静态机械臂（运行时隐藏）'),
    ('RoofTruss', '屋顶桁架/屋面'), ('Roof', '屋顶桁架/屋面'), ('Column', '柱子/连接件'),
    ('Aging', '做旧散布物'), ('Damage', '损坏区'), ('ServiceCabinet', '电源/冷却/液压柜'),
    ('Catwalk', '东侧走廊+楼梯'), ('EastStair', '东侧走廊+楼梯'), ('MidLanding', '东侧走廊+楼梯'),
    ('TopLanding', '东侧走廊+楼梯'), ('StairLanding', '东侧走廊+楼梯'),
    ('Storage', '储物区'), ('RackStock', '储物区'), ('Stores', '储物区'), ('Crane', '行车吊'),
    ('ControlRoom', '控制室'), ('ControlConsole', '控制室'), ('ControlChair', '控制室'),
    ('Maintenance', '维修平台+楼梯'), ('Tool', '工具桌/工具墙/工具车'), ('Bench', '工具桌/工具墙/工具车'),
    ('Wall', '墙体'), ('Hangar', '墙体'), ('West', '墙体'), ('RearWall', '墙体'),
    ('Floor', '地面/标线'), ('BayCorner', '地面/标线'), ('AircraftTowLane', '地面/标线'),
    ('RearServiceRoad', '地面/标线'), ('MaintenanceBay', '地面/标线'), ('OldLandingGear', '地面/标线'),
    ('Mars', '火星外景'), ('Exterior', '火星外景'), ('Apron', '火星外景'),
    ('Lamp', '灯具'), ('Cover', '货箱/掩体'),
]

# Godot coordinates (x, z); +Z toward the main door. Waypoints follow walkable floor.
ROUTES = {
    '出生点→登机位（经左侧维修梯）': [(-6.8, 6.6), (-6.8, 2.85), (-6.0, -1.9)],
    '出生点→工具桌': [(-6.8, 6.6), (-9.0, 6.0), (-10.1, -2.6)],
    '出生点→控制室电脑（经东侧楼梯+走廊，爬升 5.2 m）': [(-6.8, 6.6), (0, 14), (13.9, 13.0), (13.9, 8.2), (13.9, 6.4),
                                         (13.9, 1.6), (13.9, -10.3), (12.4, -10.3), (9.0, -9.5)],
    '工具桌→控制室电脑': [(-10.1, -2.6), (-8.5, 6.5), (0, 14), (13.9, 13.0), (13.9, 1.6), (13.9, -10.3), (9.0, -9.5)],
    '控制室电脑→登机位': [(9.0, -9.5), (13.9, -10.3), (13.9, 1.6), (13.9, 13.0), (0, 14), (-6.8, 6.6),
                     (-6.8, 2.85), (-6.0, -1.9)],
    '出生点→门口': [(-6.8, 6.6), (0, 20), (0, 29)],
}


def main():
    raw = GLB.read_bytes()
    clen = struct.unpack_from('<I', raw, 12)[0]
    gltf = json.loads(raw[20:20 + clen])
    acc = gltf['accessors']
    ref = json.loads(REF.read_text())
    bounds, assign = ref['expected_bounds_blender'], ref['assignments']

    def tris(mesh_index):
        return sum(acc[p['indices']]['count'] // 3 for p in gltf['meshes'][mesh_index]['primitives'] if 'indices' in p)

    def zone(name):
        if assign.get(name) == 'Aircraft_Root_Gameplay':
            return '飞机 ARES-07'
        return next((z for prefix, z in ZONES if name.startswith(prefix)), '其他')

    rows = collections.defaultdict(lambda: {'meshes': 0, 'triangles': 0, 'tiny_parts': 0})
    shared = collections.Counter(n['mesh'] for n in gltf['nodes'] if 'mesh' in n)
    for node in gltf['nodes']:
        if 'mesh' not in node:
            continue
        name = node.get('name', '')
        row = rows[zone(name)]
        row['meshes'] += 1
        row['triangles'] += tris(node['mesh'])
        bb = bounds.get(name) or bounds.get(re.sub(r'_(\d{3})$', r'.\1', name))
        if bb and math.dist(bb['min'], bb['max']) < TINY_DIAG_M:
            row['tiny_parts'] += 1
    total = {k: sum(r[k] for r in rows.values()) for k in ('meshes', 'triangles', 'tiny_parts')}
    zones = sorted(({'zone': z, **r} for z, r in rows.items()), key=lambda r: -r['meshes'])
    (BATCH / 'data/zone_breakdown.json').write_text(json.dumps({
        'source': str(GLB.relative_to(ROOT)),
        'mesh_nodes': total['meshes'], 'unique_meshes': len(gltf['meshes']),
        'meshes_used_more_than_once': sum(1 for c in shared.values() if c > 1),
        'primitives': sum(len(m['primitives']) for m in gltf['meshes']),
        'materials': len(gltf['materials']), 'images': len(gltf['images']),
        'triangles': total['triangles'], 'tiny_part_threshold_m': TINY_DIAG_M,
        'tiny_parts': total['tiny_parts'], 'zones': zones}, ensure_ascii=False, indent=2) + '\n')

    routes = []
    for label, pts in ROUTES.items():
        length = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
        routes.append({'route': label, 'metres': round(length, 1),
                       'walk_s': round(length / WALK, 1), 'sprint_s': round(length / SPRINT, 1), 'waypoints_xz': pts})
    (BATCH / 'data/walk_routes.json').write_text(json.dumps({
        'note': '折线估算（平面距离，不含爬楼额外时间）；速度取 player.gd 的 walk_speed 3.4 / sprint_speed 6.2 m/s',
        'routes': routes}, ensure_ascii=False, indent=2) + '\n')
    for z in zones:
        print(f"{z['zone']:24s} {z['meshes']:5d} {z['triangles']:7d} {z['tiny_parts']:4d}")
    print('TOTAL', total)
    for r in routes:
        print(f"{r['route']}: {r['metres']} m, walk {r['walk_s']} s, sprint {r['sprint_s']} s")


if __name__ == '__main__':
    main()
