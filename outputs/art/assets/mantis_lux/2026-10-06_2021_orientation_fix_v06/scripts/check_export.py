import bpy,json,time,sys
from pathlib import Path
R=Path(__file__).resolve().parent.parent
start=time.monotonic();bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(R/'exports/mantis_lux_exterior_v06.glb'))
expected=json.loads((R/'data/export_expected.json').read_text());actual={o.name:o for o in bpy.data.objects if o.type=='MESH'};results=[]
def ck(n,p,d=None):results.append({'name':n,'passed':bool(p),'detail':d})
ck('mesh_names_preserved',set(expected)==set(actual),{'expected':len(expected),'actual':len(actual)})
max_error=0;bad=[]
for name,rec in expected.items():
 if name not in actual:continue
 o=actual[name];v=[o.matrix_world@p.co for p in o.data.vertices]
 lo=[min(p[i] for p in v) for i in range(3)];hi=[max(p[i] for p in v) for i in range(3)]
 err=max(abs(a-b) for a,b in zip(lo+hi,rec['bounds_min']+rec['bounds_max']));max_error=max(max_error,err)
 if err>.02:bad.append(name)
ck('mesh_world_bounds_within_2cm',not bad,{'max_error_m':max_error,'bad':bad})
ck('two_broad_stern_weapon_pivot_chains',all(bpy.data.objects['weapon.%d.pitch'%i].parent.name=='weapon.%d.yaw'%i for i in [0,1]))
ck('laser_focus_and_recoil_hierarchy',bpy.data.objects['laser.inner_focus'].parent.name=='laser.focus_pivot' and bpy.data.objects['laser.focus_pivot'].parent.name=='laser.recoil' and bpy.data.objects['laser.recoil'].parent.name=='laser.mount')
ck('entry_slide_and_nine_map_modules',all('entry.door.slide.'+str(i) in bpy.data.objects for i in [-1,1]) and all('r%02d.floor'%i in actual for i in range(1,10) if i!=4) and 'hub.main.floor.S' in actual)
ck('lift_platform_and_stair_geometry',bpy.data.objects['lift.platform'].parent.name=='lift.platform.pivot' and all(n+'.treads' in actual for n in ['hub.stair.lower.A','hub.stair.lower.B','hub.stair.main.A','hub.stair.main.B','backup.engineering','core_access.descent']))
ck('stable_ids_exported',all(o.get('asset_id')==o.name for o in actual.values()))
materials=set(m.name for o in actual.values() for m in o.data.materials if m)
expected_materials=set(n for rec in expected.values() for n in rec['materials'])
ck('materials_preserved',materials==expected_materials,sorted(materials))
ck('no_game_or_absolute_asset_dependencies',not any(i.source=='FILE' and not i.packed_file and i.filepath for i in bpy.data.images))
ck('exterior detail pivots preserved',all(bpy.data.objects['ext.weapon.%d.sleeve.-1.0'%i].parent.name=='weapon.%d.recoil'%i for i in [0,1]) and bpy.data.objects['ext.laser.focus_shoe.00'].parent.name=='laser.focus_pivot')
ck('pointed bow gun assemblies absent',not any(o.name.startswith(('weapon.2.','weapon.3.','ext.weapon.2.','ext.weapon.3.')) for o in bpy.data.objects))
ck('new nozzle articulation exported',all(bpy.data.objects['next.drive.%d.petal.%02d.blade'%(s,j)].parent.name=='next.drive.%d.petal.%02d.pivot'%(s,j) for s in [-1,1] for j in range(12)))
from mathutils import Vector
ck('exported exhaust direction minus Y',all((bpy.data.objects['next.drive.%d.mount'%s].matrix_world.to_3x3()@Vector((0,1,0))).normalized().y<-.999 for s in [-1,1]))
result={'passed':all(r['passed'] for r in results),'checks':results,'import_seconds':time.monotonic()-start,'note':'Blender glTF roundtrip only; target Godot appearance/performance not tested.'}
(R/'data/export_check.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['passed']
