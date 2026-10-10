"""Render frozen R3 geometry. Only temporary cameras/render settings; never save a model."""
from pathlib import Path
import bpy, json, hashlib, time, resource
from mathutils import Vector
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
entry=json.loads((RUN/'data/inputs.json').read_text())['candidate'];path=ROOT/entry['path']
assert hashlib.sha256(path.read_bytes()).hexdigest()==entry['sha256']
bpy.ops.wm.open_mainfile(filepath=str(path))
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=16;sc.cycles.use_denoising=True;sc.cycles.device='CPU'
sc.render.resolution_x=1100;sc.render.resolution_y=825;sc.render.resolution_percentage=100
views={'core_top':((0,-67.5,1100),(0,-67.5,230),460),'core_low':((360,-650,360),(0,-67.5,245),475),'core_side':((700,-67.5,248),(0,-67.5,248),470),'core_under_support':((275,-365,262),(0,-67.5,240),390),'overall':((1700,-2300,2300),(0,-60,45),2900)}
metrics={}
for name,(loc,target,scale) in views.items():
 d=bpy.data.cameras.new('B16.diagnostic.'+name);o=bpy.data.objects.new(d.name,d);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;d.clip_end=15000;sc.camera=o
 sc.render.filepath=str(RUN/'renders/preview'/(name+'.png'));t=time.monotonic();bpy.ops.render.render(write_still=True);metrics[name]={'seconds':time.monotonic()-t,'camera_location':loc,'target':target,'ortho_scale':scale}
(RUN/'data/render_metrics.json').write_text(json.dumps({'input':entry,'views':metrics,'settings':'Cycles CPU,16 samples,1100x825,original lights/world/materials,all geometry visible','peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2))
assert hashlib.sha256(path.read_bytes()).hexdigest()==entry['sha256']
