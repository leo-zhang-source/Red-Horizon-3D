import bpy,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from snapshot import object_record
R=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(R/'models/checkpoints/mantis_lux_exterior_v04.blend'));bpy.context.view_layer.update();origin=bpy.data.objects['weapon.0.mount'].matrix_world.translation.copy();before={o.name:object_record(o) for o in bpy.data.objects if o.name.startswith(('weapon.0.','ext.weapon.0.'))}
bpy.ops.wm.open_mainfile(filepath=str(R/'models/turret_detail_v04.blend'));bpy.context.view_layer.update();after={o.name:object_record(o) for o in bpy.data.objects if o.name.startswith(('weapon.0.','ext.weapon.0.'))};bad=[];maxerr=0
for name,rec in before.items():
 if name not in after:bad.append(name);continue
 a=dict(rec);b=dict(after[name]);ma=a.pop('matrix');mb=b.pop('matrix')
 for i in range(3):ma[i*4+3]-=origin[i]
 maxerr=max(maxerr,max(abs(x-y) for x,y in zip(ma,mb)))
 if a!=b:bad.append(name)
checks={'exact_module_object_set':set(before)==set(after),'geometry_materials_parents_and_properties_exact':not bad,'world_transforms_equal_after_origin_translation':maxerr<.001,'yaw_parent':bpy.data.objects['weapon.0.pitch'].parent.name=='weapon.0.yaw','recoil_detail_parent':bpy.data.objects['ext.weapon.0.sleeve.-1.0'].parent.name=='weapon.0.recoil','origin_mount':bpy.data.objects['weapon.0.mount'].location.length<.001}
r={'passed':all(checks.values()),'checks':checks,'objects':len(bpy.data.objects),'module_meshes':sum(o.type=='MESH' for o in bpy.data.objects),'max_transform_error':maxerr,'bad':bad};(R/'data/module_reopen_r1.json').write_text(json.dumps(r,indent=2));print(r);assert r['passed']
