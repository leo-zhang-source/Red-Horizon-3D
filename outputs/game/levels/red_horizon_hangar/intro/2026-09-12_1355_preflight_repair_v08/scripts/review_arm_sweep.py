from pathlib import Path
import bpy,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
B=Path(__file__).resolve().parent.parent
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
dg=bpy.context.evaluated_depsgraph_get()
def worldtree(objects):
 vs=[];fs=[];names=[]
 for ob in objects:
  if ob.type not in ['MESH','CURVE']:continue
  e=ob.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles();off=len(vs)
  for v in m.vertices:
   p=e.matrix_world@v.co;vs.append(Vector((p.x,p.z,-p.y)))
  for t in m.loop_triangles:fs.append(tuple(off+i for i in t.vertices));names.append(ob.name)
  e.to_mesh_clear()
 return BVHTree.FromPolygons(vs,fs,all_triangles=True),names
plane=[o for o in bpy.data.objects if o.name.startswith('Aircraft_') and not any(x in o.name for x in ['WheelChock','ServiceSocketPlug','ServiceSocketLockRing','ServiceSocketBoot','RemovedEngineCowl'])]
env=[o for o in bpy.data.objects if not o.name.startswith(('Aircraft_','Robot_','PowerCable_','Review_'))]
air,anames=worldtree(plane);world,wnames=worldtree(env)
import numpy as np
raw=json.loads((B/'data/arm_pose_sweep.json').read_text())
def mat(t):
 m=np.eye(4);m[:3,:]=np.array(t).T;return m
assets=[]
for mesh in raw['assets']:
 surfaces=[];faces=[];offset=0
 for a in mesh['surfaces']:
  v=np.column_stack([np.array(a['vertices']),np.ones(len(a['vertices']))])
  ids=np.array(a['indices']).reshape(-1,3);faces.extend((ids+offset).tolist());offset+=len(v)
  if a['bones']:
   bones=np.array(a['bones']).reshape(len(v),-1);weights=np.array(a['weights']).reshape(len(v),-1)
   groups=[]
   for bind in np.unique(bones):
    w=np.sum(np.where(bones==bind,weights,0),axis=1);indices=np.where(w>0)[0]
    if not len(indices):continue
    groups.append((mesh['binds'][bind]['bone'],indices,(v[indices]@mat(mesh['binds'][bind]['pose']).T)*w[indices,None]))
   surfaces.append((len(v),groups,None))
  else:surfaces.append((len(v),[],v@mat(mesh['world']).T))
 assets.append((mesh['name'],surfaces,faces))
result={'samples':len(raw['frames']),'scenarios':21,'aircraft':[],'self':[],'world':[],'final_bounds':[]}
for fi,fr in enumerate(raw['frames']):
 poses=[mat(p) for p in fr['poses']];trees={};mins=[];maxs=[]
 for name,surfaces,faces in assets:
  vertices=[]
  for n,groups,fixed in surfaces:
   v=np.zeros((n,4)) if fixed is None else fixed.copy()
   for bone,indices,points in groups:v[indices]+=points@poses[bone].T
   vertices.append(v[:,:3])
  vs=np.concatenate(vertices)
  tree=BVHTree.FromPolygons(vs.tolist(),faces,all_triangles=True);trees[name]=tree
  overlaps=tree.overlap(air)
  if overlaps:result['aircraft'].append({'scenario':fr['scenario'],'t':fr['time'],'moving':name,'fixed':sorted(set(anames[j] for _,j in overlaps))})
  if fr['time']>=1.0:
   overlaps=tree.overlap(world)
   if overlaps:result['world'].append({'scenario':fr['scenario'],'t':fr['time'],'moving':name,'fixed':sorted(set(wnames[j] for _,j in overlaps))})
  mins.append(vs.min(axis=0));maxs.append(vs.max(axis=0))
 for i,j in [(0,2),(0,3),(1,3)]:
  if trees['EXP_Robot_ArmSegment_'+str(i)].overlap(trees['EXP_Robot_ArmSegment_'+str(j)]):result['self'].append({'scenario':fr['scenario'],'t':fr['time'],'links':[i,j]})
 if fr['time']>=4.5:result['final_bounds'].append({'scenario':fr['scenario'],'min':np.min(mins,axis=0).tolist(),'max':np.max(maxs,axis=0).tolist()})
 if fi%200==0:print('GEOMETRY_PROGRESS',fi,flush=True)
(B/'data/arm_sweep_review.json').write_text(json.dumps(result,indent=2))
print({k:len(v) if isinstance(v,list) else v for k,v in result.items()},flush=True)
assert not result['aircraft'] and not result['self'], 'Arm sweep geometry overlaps'
