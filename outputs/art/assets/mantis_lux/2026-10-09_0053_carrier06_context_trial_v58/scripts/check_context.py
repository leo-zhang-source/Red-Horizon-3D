"""Read-only actual source/reopened-context comparison, separate from assembly."""
import sys,json,hashlib,time
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from read_utils import bpy,scene_snapshot,geometry,digest
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());R=Path(__file__).resolve().parents[1];A=json.loads((R/'data/assembly_result.json').read_text());N=A['target'];T=time.monotonic()
def props(o):return {'world':[list(r) for r in o.matrix_world],'basis':[list(r) for r in o.matrix_basis],'parent':o.parent.name if o.parent else None,'materials':[m.name if m else None for m in o.data.materials],'collections':sorted(c.name for c in o.users_collection),'visibility':[o.hide_render,o.hide_viewport,o.hide_get()],'custom':{k:str(v) for k,v in o.items()},'modifiers':[(m.name,m.type,m.show_render,m.show_viewport) for m in o.modifiers]}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for ref in list(A['inputs'].values())+[A['output']]:assert sha(ROOT/ref['path'])==ref['sha256']
bpy.ops.wm.open_mainfile(filepath=str(ROOT/A['inputs']['source']['path']));before=scene_snapshot();target_before=props(bpy.data.objects[N]);presentation={'camera':bpy.context.scene.camera.name if bpy.context.scene.camera else None,'world':bpy.context.scene.world.name if bpy.context.scene.world else None,'color':bpy.context.scene.view_settings.view_transform}
bpy.ops.wm.open_mainfile(filepath=str(ROOT/A['output']['path']));after=scene_snapshot();changed=[n for n,h in before['objects'].items() if n!=N and after['objects'].get(n)!=h]
checks={'1942_non_target_exact':len(before['objects'])==1943 and not changed and set(before['objects'])==set(after['objects']),'target_nonmesh_exact':target_before==props(bpy.data.objects[N]),'fixed_candidate_target_exact':digest(geometry(bpy.data.objects[N]))==A['candidate_geometry_digest'],'materials_worlds_counts_exact':all(before[k]==after[k] for k in ['materials','worlds','datablock_counts']),'scene_presentation_exact':presentation=={'camera':bpy.context.scene.camera.name if bpy.context.scene.camera else None,'world':bpy.context.scene.world.name if bpy.context.scene.world else None,'color':bpy.context.scene.view_settings.view_transform}}
deps=[]
for x in bpy.data.images:
 if x.source=='FILE' and x.filepath:deps.append({'type':'image','name':x.name,'path':x.filepath,'available':bool(x.packed_file) or Path(bpy.path.abspath(x.filepath)).exists()})
for x in bpy.data.libraries:deps.append({'type':'library','name':x.name,'path':x.filepath,'available':Path(bpy.path.abspath(x.filepath)).exists()})
checks['external_dependencies_available']=all(x['available'] for x in deps)
result={'passed':all(checks.values()),'checks':checks,'changed_non_target':changed,'dependencies':deps,'input':A['output'],'counts':after['datablock_counts'],'seconds':time.monotonic()-T,'visual_and_C_acceptance':'pending','scope':'context protection and exact transfer only; carrier06 full geometry/contact acceptance belongs to C'}
for name,data in [('context_check',result),('scene_before',before),('scene_after',after)]:(R/'data'/f'{name}.json').write_text(json.dumps(data,indent=2))
print(json.dumps(result));assert result['passed']
