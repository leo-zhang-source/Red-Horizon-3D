import sys,itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from animation_design import *
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=str(B/'models/Red_Horizon_ARES07_Aircraft_v09.blend'));s=bpy.context.scene;rig=bpy.data.objects['RIG_RobotArm'];bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
airvs=[];airps=[]
for o in bpy.data.collections['Aircraft'].all_objects:
 if o.type not in {'MESH','CURVE'}:continue
 e=o.evaluated_get(dg);m=e.to_mesh();offset=len(airvs);airvs.extend(e.matrix_world@v.co for v in m.vertices);airps.extend([v+offset for v in p.vertices] for p in m.polygons);e.to_mesh_clear()
airtree=BVHTree.FromPolygons(airvs,airps);robot=[o for o in bpy.data.collections['EXPORT_RobotArm'].objects if o.type=='MESH'];major=[o for o in robot if any(o.name.startswith(p) for p in ['EXP_Robot_Pivot_','EXP_Robot_ArmSegment_','EXP_Robot_Joint_']) and 'CoverBolt' not in o.name]
results=[];failures=[]
for name,count in NAMES.items():
 rig.animation_data.action=bpy.data.actions[name]
 for f in range(1,count+1):
  apply_design(name,f);s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();r=attachment_metrics(rig);r.update(clip=name,frame=f);r['min_z']=100;r['aircraft_intersections']=[];r['hose_shell_intersections']=[];minclear=100;clearobj='';geos={}
  for o in robot:
   e=o.evaluated_get(dg);m=e.to_mesh();vs=[e.matrix_world@v.co for v in m.vertices];ps=[list(p.vertices) for p in m.polygons];edges=[tuple(e.vertices) for e in m.edges];e.to_mesh_clear();tree=BVHTree.FromPolygons(vs,ps);geos[o.name]=(vs,ps,tree);r['min_z']=min(r['min_z'],min(v.z for v in vs))
   if tree.overlap(airtree):r['aircraft_intersections'].append(o.name)
   if o.name.startswith('EXP_Robot_Tool'):continue
   # Vertices + 2 cm-spaced mesh edges; subtract 1 cm for edge sampling uncertainty.
   dmin=min(airtree.find_nearest(v)[3] for v in vs)
   if dmin<minclear+.05:
    for a,b in edges:
     va,vb=vs[a],vs[b];n=max(1,math.ceil((va-vb).length/.02))
     for k in range(1,n):dmin=min(dmin,airtree.find_nearest(va.lerp(vb,k/n))[3])
    if dmin<minclear:minclear=dmin;clearobj=o.name
  for i in range(3):
   vs,ps,_=geos[f'EXP_Robot_HydraulicHose_{i}'];ht=BVHTree.FromPolygons(vs,[p for p in ps if min(p)>=36 and max(p)<456])
   for o in major:
    if ht.overlap(geos[o.name][2]):r['hose_shell_intersections'].append([i,o.name])
  r['body_aircraft_edge_sample_min_m']=minclear;r['body_aircraft_conservative_edge_clearance_m']=minclear-.01;r['nearest_body']=clearobj
  bad=(r['min_z']<-.005 or bool(r['aircraft_intersections']) or bool(r['hose_shell_intersections']) or minclear-.01<.03 or any(max(h['endpoint_error_m'])>=.01 for h in r['hoses']))
  if bad:failures.append({'clip':name,'frame':f,'clearance':minclear,'object':clearobj,'hits':r['aircraft_intersections'],'hose_hits':r['hose_shell_intersections']})
  results.append(r)
 print('GEOMETRY_CLIP_CHECK',name,'frames',count,'failures',len(failures),flush=True)
(B/'data/baked_geometry_validation.json').write_text(json.dumps({'status':'PASS' if not failures else 'FAIL','frames':results,'failures':failures,'clearance_method':'BVH triangle intersection and body vertices/edges sampled <= 0.02 m against all aircraft triangles, reporting sampled minimum minus 0.01 m; triangle interior containment not independently certified. Joint mating contacts follow baseline assembly classification.'},indent=2))
print('BAKED_GEOMETRY_RESULT',len(failures),failures[:12],flush=True);assert not failures
# Inspect exporter API from installed Blender version, no guessed option names.
props=bpy.ops.export_scene.gltf.get_rna_type().properties
(B/'data/gltf_exporter_options.json').write_text(json.dumps({p.identifier:{'type':p.type,'default':getattr(p,'default',None),'enum':[i.identifier for i in p.enum_items] if p.type=='ENUM' else None} for p in props if p.identifier!='rna_type'},indent=2))
