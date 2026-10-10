import sys,time,json,platform
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
reset();start=time.monotonic()
purple=mat('Armor',(.15,.07,.23),.6);gold=mat('Mechanics',(.42,.29,.14),.65);cyan=mat('Guide',(.04,.7,.9),.1,2)
box('sample.floor',(0,0,-1),(28,26,2),purple,'sample')
for s in [-1,1]:
    box('sample.post.'+str(s),(s*10,0,6),(2,4,12),gold,'sample')
    p=empty('sample.slide.'+str(s),(s*4.5,0,0),'sample');p['motion']='local X outward 9m';p['travel_m']=9
    box('sample.leaf.'+str(s),(0,0,5),(9,1,10),purple,'sample',p)
    p.keyframe_insert(data_path='location',frame=1);p.location.x+=s*9;p.keyframe_insert(data_path='location',frame=60)
box('sample.lintel',(0,0,11),(22,4,2),gold,'sample')
p=empty('sample.lift',(0,8,0),'sample');p['travel_m']=3
box('sample.platform',(0,0,.4),(12,10,.8),gold,'sample',p);p.keyframe_insert(data_path='location',frame=1);p.location.z=3;p.keyframe_insert(data_path='location',frame=60)
r=empty('sample.ring.pivot',(0,8,8),'sample');ring('sample.ring',(0,0,0),4,3.5,.5,cyan,'sample',r)
r.keyframe_insert(data_path='rotation_euler',frame=1);r.rotation_euler.z=1;r.keyframe_insert(data_path='rotation_euler',frame=60)
lighting();sc=bpy.context.scene;sc.render.resolution_x=960;sc.render.resolution_y=720;sc.cycles.samples=12;sc.frame_end=60;sc.frame_set(60)
c=camera('sample.camera',(35,-40,30),(0,3,5),45);sc.camera=c
save(RUN/'workfiles/capability_sample.blend');render(c,RUN/'renders/preview/00_capability_sample.png')
env={'blender_version':bpy.app.version_string,'executable':bpy.app.binary_path,'hardware':'Apple M4 10 CPU / 10 GPU cores, 16GB unified memory','platform':platform.platform(),'renderer':sc.render.engine,'render_device':sc.cycles.device,'enabled_addons':list(bpy.context.preferences.addons.keys()),'external_dependencies':[],'sample_seconds':time.monotonic()-start,'resolution':[960,720],'samples':12}
(RUN/'data/environment.json').write_text(json.dumps(env,indent=2))
