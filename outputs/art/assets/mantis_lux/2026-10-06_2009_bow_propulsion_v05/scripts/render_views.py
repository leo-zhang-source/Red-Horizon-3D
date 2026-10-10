import sys,time,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
bpy.ops.wm.open_mainfile(filepath=str(RUN/'workfiles/candidate.blend'));sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.device='CPU';sc.cycles.use_denoising=True;sc.render.resolution_x=1500;sc.render.resolution_y=1050;sc.render.resolution_percentage=100
arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['r1'];out=RUN/'renders/preview'/arg[0];out.mkdir(parents=True,exist_ok=True)
d=bpy.data.lights.new('temporary_belly_fill','SUN');d.energy=2;d.angle=.5;o=bpy.data.objects.new('temporary_belly_fill',d);sc.collection.objects.link(o);o.rotation_euler=(math.pi,0,0);times={}
for name,cam in [('hero','V04_hero'),('bow','V05_bow'),('top','V04_top'),('rear','V04_rear'),('rear_belly','V05_rear_belly'),('stern','V05_stern'),('portal','V04_portal'),('laser','V04_laser')]:
 o.hide_render=name not in ['rear_belly','stern'];t=time.monotonic();render(bpy.data.objects[cam],out/(name+'.png'));times[name]=time.monotonic()-t
(out/'times.json').write_text(json.dumps({'seconds':times,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'settings':'Cycles CPU 24 samples 1500x1050; temporary render-only belly fill'},indent=2))
