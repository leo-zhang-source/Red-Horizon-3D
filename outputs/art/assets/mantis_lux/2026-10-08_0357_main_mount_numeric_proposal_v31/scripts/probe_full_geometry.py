from pathlib import Path
import bpy,json,hashlib,time,resource
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
I=json.loads((RUN/'data/dispatch.json').read_text())['inputs'];T=time.monotonic()
for r in I:assert hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256']
assert Path(bpy.data.filepath).resolve()==(ROOT/I[3]['path']).resolve()
def record(o):
 d={'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,'matrix':[list(row) for row in o.matrix_world],'materials':[m.name if m else None for m in o.data.materials] if o.type=='MESH' else []}
 if o.type=='MESH':
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[list(e.matrix_world@p.co) for p in m.vertices];d.update(vertices=v,triangles=[list(t.vertices) for t in m.loop_triangles],bounds=[[min(p[k] for p in v) for k in range(3)],[max(p[k] for p in v) for k in range(3)]]);e.to_mesh_clear()
 return d
current={o.name:record(o) for o in bpy.data.objects}
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I[9]['path']))
restored={o.name:record(o) for o in bpy.data.objects if o.name.startswith(('ext.rcs.','ext.repair_skin.'))}
deck={n:record(bpy.data.objects[n]) for n in ['hull.upper','ext.repair_skin.upper']}
for r in [I[3],I[9]]:assert hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256']
out={'source':I[3],'v06':I[9],'current':current,'restored':restored,'source_deck':deck,'seconds':time.monotonic()-T,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'scope':'all current objects and all22 restored v06 objects; evaluated mesh; no spatial truncation; no changes/save','blender':bpy.app.version_string}
(RUN/'data/full_actual_geometry.json').write_text(json.dumps(out,separators=(',',':')))
print(json.dumps({'current':len(current),'restored':len(restored),'mesh_triangles':sum(len(x.get('triangles',[])) for x in current.values()),'seconds':out['seconds'],'rss':out['rss_bytes']}))
