from pathlib import Path
import bpy,json,hashlib
from mathutils import Vector
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent

def hashdata(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def matrec(m):
 d={'color':list(m.diffuse_color) if hasattr(m,'diffuse_color') else list(m.color),'nodes':[],'links':[]}
 if m.use_nodes:
  for n in m.node_tree.nodes:
   ins=[]
   for i in n.inputs:
    if hasattr(i,'default_value'):
     v=i.default_value
     try:v=list(v)
     except TypeError:pass
     if not isinstance(v,(float,int,str,list,bool,type(None))):v=str(v)
     ins.append((i.name,v))
   d['nodes'].append((n.name,n.bl_idname,ins))
  d['links']=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]
 return json.loads(json.dumps(d))

def record(o):
 d={'type':o.type,'matrix':list(sum((list(v) for v in o.matrix_world),[])),'basis':list(sum((list(v) for v in o.matrix_basis),[])),'parent':o.parent.name if o.parent else None,'hide':[o.hide_render,o.hide_viewport,o.hide_get()],'properties':{k:str(v) for k,v in o.items()},'materials':[m.name if m else None for m in o.data.materials] if hasattr(o.data,'materials') else []}
 if o.type=='MESH':
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();d['geometry']=hashdata({'v':[list(v.co) for v in m.vertices],'f':[list(p.vertices) for p in m.polygons],'mi':[p.material_index for p in m.polygons]});e.to_mesh_clear()
 elif o.type=='FONT':d['font']=[o.data.body,o.data.size,o.data.extrude]
 elif o.type=='LIGHT':d['light']=[o.data.type,o.data.energy,list(o.data.color)]
 elif o.type=='CAMERA':d['camera']=[o.data.type,o.data.lens,o.data.ortho_scale,o.data.clip_start,o.data.clip_end]
 return d

def snapshot():
 return {'objects':{o.name:record(o) for o in bpy.data.objects},'materials':{m.name:matrec(m) for m in bpy.data.materials},'worlds':{w.name:matrec(w) for w in bpy.data.worlds}}

def bbox(o):
 vs=[o.matrix_world@Vector(v) for v in o.bound_box]
 return [[min(v[i] for v in vs) for i in range(3)],[max(v[i] for v in vs) for i in range(3)]]

def extended(o):
 d=record(o);d['collections']=sorted(c.name for c in o.users_collection);d['modifiers']=[]
 for m in o.modifiers:
  props={}
  for p in m.bl_rna.properties:
   if p.identifier in ['rna_type','name'] or p.is_readonly:continue
   try:
    v=getattr(m,p.identifier)
    if isinstance(v,bpy.types.ID):v={'ID':v.name,'type':v.bl_rna.identifier}
    elif hasattr(v,'to_list'):v=v.to_list()
    elif not isinstance(v,(str,float,int,bool,type(None))):v=list(v) if hasattr(v,'__iter__') else str(v)
    json.dumps(v);props[p.identifier]=v
   except (TypeError,ValueError,AttributeError):continue
  d['modifiers'].append({'name':m.name,'type':m.type,'properties':props})
 if o.type=='MESH':
  d['raw_mesh']=hashdata({'v':[list(v.co) for v in o.data.vertices],'e':[list(e.vertices) for e in o.data.edges],'p':[list(p.vertices) for p in o.data.polygons],'smooth':[p.use_smooth for p in o.data.polygons]})
 return d
