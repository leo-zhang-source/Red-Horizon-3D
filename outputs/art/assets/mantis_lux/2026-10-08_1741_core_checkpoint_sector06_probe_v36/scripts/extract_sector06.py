"""P17 actual sector06 extraction, immutable read-only source. No model edit/save/render."""
import sys,time,resource,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from read_utils import *
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent;T=time.monotonic();refs=json.loads((R/'data/inputs.json').read_text());copy=json.loads((R/'data/checkpoint_copy.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for x in refs+[copy['destination']]:assert sha(ROOT/x['path'])==x['sha256'],x['path']
source=ROOT/copy['destination']['path'];bpy.ops.wm.open_mainfile(filepath=str(source));before=scene_snapshot();primary=['B14.core.base.06','B16.core.contact.carrier.06','B16.core.band_backing.06'];accepted=['B14.core.base.05','B16.core.contact.outer.1','B16.core.contact.carrier.05'];assert all(n in bpy.data.objects for n in primary+accepted)
def box(o):
 eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=eo.to_mesh()
 try:
  pp=[eo.matrix_world@v.co for v in m.vertices]
  return [[min(p[k] for p in pp) for k in range(3)],[max(p[k] for p in pp) for k in range(3)]] if pp else None
 finally:eo.to_mesh_clear()
def intersects(a,b):return all(a[0][k]<=b[1][k]+.0001 and b[0][k]<=a[1][k]+.0001 for k in range(3))
allbounds={o.name:box(o) for o in bpy.data.objects if o.type=='MESH'};boxes={n:allbounds[n] for n in primary};assert all(boxes.values());neighbors={n:bounds for n,bounds in allbounds.items() if bounds is not None and any(intersects(bounds,b) for b in boxes.values())};names=sorted(set(neighbors)|set(primary+accepted)|{'hull.upper'})
def extract(o,ev):
 eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get()) if ev else o;m=eo.to_mesh() if ev else o.data;m.calc_loop_triangles();g={'object':o.name,'evaluated':ev,'vertices':[list(eo.matrix_world@v.co) for v in m.vertices],'local_vertices':[list(v.co) for v in m.vertices],'polygons':[list(p.vertices) for p in m.polygons],'polygon_properties':[{'id':p.index,'material':p.material_index,'smooth':p.use_smooth,'loops':list(p.loop_indices)} for p in m.polygons],'triangles':[{'id':i,'polygon':t.polygon_index,'v':list(t.vertices)} for i,t in enumerate(m.loop_triangles)],'world':[list(x) for x in o.matrix_world],'basis':[list(x) for x in o.matrix_basis],'parent':o.parent.name if o.parent else None,'props':{k:str(v) for k,v in o.items()},'mesh_props':{k:str(v) for k,v in m.items()},'material_slots':[node_record(mat) if mat else None for mat in m.materials],'modifiers':[{'name':x.name,'type':x.type,'show_viewport':x.show_viewport,'show_render':x.show_render} for x in o.modifiers],'has_custom_normals':m.has_custom_normals,'uv_names':[x.name for x in m.uv_layers],'attributes':[{'name':x.name,'domain':x.domain,'type':x.data_type,'count':len(x.data)} for x in m.attributes]};g['triangles']=tri_records(g)
 if ev:eo.to_mesh_clear()
 return g
actual={n:{'raw':extract(bpy.data.objects[n],False),'evaluated':extract(bpy.data.objects[n],True)} for n in names};after=scene_snapshot();assert before==after and sha(source)==copy['destination']['sha256'];assert all(sha(ROOT/x['path'])==x['sha256'] for x in refs)
summary={'source':copy['destination'],'primary':primary,'accepted_reference':accepted,'actual_bounds':neighbors,'all_evaluated_mesh_bounds':allbounds,'neighbor_broadphase':'All scene mesh objects: actual evaluated mesh vertices transformed by evaluated matrix_world, no Object.bound_box; empty evaluated meshes recorded as null','extracted_objects':names,'root_world':[list(x) for x in bpy.data.objects['B14.core.root'].matrix_world],'raw_evaluated_primary_equal':{n:actual[n]['raw']['vertices']==actual[n]['evaluated']['vertices'] and actual[n]['raw']['polygons']==actual[n]['evaluated']['polygons'] for n in primary},'scene_objects':len(before['objects']),'scene_unchanged':before==after,'file_bytes_unchanged':True,'blender':bpy.app.version_string,'executable':bpy.app.binary_path,'seconds':time.monotonic()-T,'peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'model_changes':0}
for n,d in [('actual_sector06',actual),('extraction_summary',summary),('scene_before',before),('scene_after',after)]: (R/'data'/f'{n}.json').write_text(json.dumps(d,indent=2))
print(json.dumps(summary))
