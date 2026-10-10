import sys, json, platform, os, subprocess
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from snapshot import object_record, material_record
src=json.loads((RUN/'data/input.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT/src['path']))
bpy.context.view_layer.update()
def record(o):
    d=object_record(o)
    d['hide_render']=o.hide_render;d['hide_viewport']=o.hide_viewport
    if o.type=='CAMERA': d['camera']=[o.data.type,o.data.lens,o.data.ortho_scale,o.data.clip_start,o.data.clip_end]
    if o.type=='LIGHT': d['light']=[o.data.type,o.data.energy,list(o.data.color)]
    return d
data={'objects':{o.name:record(o) for o in bpy.data.objects},'materials':{m.name:material_record(m) for m in bpy.data.materials},'world':material_record(bpy.context.scene.world)}
(RUN/'data/source_snapshot.json').write_text(json.dumps(data,sort_keys=True))
manifest=[]
for o in bpy.data.objects:
    row={'id':o.get('asset_id',o.name),'name':o.name,'module':o.get('module'),'parent':o.parent.name if o.parent else None,'type':o.type,'location':list(o.location),'rotation':list(o.rotation_euler),'dimensions':list(o.dimensions)}
    if o.type=='MESH':
        points=[o.matrix_world@Vector(c) for c in o.bound_box]
        row['bounds_world']=[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]]
    manifest.append(row)
(RUN/'data/source_manifest.json').write_text(json.dumps({'objects':manifest},indent=2))
hw={}
for key in ['hw.model','hw.memsize','machdep.cpu.brand_string']:
    proc=subprocess.run(['sysctl','-n',key],capture_output=True,text=True)
    hw[key]=proc.stdout.strip() if proc.returncode==0 else 'unavailable'
env={'blender_version':bpy.app.version_string,'binary':bpy.app.binary_path,'platform':platform.platform(),'machine':platform.machine(),'cpu_count':os.cpu_count(),'hardware':hw,'addons':list(bpy.context.preferences.addons.keys()),'source_renderer':bpy.context.scene.render.engine,'task_renderer':'CYCLES CPU 12 samples planned for blockout','dependencies':'bundled bpy/mathutils/bmesh and Python standard library only; no new install'}
(RUN/'data/environment.json').write_text(json.dumps(env,indent=2))
print('SOURCE_PROBED',len(manifest),bpy.app.version_string)
