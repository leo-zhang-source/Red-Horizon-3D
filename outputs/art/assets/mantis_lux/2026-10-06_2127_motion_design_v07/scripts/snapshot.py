import bpy,hashlib,json

def object_record(o):
 d={'type':o.type,'matrix':list(sum((list(v) for v in o.matrix_world),[])),'parent':o.parent.name if o.parent else None,'materials':[m.name if m else None for m in o.data.materials] if o.type=='MESH' else [],'properties':{k:str(v) for k,v in o.items() if k not in ['_RNA_UI']}}
 if o.type=='MESH':
  deps=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(deps);m=e.to_mesh()
  raw={'v':[list(v.co) for v in m.vertices],'f':[list(p.vertices) for p in m.polygons],'mi':[p.material_index for p in m.polygons]};d['geometry']=hashlib.sha256(json.dumps(raw,sort_keys=True).encode()).hexdigest();e.to_mesh_clear()
 return d

def material_record(m):
 d={'color':list(m.diffuse_color) if hasattr(m,"diffuse_color") else list(m.color),'nodes':[],'links':[]}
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
