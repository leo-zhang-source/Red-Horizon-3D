import bpy,os,json
from pathlib import Path
from mathutils import Vector
B=Path(__file__).resolve().parents[1];s=bpy.context.scene
for m in s.timeline_markers:m.camera=None
s.render.engine='CYCLES';s.cycles.samples=int(os.environ.get('RH_SAMPLES','24'));s.cycles.use_denoising=True;s.cycles.seed=17;s.cycles.use_animated_seed=False;s.render.resolution_x=1600;s.render.resolution_y=1000;s.render.resolution_percentage=int(os.environ.get('RH_PERCENT','50'));s.view_settings.view_transform='AgX';s.view_settings.look='None';s.view_settings.exposure=-.15
s.view_layers['Main_Scene'].use=True;s.view_layers['Layout_Review'].use=False
for c in bpy.data.collections:
 if c.name.startswith('Review_'):c.hide_render=True
p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices()
for d in p.devices:d.use=d.type=='METAL'
s.cycles.device='GPU'
def detail(name,obj,offset,lens):
 o=bpy.data.objects[obj];vs=[o.matrix_world@v.co for v in o.data.vertices];center=sum(vs,Vector())/len(vs);d=bpy.data.cameras.new(name);c=bpy.data.objects.new(name,d);s.collection.objects.link(c);c.location=center+Vector(offset);c.rotation_euler=(center-c.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;return c
jobs=[('01_Aircraft_Material',bpy.data.objects['Camera_v06_01_Front_Quarter']),('02_Hangar_Overall',bpy.data.objects['Camera_01_Player_175cm']),('03_Door_Floor',bpy.data.objects['Camera_08_Door_Clearance_v03']),('Detail_Engine',bpy.data.objects['Camera_v05_01_Exhaust_Close']),('Detail_Oil',detail('RenderOnly_Oil','Floor_OilStain',(1.25,-1.55,1.45),48)),('Detail_Connection',detail('RenderOnly_Connection','Column_BoltedJoint.009',(2.2,-.9,.8),50)),('Detail_DoorRail',detail('RenderOnly_DoorRail','Door_TornBracket_WallHalf',(-2.4,2.4,.5),45))]
info=[];label=os.environ.get('RH_LABEL','After');tier=os.environ.get('RH_TIER','draft')
for key,c in jobs:
 if os.environ.get('RH_JOBS') and key not in os.environ['RH_JOBS'].split(','):continue
 if tier=='final' and key in ('Detail_Connection','Detail_DoorRail'):continue
 s.camera=c;s.render.filepath=str(B/'renders/preview'/(key+'_'+label+'_'+tier+'.png'));bpy.ops.render.render(write_still=True);info.append({'view':key,'matrix':[list(r) for r in c.matrix_world],'lens':c.data.lens,'samples':s.cycles.samples,'resolution':[s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage],'view_transform':s.view_settings.view_transform,'exposure':s.view_settings.exposure,'seed':s.cycles.seed})
(B/'data'/('render_'+label+'_'+tier+'.json')).write_text(json.dumps(info,indent=2));print('RENDER_COMPLETE',label,tier)
