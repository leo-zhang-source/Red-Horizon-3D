from pathlib import Path
import bpy,bmesh,json,hashlib,math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent

def evaluated(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[tuple(o.matrix_world@p.co) for p in m.vertices];faces=[tuple(f.vertices) for f in m.polygons];tri=[tuple(t.vertices) for t in m.loop_triangles];e.to_mesh_clear();return v,faces,tri

def bv(parts):
 v=[];t=[];owner=[]
 for n,(vs,fs,ts) in parts.items():
  offset=len(v);v.extend(vs);t.extend(tuple(i+offset for i in f) for f in ts);owner.extend([n]*len(ts))
 return BVHTree.FromPolygons(v,t,all_triangles=True),owner

def z_at(tree,x,y):
 p,n,i,d=tree[0].ray_cast(Vector((x,y,1000)),Vector((0,0,-1)),2000)
 if p is None:raise RuntimeError('No actual support surface at '+repr((x,y)))
 return p.z

def upper_triangles(parts):
 tree=bv(parts);out=[]
 for name,(vs,fs,ts) in parts.items():
  for f in ts:
   p=[Vector(vs[i]) for i in f];n=(p[1]-p[0]).cross(p[2]-p[0]);c=sum(p,Vector())/3
   if abs(n.z)>1e-7 and abs(z_at(tree,c.x,c.y)-c.z)<.001:out.append(p if n.z>0 else p[::-1])
 return out

def clip(subject,bound):
 area=sum(bound[i][0]*bound[(i+1)%len(bound)][1]-bound[(i+1)%len(bound)][0]*bound[i][1] for i in range(len(bound)))
 if area<0:bound=bound[::-1]
 out=list(subject)
 for a,b in zip(bound,bound[1:]+bound[:1]):
  def side(p):return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
  inp=out;out=[]
  if not inp:break
  s=inp[-1];ds=side(s)
  for e in inp:
   de=side(e)
   if (de>=-1e-8)!=(ds>=-1e-8):out.append(s+(e-s)*(ds/(ds-de)))
   if de>=-1e-8:out.append(e)
   s=e;ds=de
 # Remove duplicate consecutive points.
 clean=[]
 for p in out:
  if not clean or (p-clean[-1]).length>1e-6:clean.append(p)
 if len(clean)>1 and (clean[0]-clean[-1]).length<1e-6:clean.pop()
 return clean

def surface_solid(tris,cells,top,bottom_offset=.005):
 points=[];lookup={};polygons=[];seen=set()
 def vertex(p):
  key=tuple(round(float(x),3) for x in p)
  if key in lookup:return lookup[key]
  point=Vector(key)
  for j,q in enumerate(points):
   if (point-q).length<=.0015:lookup[key]=j;return j
  lookup[key]=len(points);points.append(point);return lookup[key]
 for cell in cells:
  for tri in tris:
   poly=clip(tri,cell)
   if len(poly)<3:continue
   area=abs(sum(poly[i].x*poly[(i+1)%len(poly)].y-poly[(i+1)%len(poly)].x*poly[i].y for i in range(len(poly))))
   if area<1e-6:continue
   raw=[vertex(p) for p in poly];ids=[]
   for j in raw:
    if not ids or ids[-1]!=j:ids.append(j)
   if len(ids)>1 and ids[0]==ids[-1]:ids.pop()
   if len(set(ids))<3:continue
   key=tuple(sorted(ids))
   if key not in seen:seen.add(key);polygons.append(ids)
 if not polygons:raise RuntimeError('Empty clipped contact solid')
 # All neighboring polygon boundaries use the same subdivided edges. This closes T junctions.
 topfaces=[];original_points=list(points)
 for ids in polygons:
  outline=[]
  for a,b in zip(ids,ids[1:]+ids[:1]):
   pa=points[a];pb=points[b];delta=pb-pa;length2=delta.length_squared
   if length2<1e-12:continue
   hits=[(0.0,a)]
   for j,p in enumerate(original_points):
    if j in [a,b]:continue
    t=(p-pa).dot(delta)/length2
    if .0000001<t<.9999999 and (p-(pa+delta*t)).length<.002:hits.append((t,j))
   hits.sort();outline.extend(j for t,j in hits)
  clean=[]
  for j in outline:
   if not clean or (points[j]-points[clean[-1]]).length>.000001:clean.append(j)
  if len(clean)>1 and clean[0]==clean[-1]:clean.pop()
  center=sum((points[j] for j in clean),Vector())/len(clean);ci=vertex(center);center=points[ci]
  for a,b in zip(clean,clean[1:]+clean[:1]):
   if len({ci,a,b})==3 and (points[a]-center).cross(points[b]-center).length>1e-8:topfaces.append((ci,a,b))
 n=len(points);vs=[(p.x,p.y,p.z+bottom_offset) for p in points]+[(p.x,p.y,top(p)) for p in points]
 for a,b in zip(vs[:n],vs[n:]):
  if b[2]-a[2]<.001:raise RuntimeError('Contact solid has no thickness '+repr((a,b)))
 fs=[tuple(reversed(f)) for f in topfaces]+[tuple(i+n for i in f) for f in topfaces];edges={}
 for f in topfaces:
  for a,b in zip(f,f[1:]+f[:1]):edges.setdefault(tuple(sorted((a,b))),[]).append((a,b))
 for e,uses in edges.items():
  if len(uses)==1:a,b=uses[0];fs.append((a,b,b+n,a+n))
 return vs,fs

def annular_cells(r0,r1,a0,a1,steps=8):
 result=[]
 for k in range(steps):
  a=a0+(a1-a0)*k/steps;b=a0+(a1-a0)*(k+1)/steps
  result.append([(r0*math.cos(a),-67.5+r0*math.sin(a)),(r1*math.cos(a),-67.5+r1*math.sin(a)),(r1*math.cos(b),-67.5+r1*math.sin(b)),(r0*math.cos(b),-67.5+r0*math.sin(b))])
 return result

def assign_mesh(name,vs,fs,mat,collection=None):
 o=bpy.data.objects.get(name)
 inv=o.matrix_world.inverted() if o is not None else Matrix.Identity(4)
 me=bpy.data.meshes.new(name+'.sample_mesh');me.from_pydata([tuple(inv@Vector(p)) for p in vs],[],fs);me.update();bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.001);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.materials.append(mat)
 if o is None:
  o=bpy.data.objects.new(name,me);collection.objects.link(o);o['asset_id']=name;o['module']='core_contact_sample'
 else:o.data=me
 return o

def snapshot():
 def mrec(m):
  out={'nodes':[],'links':[]}
  if hasattr(m,'diffuse_color'):out['color']=list(m.diffuse_color)
  if m.use_nodes:
   for n in m.node_tree.nodes:
    ins=[]
    for i in n.inputs:
     if hasattr(i,'default_value'):
      x=i.default_value
      try:x=list(x)
      except TypeError:pass
      if not isinstance(x,(float,int,list,str,bool,type(None))):x=str(x)
      ins.append((i.name,x))
    out['nodes'].append((n.name,n.bl_idname,ins))
   out['links']=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]
  return out
 objects={}
 for o in bpy.data.objects:
  rec={'type':o.type,'matrix':[list(r) for r in o.matrix_world],'basis':[list(r) for r in o.matrix_basis],'parent':o.parent.name if o.parent else None,'hide':[o.hide_render,o.hide_viewport,o.hide_get()],'props':{k:str(v) for k,v in o.items()},'materials':[m.name if m else None for m in o.data.materials] if hasattr(o.data,'materials') else []}
  if o.type=='MESH':rec['geometry']=hashlib.sha256(repr(evaluated(o)).encode()).hexdigest()
  elif o.type=='LIGHT':rec['light']=[o.data.type,o.data.energy,list(o.data.color)]
  elif o.type=='CAMERA':rec['camera']=[o.data.type,o.data.lens,o.data.ortho_scale,o.data.clip_start,o.data.clip_end]
  objects[o.name]=rec
 return {'objects':objects,'materials':{m.name:mrec(m) for m in bpy.data.materials},'worlds':{m.name:mrec(m) for m in bpy.data.worlds}}
