"""P53 B1 owned helpers. No execution at import beyond locating own records."""
from pathlib import Path
import sys,json,hashlib,math
sys.dont_write_bytecode=True
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parent.parent
P=json.loads((RUN/'data/parameters.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def write(name,v):(RUN/name).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def plain(v):
 if v is None or isinstance(v,(str,bool,int,float)):return v
 try:return [plain(x) for x in v]
 except TypeError:return str(v)
def config(idblock):
 out={}
 for prop in idblock.bl_rna.properties:
  k=prop.identifier
  if k in {'rna_type','name','name_full','users','is_updated','is_updated_data','library','original','id_data'}:continue
  if prop.type in {'BOOLEAN','INT','FLOAT','STRING','ENUM'}:
   try:out[k]=plain(getattr(idblock,k))
   except (AttributeError,TypeError):pass
 return out

def node_record(m):
 d={'settings':config(m),'nodes':[],'links':[]}
 if m.use_nodes:
  for n in m.node_tree.nodes:
   d['nodes'].append({'name':n.name,'type':n.bl_idname,'settings':config(n),'inputs':[(i.identifier,plain(i.default_value)) for i in n.inputs if hasattr(i,'default_value')]})
  d['links']=[(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in m.node_tree.links]
 return d

def geom(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
 d={'vertices':[list(o.matrix_world@v.co) for v in m.vertices],'triangles':[list(t.vertices) for t in m.loop_triangles],'polygon_indices':[t.polygon_index for t in m.loop_triangles]};e.to_mesh_clear();return d

def snap():
 bpy.context.view_layer.update();objects={}
 for o in bpy.data.objects:
  r={'type':o.type,'matrix':[list(x) for x in o.matrix_world],'basis':[list(x) for x in o.matrix_basis],'parent':o.parent.name if o.parent else None,'collections':sorted(c.name for c in o.users_collection),'hide':[o.hide_render,o.hide_viewport,o.hide_get()],'properties':{k:plain(v) for k,v in o.items()},'modifiers':[(m.name,m.type,config(m)) for m in o.modifiers]}
  if hasattr(o.data,'materials'):r['materials']=[m.name if m else None for m in o.data.materials]
  if o.type=='MESH':
   r['raw_mesh']=digest({'v':[list(v.co) for v in o.data.vertices],'p':[list(p.vertices) for p in o.data.polygons],'m':[p.material_index for p in o.data.polygons],'smooth':[p.use_smooth for p in o.data.polygons]});r['evaluated']=digest(geom(o))
  elif o.data:r['data']=config(o.data)
  objects[o.name]=r
 return {'objects':objects,'materials':{m.name:node_record(m) for m in bpy.data.materials},'worlds':{w.name:node_record(w) for w in bpy.data.worlds},'camera':bpy.context.scene.camera.name if bpy.context.scene.camera else None,'render':config(bpy.context.scene.render),'world':bpy.context.scene.world.name if bpy.context.scene.world else None}

def shell():
 records={n:geom(bpy.data.objects[n]) for n in P['shell']};vs=[];ts=[];owners=[]
 for n,g in records.items():
  off=len(vs);vs.extend(g['vertices']);ts.extend([[off+i for i in t] for t in g['triangles']]);owners.extend([(n,i) for i in range(len(g['triangles']))])
 return records,BVHTree.FromPolygons([Vector(v) for v in vs],ts,all_triangles=True),owners

def ensure_inputs():
 for key in ['base','reference','contract','brief']:
  assert sha(ROOT/P[key])==P[key+'_sha'], 'Input SHA changed: '+key
