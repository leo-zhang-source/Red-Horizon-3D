import bpy,os,json
from pathlib import Path
from mathutils import Vector
B=Path(__file__).resolve().parents[1];s=bpy.context.scene
r=json.loads((B/'data/change_manifest.json').read_text())
for m in s.timeline_markers:m.camera=None
s.render.engine='CYCLES';s.cycles.samples=int(os.environ.get('RH_SAMPLES','24'));s.cycles.use_denoising=True;s.render.resolution_x=1600;s.render.resolution_y=1000;s.render.resolution_percentage=int(os.environ.get('RH_PERCENT','50'))
if os.environ.get('RH_GPU')=='1':
 p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices()
 for d in p.devices:d.use=d.type=='METAL'
 s.cycles.device='GPU'
s.view_layers['Main_Scene'].use=True;s.view_layers['Layout_Review'].use=False
originals={'05_Player':'Camera_01_Player_175cm','06_Overview':'Camera_02_Elevated_Layout'}
for key,name in originals.items():
 c=bpy.data.objects[name];r['jobs'].append((key,list(c.location),list(c.location+c.rotation_euler.to_matrix()@Vector((0,0,-10))),c.data.lens))
for key,loc,target,lens in r['jobs']:
 if os.environ.get('RH_JOBS') and key[:2] not in os.environ['RH_JOBS'].split(','):continue
 cam=bpy.data.objects.get(originals.get(key,'Camera_v06_'+key))
 if not cam:
  d=bpy.data.cameras.new('Camera_v06_'+key);cam=bpy.data.objects.new(d.name,d);s.collection.objects.link(cam);cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();d.lens=lens
 s.camera=cam;s.render.filepath=str(B/'renders'/os.environ.get('RH_DIR','preview')/(key+'_'+os.environ.get('RH_LABEL','v06')+'.png'));bpy.ops.render.render(write_still=True)
print('RENDERS_COMPLETE',flush=True)
