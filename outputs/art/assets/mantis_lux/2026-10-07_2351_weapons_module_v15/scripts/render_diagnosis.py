"""Fixed R3 diagnostic views, temporary cameras only; never saves blend or changes geometry."""
from pathlib import Path
import bpy,json,hashlib,time,resource,math
from mathutils import Vector
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
IN=json.loads((RUN/'data/inputs.json').read_text());candidate=ROOT/IN['candidate']['path']
assert Path(bpy.data.filepath).resolve()==candidate.resolve()
assert hashlib.sha256(candidate.read_bytes()).hexdigest()==IN['candidate']['sha256']
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=16;sc.cycles.use_denoising=True;sc.cycles.device='CPU';sc.render.resolution_x=1000;sc.render.resolution_y=800;sc.render.resolution_percentage=100
out=RUN/'renders/preview/r3_diagnosis';out.mkdir(parents=True,exist_ok=True)
views={'main_front':((260,-1060,267),(0,-785,133),300),'main_side':((360,-786,160),(0,-786,130),240),'main_rear':((220,-550,270),(0,-786,145),300),'turret_front':((847,-544,425),(633,-296,218),280),'turret_side':((940,-285,245),(633,-285,207),215)}
metrics={}
for name,(loc,target,scale) in views.items():
 d=bpy.data.cameras.new('B15.review.'+name);o=bpy.data.objects.new(d.name,d);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;d.clip_end=15000;sc.camera=o;sc.render.filepath=str(out/(name+'.png'));t=time.monotonic();bpy.ops.render.render(write_still=True);metrics[name]=time.monotonic()-t
assert hashlib.sha256(candidate.read_bytes()).hexdigest()==IN['candidate']['sha256']
(out/'metrics.json').write_text(json.dumps({'candidate':IN['candidate'],'seconds':metrics,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'settings':'Cycles CPU 16 samples 1000x800; original lighting/materials/environment; temporary cameras only; no blend saved; neutral pose'},indent=2))
