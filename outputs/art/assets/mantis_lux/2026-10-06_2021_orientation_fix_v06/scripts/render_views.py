import sys,time,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
bpy.ops.wm.open_mainfile(filepath=str(RUN/'workfiles/candidate.blend'));sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.device='CPU';sc.cycles.use_denoising=True;sc.render.resolution_x=1500;sc.render.resolution_y=1050;sc.render.resolution_percentage=100
out=RUN/'renders/preview/r0';out.mkdir(parents=True,exist_ok=True);d=bpy.data.lights.new('temporary_belly_fill','SUN');d.energy=2;d.angle=.5;o=bpy.data.objects.new('temporary_belly_fill',d);sc.collection.objects.link(o);o.rotation_euler=(math.pi,0,0);times={}
for name,cam in [('bow','V06_bow'),('stern','V06_stern'),('stern_belly','V06_stern_belly'),('drive_detail','V06_drive_detail'),('side','V06_side'),('top','V04_top'),('portal','V04_portal')]:
 o.hide_render=name not in ['stern_belly','drive_detail','side'];t=time.monotonic();render(bpy.data.objects[cam],out/(name+'.png'));times[name]=time.monotonic()-t
(out/'times.json').write_text(json.dumps({'seconds':times,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'settings':'Cycles CPU 24 samples 1500x1050; temporary render-only belly fill'},indent=2))
