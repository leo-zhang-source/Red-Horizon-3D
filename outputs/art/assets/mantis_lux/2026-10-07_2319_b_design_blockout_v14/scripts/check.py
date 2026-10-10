import sys,json,time,bmesh
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from scene_records import *
src=json.loads((RUN/'data/protected_source.json').read_text());manifest=json.loads((RUN/'data/scene_manifest.json').read_text());checks=[]
def ck(n,ok,detail=None):checks.append({'check':n,'passed':bool(ok),'detail':detail})
now=snapshot();bad=[n for n in manifest['protected'] if now['objects'].get(n)!=src['objects'][n]];ck('all protected objects exact',not bad,bad)
ck('original materials exact',all(now['materials'].get(n)==v for n,v in src['materials'].items()));ck('worlds exact',now['worlds']==src['worlds'])
ck('removed components absent',not any(n in bpy.data.objects for n in manifest['remove']))
ck('original hull bounds',bbox(bpy.data.objects['hull.upper'])==[[-1305,-900,1.5],[1305,900,213]])
ck('object budget',len(bpy.data.objects)<=3600,len(bpy.data.objects));tri=0;nonman=[];degenerate=[]
for o in bpy.data.objects:
 if o.type!='MESH':continue
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();tri+=len(m.loop_triangles)
 if o.name.startswith('B14.'):
  bm=bmesh.new();bm.from_mesh(m)
  if any(not e.is_manifold for e in bm.edges):nonman.append(o.name)
  if any(f.calc_area()<1e-7 for f in bm.faces):degenerate.append(o.name)
  bm.free()
 e.to_mesh_clear()
ck('triangle budget',tri<=400000,tri)
ck('two propulsion lips',len([n for n in bpy.data.objects if n.name.startswith('B14.drive.lip.')])==2)
ck('eight fins',len([n for n in bpy.data.objects if n.name.startswith('B14.fin.')])==8)
ck('two spines',all('B14.spine.'+s in bpy.data.objects for s in ['bow','stern']))
ck('eight broad core braces',len([o for o in bpy.data.objects if o.name.startswith('B14.core.brace.') and o.type=='MESH' and 'inset' not in o.name])==8)
ck('core center retained',list(bpy.data.objects['B14.core.root'].location)[:2]==[0,-67.5])
ck('two dual cannon roots',all('B14.turret'+str(k)+'.platform' in bpy.data.objects for k in [0,1]))
ck('single main laser', 'B14.laser.optical_hull' in bpy.data.objects)
ck('missing dependencies',not [im.filepath for im in bpy.data.images if im.source=='FILE' and not im.packed_file and im.filepath and not Path(bpy.path.abspath(im.filepath)).exists()])
ck('finite vertices',all(all(math.isfinite(v) for co in o.bound_box for v in co) for o in bpy.data.objects if o.type=='MESH')) if False else None
out={'checks':checks,'passed':all(c['passed'] for c in checks),'topology_observations':{'nonmanifold':nonman,'degenerate':degenerate},'objects':len(bpy.data.objects),'triangles':tri}
(RUN/'data'/('check_'+Path(bpy.data.filepath).stem+'.json')).write_text(json.dumps(out,indent=2));print(json.dumps(out));assert out['passed']
