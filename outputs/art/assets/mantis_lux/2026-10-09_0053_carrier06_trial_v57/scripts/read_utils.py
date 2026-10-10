"""Shared extraction/numeric utilities; no construction or scene saving."""
import bpy,math,json,hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
AREA_EPS=1e-8;HEIGHT_EPS=1e-4;XY_EPS=1e-4;BARY_EPS=1e-8
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def geometry(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
 d={'object':o.name,'vertices':[list(e.matrix_world@v.co) for v in m.vertices],'polygons':[list(p.vertices) for p in m.polygons],'triangles':[{'id':j,'polygon':t.polygon_index,'v':list(t.vertices)} for j,t in enumerate(m.loop_triangles)]}
 e.to_mesh_clear();return d

def node_record(d):
 rec={'name':d.name,'use_nodes':d.use_nodes,'nodes':[],'links':[]}
 if hasattr(d,'diffuse_color'):rec['diffuse_color']=list(d.diffuse_color)
 if d.use_nodes:
  for n in d.node_tree.nodes:
   vals=[]
   for x in n.inputs:
    if hasattr(x,'default_value'):
     val=x.default_value
     try:val=list(val)
     except TypeError:pass
     vals.append([x.name,val if isinstance(val,(str,int,float,bool,list,type(None))) else str(val)])
   rec['nodes'].append([n.name,n.bl_idname,vals])
  rec['links']=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in d.node_tree.links]
 return rec

def scene_snapshot():
 objects={}
 for o in bpy.data.objects:
  d={'type':o.type,'world':[list(r) for r in o.matrix_world],'basis':[list(r) for r in o.matrix_basis],'parent':o.parent.name if o.parent else None,'visibility':[o.hide_render,o.hide_viewport,o.hide_get()],'props':{k:str(v) for k,v in o.items()},'materials':[m.name if m else None for m in o.data.materials] if hasattr(o.data,'materials') else []}
  if o.type=='MESH':d['geometry']=digest(geometry(o))
  elif o.type=='LIGHT':d['light']=[o.data.type,o.data.energy,list(o.data.color)]
  elif o.type=='CAMERA':d['camera']=[o.data.type,o.data.lens,o.data.ortho_scale,o.data.clip_start,o.data.clip_end]
  objects[o.name]=digest(d)
 return {'objects':objects,'materials':{m.name:digest(node_record(m)) for m in bpy.data.materials},'worlds':{m.name:digest(node_record(m)) for m in bpy.data.worlds},'datablock_counts':{n:len(getattr(bpy.data,n)) for n in ['objects','meshes','materials','worlds','cameras','lights','collections','scenes']}}

def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def area(p):return abs(sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p)))/2) if len(p)>=3 else 0

def ccw(p):return p if sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p)))>=0 else list(reversed(p))

def clip(p,bound):
 p=list(p)
 for a,b in zip(bound,bound[1:]+bound[:1]):
  old=p;p=[]
  if not old:break
  for s,e in zip(old,old[1:]+old[:1]):
   ds=cross(a,b,s);de=cross(a,b,e);si=ds>=-1e-10;ei=de>=-1e-10
   if si!=ei:
    t=ds/(ds-de);p.append([s[j]+t*(e[j]-s[j]) for j in range(2)])
   if ei:p.append(e)
 return p

def tri_records(g):
 out=[]
 for t in g['triangles']:
  p=[g['vertices'][j] for j in t['v']];n=(Vector(p[1])-Vector(p[0])).cross(Vector(p[2])-Vector(p[0]));norm=n.normalized() if n.length else n
  out.append(dict(t,xyz=p,xy=ccw([v[:2] for v in p]),normal=list(norm),normal_z=norm.z,slope_degrees=math.degrees(math.acos(min(1,abs(norm.z)))) if n.length else None,role='upper' if n.z>1e-8 else 'lower' if n.z < -1e-8 else 'vertical',area3d=n.length/2))
 return out

def height(t,p):
 a,b,c=t['xyz'];den=cross(a,b,c)
 if abs(den)<1e-12:return None
 u=cross(p,b,c)/den;v=cross(a,p,c)/den;w=1-u-v
 return u*a[2]+v*b[2]+w*c[2]

def contains(t,p):
 a,b,c=t['xyz'];den=cross(a,b,c)
 if abs(den)<1e-12:return False
 u=cross(p,b,c)/den;v=cross(a,p,c)/den;return min(u,v,1-u-v)>=-BARY_EPS

def interval(poly,x):
 yy=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if min(a[0],b[0])-1e-10<=x<=max(a[0],b[0])+1e-10 and abs(b[0]-a[0])>1e-12:
   t=(x-a[0])/(b[0]-a[0]);yy.append(a[1]+t*(b[1]-a[1]))
 return (min(yy),max(yy)) if len(yy)>=2 else None

def merged_intervals(polys,x):
 spans=sorted(q for q in (interval(p,x) for p in polys) if q is not None);merged=[]
 for a,b in spans:
  if merged and a<=merged[-1][1]+1e-10:merged[-1][1]=max(merged[-1][1],b)
  else:merged.append([a,b])
 return merged

def union_analysis(polys,domain=None):
 xs=[v[0] for p in polys for v in p];pairs=[]
 for i,p in enumerate(polys):
  for j in range(i):
   q=clip(p,polys[j])
   if q:xs.extend(v[0] for v in q)
   ar=area(q)
   if ar>AREA_EPS:pairs.append({'a':j,'b':i,'area':ar,'polygon':q})
 if domain:xs.extend(v[0] for v in domain)
 xs=sorted(set(xs));total=0.;holes=[]
 for left,right in zip(xs,xs[1:]):
  if right-left<1e-10:continue
  lengths=[]
  for f in [.25,.75]:
   x=left+(right-left)*f;merged=merged_intervals(polys,x);lengths.append(sum(b-a for a,b in merged))
  total+=(right-left)*sum(lengths)/2
  if domain:
   x=(left+right)/2;d=interval(domain,x)
   if d:
    cursor=d[0]
    for a,b in merged_intervals(polys,x):
     if a-cursor>XY_EPS:holes.append({'slab':[left,right],'x':x,'y':[cursor,a]})
     cursor=max(cursor,b)
    if d[1]-cursor>XY_EPS:holes.append({'slab':[left,right],'x':x,'y':[cursor,d[1]]})
 return {'union_area':total,'overlaps':pairs,'hole_intervals':holes,'slabs':len(xs)-1}

def tree(g):return BVHTree.FromPolygons([Vector(v) for v in g['vertices']],[t['v'] for t in g['triangles']],all_triangles=True)
