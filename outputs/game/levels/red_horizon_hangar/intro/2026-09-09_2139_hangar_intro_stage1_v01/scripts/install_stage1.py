import json,shutil
from pathlib import Path
B=Path(__file__).resolve().parent.parent
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
m=json.loads((B/'data/input_manifest.json').read_text())
g=Path(m['godot_project']);dest=g/'场景/机库开场3D'
for n in ['art','data']:(dest/n).mkdir(parents=True,exist_ok=True)
for n in ['hangar_intro_3d.gd','hangar_intro_3d.tscn']:shutil.copy2(B/'scripts'/n,dest/n)
shutil.copy2(B/'exports/Red_Horizon_ARES07_v06_gameplay.glb',dest/'art/Red_Horizon_ARES07_v06_gameplay.glb')
d=json.loads((B/'data/gameplay_structure.json').read_text())
def convert(v):return [v[0],v[2],-v[1]]
def center(box):return [(a+b)*0.5 for a,b in zip(box['min'],box['max'])]
def add(a,b):return [x+y for x,y in zip(a,b)]
air=convert(center(d['aircraft_bounds_blender']))
stairs=convert(center(d['landmarks_blender']['MaintenancePlatform_Access_TreadModule']))
deck=convert(center(d['landmarks_blender']['MaintenancePlatform_Port_Deck']))
gate=d['landmarks_blender']['Review_DoorClearance_13x7'];gate_center=convert(center(gate))
refs={'source_blend':m['art_input'],'source_sha256':m['sha256'][m['art_input']],'aircraft_bounds_blender':d['aircraft_bounds_blender'],'godot_forward':[0,0,1],'door_nominal_size_m':[13,7],'door_review_volume_center_godot':gate_center,'stair_bounds_blender':d['landmarks_blender']['MaintenancePlatform_Access_TreadModule'],'deck_bounds_blender':d['landmarks_blender']['MaintenancePlatform_Port_Deck'],'landmarks_blender':d['landmarks_blender'],'assignments':d['assignments'],'expected_bounds_blender':d['evaluated_bounds'],'inspection_views':[{'position':add(stairs,[-5,4,7]),'target':air},{'position':add(stairs,[-2,2,3]),'target':add(deck,[1,0.8,0])},{'position':add(gate_center,[0,1,-12]),'target':gate_center}],'inspection_lights':[{'name':x['name'],'position':convert([x['matrix_world'][i][3] for i in range(3)]),'color':x['color']} for x in d['lights'] if x['type']!='SUN']}
(dest/'data/v06_reference.json').write_text(json.dumps(refs,ensure_ascii=False,indent=2))
print('Installed',dest)
