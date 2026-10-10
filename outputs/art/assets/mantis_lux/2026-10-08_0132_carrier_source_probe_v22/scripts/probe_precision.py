"""P03 numerical ray precision diagnosis. Read-only, no geometry edits or saves."""
import bpy,math,json,hashlib,time,resource,platform
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN=Path(__file__).resolve().parent.parent
T=time.monotonic();hash_file=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
I=json.loads((RUN/'data/inputs.json').read_text());source=ROOT/I['candidate']['path'];before_hash=hash_file(source);assert before_hash==I['candidate']['sha256']
old_result=json.loads((RUN/'data/probe_result.json').read_text());old_samples=json.loads((RUN/'data/samples.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(source))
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
before=scene_snapshot();g=geometry(bpy.data.objects['B14.core.base.05']);assert digest(g)==old_result['source_fingerprints']['B14.core.base.05']
shift=[0.,-67.5,238.];vs=g['vertices'];faces=[t['v'] for t in g['triangles']]
world_tree=BVHTree.FromPolygons([Vector(p) for p in vs],faces,all_triangles=True)
local_tree=BVHTree.FromPolygons([Vector([p[j]-shift[j] for j in range(3)]) for p in vs],faces,all_triangles=True)
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def plane_z(index,xy):
 a,b,c=[vs[k] for k in faces[index]];den=cross(a,b,c)
 if abs(den)<1e-12:return None
 u=cross(xy,b,c)/den;v=cross(a,xy,c)/den;return u*a[2]+v*b[2]+(1-u-v)*c[2]
records=[];modes=['world_long_down','world_short_down','local_short_down','world_near_up','local_near_up']
for sample in old_samples:
 x,y=sample['xy'];ref=max(h['z'] for h in sample['source_hits']);one={'cell':sample['cell'],'grid':sample['grid'],'xy':[x,y],'original_source_hits':sample['source_hits'],'original_long_ray_z':sample['base_ray_z'],'original_error':sample['ray_minus_algebraic'],'queries':{}}
 for mode in modes:
  islocal=mode.startswith('local');up=mode.endswith('_up');origin_world=[x,y,ref-.05 if up else 1000. if mode=='world_long_down' else 260.];length=.1 if up else 2000. if mode=='world_long_down' else 50.;direction=[0,0,1 if up else -1]
  origin=[origin_world[j]-shift[j] if islocal else origin_world[j] for j in range(3)];tree=local_tree if islocal else world_tree
  q,n,ind,dist=tree.ray_cast(Vector(origin),Vector(direction),length)
  out={'origin_world':origin_world,'origin_tree':origin,'tree_translation':shift if islocal else [0,0,0],'direction':direction,'length':length,'hit_triangle':ind if q is not None else None,'hit_polygon':g['triangles'][ind]['polygon'] if q is not None else None,'distance':dist if q is not None else None}
  if q is not None:
   hit=[q[j]+shift[j] if islocal else q[j] for j in range(3)];at_input=plane_z(ind,[x,y]);at_hit=plane_z(ind,hit)
   out.update(hit_world=hit,hit_normal=list(n),hit_source_xyz=[vs[k] for k in faces[ind]],hit_id_in_original_sources=ind in [h['triangle'] for h in sample['source_hits']],error_to_original_algebraic=hit[2]-ref,hit_plane_at_input_xy=at_input,hit_plane_at_hit_xy=at_hit,error_to_actual_hit_plane=hit[2]-at_hit if at_hit is not None else None,hit_plane_minus_original=at_input-ref if at_input is not None else None,xy_rounding=[hit[0]-x,hit[1]-y])
  one['queries'][mode]=out
 records.append(one)
summary={}
for mode in modes:
 values=[r['queries'][mode] for r in records];errors=[v['error_to_original_algebraic'] for v in values if v['hit_triangle'] is not None];bad=[{'cell':r['cell'],'grid':r['grid'],'xy':r['xy'],'query':r['queries'][mode]} for r in records if r['queries'][mode]['hit_triangle'] is None or abs(r['queries'][mode]['error_to_original_algebraic'])>1e-4]
 absvals=sorted(abs(x) for x in errors)
 summary[mode]={'attempted':len(values),'hits':len(errors),'failed_threshold_count':len(bad),'min_error':min(errors) if errors else None,'max_error':max(errors) if errors else None,'max_absolute_error':max(absvals) if absvals else None,'median_abs_error':absvals[len(absvals)//2] if absvals else None,'p95_abs_error':absvals[int(.95*(len(absvals)-1))] if absvals else None,'hit_id_not_in_original_sources':sum(v['hit_triangle'] is not None and not v['hit_id_in_original_sources'] for v in values),'max_hit_plane_difference_from_original':max(abs(v['hit_plane_minus_original']) for v in values if v['hit_triangle'] is not None and v['hit_plane_minus_original'] is not None),'failed_samples':bad}
after=scene_snapshot();after_hash=hash_file(source)
result={'assignment':'P03_CARRIER_SOURCE_PROBE','candidate_sha256':before_hash,'file_hash_after':after_hash,'source_geometry_sha256':digest(g),'original_result_sha256':hash_file(RUN/'data/probe_result.json'),'fixed_sample_count':len(records),'threshold_unchanged':1e-4,'bearing_acceptance_unchanged':.02,'summary':summary,'original_long_ray_exactly_reproduced':all(r['queries']['world_long_down'].get('hit_world',[None,None,None])[2]==r['original_long_ray_z'] for r in records),'scene_unchanged':before==after,'file_unchanged':before_hash==after_hash,'objects_protected':len(before['objects']),'seconds':time.monotonic()-T,'peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'blender':bpy.app.version_string,'script_sha256':hash_file(Path(__file__)),'source_feasibility_acceptance':'not automatically promoted by changing ray origins; report jointly with initial source structural and footprint evidence'}
(RUN/'data/precision_samples.json').write_text(json.dumps(records,indent=2));(RUN/'data/precision_result.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:{a:b for a,b in v.items() if a!='failed_samples'} for k,v in summary.items()}));assert before==after and before_hash==after_hash
