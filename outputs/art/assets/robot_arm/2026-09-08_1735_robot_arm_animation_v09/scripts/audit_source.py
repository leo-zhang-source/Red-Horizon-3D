import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
B=Path(__file__).resolve().parents[1]; P=next(p for p in B.parents if (p/'AGENTS.md').is_file())
SRC=P/'outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/models/Red_Horizon_ARES07_Aircraft_v08.blend'
inputs=[SRC,P/'godot_project/project.godot',P/'godot_project/main.tscn',P/'godot_project/assets/Red_Horizon_ARES07_Aircraft_v08.glb',P/'outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/reports/mechanical_articulation_v08.md']
(B/'data/input_manifest.json').write_text(json.dumps([{'path':str(x.relative_to(P)),'size':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()} for x in inputs],indent=2))
bpy.ops.wm.open_mainfile(filepath=str(SRC)); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
records=[]
for o in bpy.data.objects:
 if not (o.name.startswith(('Robot_','CTRL_Robot')) or o.type=='CAMERA'):continue
 e=o.evaluated_get(dg);r={'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,'matrix':[list(row) for row in e.matrix_world],'location':list(o.location),'rotation':list(o.rotation_euler),'scale':list(o.scale),'collections':[c.name for c in o.users_collection],'constraints':[{'type':c.type,'target':c.target.name if getattr(c,'target',None) else None} for c in o.constraints]}
 if o.type in {'MESH','CURVE'}:
  m=e.to_mesh(); vs=[e.matrix_world@v.co for v in m.vertices];r.update(vertices=len(vs),min=[min(v[k] for v in vs) for k in range(3)],max=[max(v[k] for v in vs) for k in range(3)]);e.to_mesh_clear()
 if o.type=='CURVE':r['splines']=[{'type':s.type,'points':[list(p.co) for p in s.bezier_points] if s.type=='BEZIER' else [list(p.co) for p in s.points]} for s in o.data.splines]
 records.append(r)
static={o.name:{'matrix':[list(r) for r in o.matrix_world],'materials':[m.name if m else None for m in o.data.materials] if hasattr(o.data,'materials') else []} for o in bpy.data.objects if not o.name.startswith(('Robot_','CTRL_Robot'))}
(B/'data/source_static.json').write_text(json.dumps(static))
(B/'data/source_audit.json').write_text(json.dumps({'version':bpy.app.version_string,'objects':len(bpy.data.objects),'actions':len(bpy.data.actions),'armatures':len(bpy.data.armatures),'objects_detail':records},indent=2))
print('SOURCE_AUDIT',len(records),len(bpy.data.objects),len(bpy.data.actions),len(bpy.data.armatures))
for r in records:
 if r['type']=='EMPTY' or 'Hose' in r['name'] or r['name'].startswith('Robot_ArmSegment'):print(r['name'],r['parent'],r['matrix'],r.get('splines',''))
