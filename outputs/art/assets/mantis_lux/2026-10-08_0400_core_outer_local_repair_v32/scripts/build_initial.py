"""P13 one registered initial candidate; only exact listed base-cap/foot-bottom mesh edits."""
import sys,time,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from read_utils import *
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent;T=time.monotonic();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();I=json.loads((R/'data/inputs.json').read_text());P=json.loads((R/'data/parameters.json').read_text())
for x in I:assert sha(ROOT/x['path'])==x['sha256']
candidate=R/'workfiles/outer_local_initial.blend';assert not candidate.exists(),'No overwrites or automatic geometry correction permitted';src=ROOT/I[0]['path'];bpy.ops.wm.open_mainfile(filepath=str(src));before=scene_snapshot();assert len(before['objects'])==1943
# Base only removes the outer-region interior vertices explicitly listed; all retained local coordinates copied exactly.
base=bpy.data.objects[P['base']['object']];shoe=bpy.data.objects[P['shoe']['object']];assert base.data.users==shoe.data.users==1
baseold=[v.co.copy() for v in base.data.vertices];shoeld=[v.co.copy() for v in shoe.data.vertices];basemats=[m for m in base.data.materials];shoemats=[m for m in shoe.data.materials]
bprops=[(f.material_index,f.use_smooth) for f in base.data.polygons];sprops=[(f.material_index,f.use_smooth) for f in shoe.data.polygons];mapping=P['base']['original_to_new_vertex'];basevertices=[baseold[int(i)] for i,j in sorted(mapping.items(),key=lambda x:x[1])]
base.data.clear_geometry();base.data.from_pydata(basevertices,[],P['base']['new_polygons']);base.data.update()
for i,f in enumerate(base.data.polygons):
 original=P['base']['new_polygon_source_ids'][i];f.material_index=bprops[original][0] if original is not None else 0;f.use_smooth=bprops[original][1] if original is not None else False
shoevertices=shoeld[:];inv=shoe.matrix_world.inverted()
for x in P['shoe']['lower_vertex_Z_updates']:
 i=x['old_vertex'];shoevertices[i]=inv@Vector((x['xy'][0],x['xy'][1],x['new_z']))
shoe.data.clear_geometry();shoe.data.from_pydata(shoevertices,[],P['shoe']['new_polygons']);shoe.data.update()
for f,(mat,smooth) in zip(shoe.data.polygons,sprops):f.material_index=mat;f.use_smooth=smooth
assert list(base.data.materials)==basemats and list(shoe.data.materials)==shoemats
bpy.context.view_layer.update();after=scene_snapshot();targets={base.name,shoe.name};changed=[n for n in before['objects'] if before['objects'][n]!=after['objects'][n]];assert set(changed)<=targets and set(before['objects'])==set(after['objects']);assert before['materials']==after['materials'] and before['worlds']==after['worlds'];assert sha(src)==I[0]['sha256']
bpy.ops.wm.save_as_mainfile(filepath=str(candidate));assert sha(src)==I[0]['sha256']
for n,d in [('source_snapshot',before),('built_snapshot',after)]: (R/'data'/f'{n}.json').write_text(json.dumps(d,indent=2))
result={'assignment':P['assignment'],'initial_candidate':1,'automatic_geometry_corrections_used':0,'candidate_path':str(candidate.relative_to(ROOT)),'candidate_sha256':sha(candidate),'parameters_sha256':sha(R/'data/parameters.json'),'changed_objects':changed,'objects':len(after['objects']),'seconds':time.monotonic()-T,'peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'blender':bpy.app.version_string,'executable':bpy.app.binary_path,'status':'built_unaccepted_pending_reopen_checks_and_views'};(R/'data/build_result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
