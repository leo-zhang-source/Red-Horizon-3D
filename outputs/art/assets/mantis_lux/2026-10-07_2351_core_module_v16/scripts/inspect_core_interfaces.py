"""Supplemental fixed-input read-only interface diagnosis; JSON output only."""
from pathlib import Path
import bpy,json,hashlib,math,time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent
I=json.loads((R/'data/inputs.json').read_text());T=time.monotonic()
def geom(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[tuple(o.matrix_world@p.co) for p in m.vertices];f=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear();return v,f
def tree(parts):
 v=[];f=[];names=[]
 for n,(vv,ff) in parts.items():
  off=len(v);v.extend(vv);f.extend(tuple(i+off for i in x) for x in ff);names.extend([n]*len(ff))
 return BVHTree.FromPolygons(v,f,all_triangles=True),names
def hit(t,p,dr,dist):
 q,n,i,d=t[0].ray_cast(Vector(p),Vector(dr),dist)
 return None if q is None else {'object':t[1][i],'distance':d,'point':list(q)}
for ent in [I['baseline'],I['candidate']]:assert hashlib.sha256((ROOT/ent['path']).read_bytes()).hexdigest()==ent['sha256']
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['baseline']['path']))
internal={o.name:geom(o) for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('core.')}
shell={o.name:geom(o) for o in bpy.data.objects if o.name in ['hull.upper','hull.lower','ext.repair_skin.upper','ext.repair_skin.lower']}
internal_tree=tree(internal)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['candidate']['path']))
core={o.name:geom(o) for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('B14.core.')}
whole={o.name:geom(o) for o in bpy.data.objects if o.type=='MESH' and not o.name.startswith('B14.core.emitter.')};whole.update(shell)
whole_tree=tree(whole)
rays=json.loads((R/'data/inspection_r3.json').read_text())['emission_rays'];emission=[]
for r in rays:
 a=math.radians(r['angle_deg']);dr=(math.cos(a),math.sin(a),0)
 emission.append({**{k:r[k] for k in ['emitter','origin','angle_deg']},'hit':hit(whole_tree,r['origin'],dr,300)})
# Compare true underside of each wide brace to surfaces below/around it on a diagnostic lattice.
support=tree({n:g for n,g in core.items() if n.startswith(('B14.core.base.','B14.core.pressure.','B14.core.basin.'))})
samples=[]
for k in range(8):
 n='B14.core.brace.'+str(k);o=bpy.data.objects[n];bv=tree({n:core[n]})
 for radius in [115,125,140,155,170,180,190]:
  for width in [-10,0,10]:
   p=o.matrix_world@Vector((width,radius,0));low=hit(bv,(p.x,p.y,150),(0,0,1),150);below=hit(support,(p.x,p.y,300),(0,0,-1),150)
   samples.append({'brace':n,'local_radius':radius,'local_width':width,'underside':low,'support_top':below,'signed_vertical_gap':low['point'][2]-below['point'][2] if low and below else None})
core_tree=tree(core);pairs=core_tree[0].overlap(internal_tree[0]);crossings=sorted(set((core_tree[1][a],internal_tree[1][b]) for a,b in pairs))
result={'source':I['candidate'],'scope':'fixed R3 complete visible mesh geometry plus restored baseline shell; no saved mutation','emission_rays':emission,'blocked_count':sum(x['hit'] is not None for x in emission),'blockers':sorted(set(x['hit']['object'] for x in emission if x['hit'])),'brace_underside_lattice':samples,'internal_core_names':list(internal),'internal_triangle_crossing_pairs':crossings,'limitations':['Lattice is diagnostic; explicit load patches still required','Zero triangle crossing cannot exclude full containment','Emission uses 216 finite rays over 300m, not continuous swept-volume test'],'seconds':time.monotonic()-T}
(R/'data/interfaces_supplement_r3.json').write_text(json.dumps(result,indent=2));print(json.dumps({'blocked':result['blocked_count'],'blockers':result['blockers'],'internal_crossing_pairs':crossings,'seconds':result['seconds']}))
for ent in [I['baseline'],I['candidate']]:assert hashlib.sha256((ROOT/ent['path']).read_bytes()).hexdigest()==ent['sha256']
