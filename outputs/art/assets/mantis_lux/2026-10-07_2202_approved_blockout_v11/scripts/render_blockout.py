import sys,time,resource
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['r0']
bpy.ops.wm.open_mainfile(filepath=str(RUN/'workfiles/blockout_candidate.blend'))
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=12;scene.cycles.use_denoising=True;scene.cycles.device='CPU';scene.render.resolution_x=1280;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
out=RUN/'renders/preview'/args[0];out.mkdir(exist_ok=True,parents=True)
# View-only fill: never saved into model and never edits original light/world data.
d=bpy.data.lights.new('BO_VIEW_FILL','SUN');d.energy=1.8;d.angle=.65;o=bpy.data.objects.new('BO_VIEW_FILL',d);scene.collection.objects.link(o);o.rotation_euler=(math.pi,0,0)
times={}
views=['stern','bow','top','side','core','propulsion','weapons','portal']
if len(args)>1:views=[v for v in views if v in args[1].split(',')]
for name in views:
    o.hide_render=name not in ['side','propulsion','weapons','portal'];start=time.monotonic();render(bpy.data.objects['BO_'+name],out/(name+'.png'));times[name]=time.monotonic()-start
    print('VIEW_COMPLETE',name,round(times[name],2),flush=True)
(out/'render_stats.json').write_text(json.dumps({'seconds':times,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'settings':'Cycles CPU 12spp 1280x900; transient underside fill only'},indent=2))
