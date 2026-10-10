import bpy,json,hashlib,shutil
from pathlib import Path
B=Path(__file__).resolve().parents[1];S=B.parent/'2026-09-07_2223_airframe_shape_v06/models/Red_Horizon_ARES07_Aircraft_v06.blend';D=B/'models/Red_Horizon_ARES07_Aircraft_v07.blend'
shutil.copy2(S,D);bpy.ops.wm.open_mainfile(filepath=str(D));bpy.context.view_layer.update()
def nodes(m):
 if not m.use_nodes:return None
 return {'nodes':[{'name':n.name,'type':n.bl_idname,'inputs':{i.name:list(i.default_value) if hasattr(i.default_value,'__len__') and not isinstance(i.default_value,str) else i.default_value for i in n.inputs if hasattr(i,'default_value') and not hasattr(i.default_value,'bl_rna')},'ramp':[(e.position,list(e.color)) for e in n.color_ramp.elements] if n.type=='VALTORGB' else None} for n in m.node_tree.nodes],'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]}
def snap():
 s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();out={'objects':{},'materials':{m.name:nodes(m) for m in bpy.data.materials},'world':nodes(s.world),'scene':{'camera':s.camera.name,'AgX':s.view_settings.view_transform,'exposure':s.view_settings.exposure,'look':s.view_settings.look,'resolution':[s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage],'samples':s.cycles.samples},'door_intrusions':[],'door_lowest':100}
 for o in bpy.data.objects:
  d={'type':o.type,'matrix':[list(r) for r in o.matrix_world],'collections':[c.name for c in o.users_collection],'hide_render':o.hide_render,'materials':[m.name if m else None for m in o.data.materials] if hasattr(o.data,'materials') else [],'modifiers':[{'type':m.type,'name':m.name}|({'width':m.width,'segments':m.segments,'angle':m.angle_limit,'limit':m.limit_method,'clamp':m.use_clamp_overlap} if m.type=='BEVEL' else {}) for m in o.modifiers]}
  if o.type=='MESH':d.update(geometry=hashlib.sha256(repr(([tuple(v.co) for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])).encode()).hexdigest(),smooth=[p.use_smooth for p in o.data.polygons],face_count=len(o.data.polygons))
  if o.type in ('MESH','CURVE'):
   ev=o.evaluated_get(dg);me=ev.to_mesh();vs=[ev.matrix_world@v.co for v in me.vertices];ev.to_mesh_clear()
   if vs:
    lo=[min(v[i] for v in vs) for i in range(3)];hi=[max(v[i] for v in vs) for i in range(3)];d['bounds']=[lo,hi]
    if o.name.startswith('Door_') and all(hi[i]>[-6.5,-32,0][i]+1e-5 and lo[i]<[6.5,-20,7][i]-1e-5 for i in range(3)):out['door_intrusions'].append(o.name)
    if o.name.startswith('Door_Telescopic_'):out['door_lowest']=min(out['door_lowest'],lo[2])
  if o.type=='CAMERA':d['camera']={k:getattr(o.data,k) for k in ['lens','type','shift_x','shift_y','clip_start','clip_end','ortho_scale']}
  if o.type=='LIGHT':d['light']={'type':o.data.type,'color':list(o.data.color),'energy':o.data.energy,'nodes':nodes(o.data)}
  out['objects'][o.name]=d
 return out
r=snap();r['source']=str(S);r['output']=str(D);r['source_sha256']=hashlib.sha256(S.read_bytes()).hexdigest();(B/'data/source_audit.json').write_text(json.dumps(r,indent=2,default=str));print('SOURCE_AUDITED',len(r['objects']))
