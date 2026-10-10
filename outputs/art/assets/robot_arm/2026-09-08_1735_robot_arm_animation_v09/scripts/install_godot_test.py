import json,shutil,hashlib
from pathlib import Path
B=Path(__file__).resolve().parents[1];P=next(p for p in B.parents if (p/'AGENTS.md').is_file());G=P/'godot_project'
assert len(json.loads((B/'data/glb_roundtrip_validation.json').read_text()))==2
T=G/'v09_robot_test';T.mkdir(exist_ok=True)
for fn in ['robot_animation_test.tscn','robot_animation_test.gd','automated_validation.gd','validate_test_controls.gd','inspect_import.gd']:shutil.copy2(B/'godot'/fn,T/fn)
shutil.copy2(B/'data/blender_pose_reference.json',T/'blender_pose_reference.json');shutil.copy2(B/'data/contact_events.json',T/'contact_events.json')
for fn in ['RobotArm_ARES_Service_v09.glb','Red_Horizon_ARES07_Aircraft_v09.glb']:
 target=G/'assets'/fn
 shutil.copy2(B/'models'/fn,target)
 res='res://assets/'+fn;cache='res://.godot/imported/'+fn+'-'+hashlib.md5(res.encode()).hexdigest()+'.scn'
 config=f'''[remap]

importer="scene"
importer_version=1
type="PackedScene"
path="{cache}"

[deps]
source_file="{res}"
dest_files=["{cache}"]

[params]
nodes/root_type=""
nodes/root_name=""
nodes/apply_root_scale=true
nodes/root_scale=1.0
nodes/import_as_skeleton_bones=false
nodes/use_name_suffixes=false
nodes/use_node_type_suffixes=false
meshes/ensure_tangents=true
meshes/generate_lods=false
meshes/create_shadow_meshes=true
meshes/light_baking=0
skins/use_named_skins=true
animation/import=true
animation/fps=24
animation/trimming=false
animation/remove_immutable_tracks=false
animation/import_rest_as_RESET=true
import_script/path=""
materials/extract=0
_subresources={{
"nodes": {{
"PATH:AnimationPlayer": {{
"optimizer/enabled": false,
"compression/enabled": false
}}
}}
}}
gltf/naming_version=2
gltf/embedded_image_handling=1
'''
 target.with_suffix('.glb.import').write_text(config)
print('INSTALLED_ISOLATED_GODOT_TEST',T)
