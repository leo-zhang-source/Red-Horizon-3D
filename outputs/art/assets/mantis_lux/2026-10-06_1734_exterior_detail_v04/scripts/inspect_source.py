import sys,json,platform,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from snapshot import *
t=time.monotonic();bpy.ops.wm.open_mainfile(filepath=str(RUN/'backups/source_v03.blend'));bpy.context.view_layer.update()
protected={o.name:object_record(o) for o in bpy.data.objects if not o.name.startswith('armor.') and o.type not in {'CAMERA','LIGHT'} and o.get('module')!='presentation'}
(RUN/'data/protected.json').write_text(json.dumps(protected))
(RUN/'data/materials.json').write_text(json.dumps({m.name:material_record(m) for m in bpy.data.materials}))
info={'protected_count':len(protected),'objects':len(bpy.data.objects),'blender':bpy.app.version_string,'binary':bpy.app.binary_path,'hardware':platform.platform(),'read_snapshot_seconds':time.monotonic()-t,'renderer':'Cycles CPU / Workbench','source_modules':sorted(set(str(o.get('module')) for o in bpy.data.objects)),'anchors':{o.name:{'loc':list(o.matrix_world.translation),'dimensions':list(o.dimensions),'scale':list(o.scale)} for o in bpy.data.objects if o.name.startswith(('weapon.','laser.','spine.','dorsal_core.','entry.'))}}
(RUN/'data/environment.json').write_text(json.dumps(info,indent=2))
sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH';sc.render.resolution_x=1500;sc.render.resolution_y=1000;sc.render.resolution_percentage=100;sc.display.shading.color_type='MATERIAL';sc.display.shading.light='STUDIO';sc.display.shading.show_shadows=True;sc.display.shading.show_cavity=True
cam=camera('diagnostic',(2300,-2850,2200),(0,-50,30),lens=48)
for near in [.01,2]:
 cam.data.clip_start=near;render(cam,RUN/('renders/preview/source_clip_'+str(near)+'.png'))
print('SOURCE_SNAPSHOT',len(protected))
