import sys,time,json,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
bpy.ops.wm.open_mainfile(filepath=str(RUN/'workfiles/exterior_candidate.blend'));sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=20;sc.cycles.use_denoising=True;sc.render.resolution_x=1600;sc.render.resolution_y=1100;sc.render.resolution_percentage=100
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['r0'];folder=RUN/'renders/preview'/args[0];folder.mkdir(parents=True,exist_ok=True);times={}
filldata=bpy.data.lights.new('review_underside_fill','SUN');filldata.energy=2;filldata.angle=.5;fill=bpy.data.objects.new('review_underside_fill',filldata);sc.collection.objects.link(fill);fill.rotation_euler=(3.14159,0,0);fill.hide_render=True
for n in ['hero','top','rear','belly','laser','portal','dorsal','turret']:
 fill.hide_render=n!='belly'
 t=time.monotonic();render(bpy.data.objects['V04_'+n],folder/(n+'.png'));times[n]=time.monotonic()-t
sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.color_type='MATERIAL';sc.display.shading.show_cavity=True
for n in ['hero','rear']:
 t=time.monotonic();render(bpy.data.objects['V04_'+n],folder/('solid_'+n+'.png'));times['solid_'+n]=time.monotonic()-t
(folder/'times.json').write_text(json.dumps({'seconds':times,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'settings':'Cycles CPU 20 samples, 1600x1100; two Workbench solids'},indent=2));print('RENDERS_COMPLETE')
