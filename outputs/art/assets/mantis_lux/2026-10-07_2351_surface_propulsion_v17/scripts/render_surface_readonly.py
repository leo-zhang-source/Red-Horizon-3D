"""Fixed R3 diagnostic views only: temporary cameras/settings, no model saves."""
import sys,json,time,hashlib,resource,platform
from pathlib import Path
sys.dont_write_bytecode=True
import bpy
from mathutils import Vector
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
source=Path(bpy.data.filepath);sha=lambda:hashlib.sha256(source.read_bytes()).hexdigest();before=sha();assert before=='a71df660d14d2745116829f671b6ebde88621e9d4ae9f28595e56fb753685749'
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=16;sc.cycles.use_denoising=True;sc.cycles.device='CPU';sc.render.resolution_x=1320;sc.render.resolution_y=990;sc.render.resolution_percentage=100
out=RUN/'renders/preview';out.mkdir(parents=True,exist_ok=True)
views={'hero':((1700,-2300,2300),(0,-60,45),2900),'top':((0,0,3600),(0,0,0),2900),'stern':((0,-3000,750),(0,-200,80),2850),'side':((3000,-300,600),(0,-50,80),2250),'propulsion':((710,-1130,300),(330,-626,30),670),'fin':((1060,-400,600),(758,-289,154),420),'spine':((320,370,560),(0,375,160),720),'repair_zone':((720,-860,700),(220,-390,120),580)}
metrics={}
for name,(loc,target,scale) in views.items():
 d=bpy.data.cameras.new('diagnostic.'+name);o=bpy.data.objects.new(d.name,d);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;d.clip_end=15000;sc.camera=o;sc.render.filepath=str(out/(name+'.png'));t=time.monotonic();bpy.ops.render.render(write_still=True);metrics[name]={'seconds':time.monotonic()-t,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'camera_location':loc,'target':target,'ortho_scale':scale}
assert sha()==before
(RUN/'data/render_result.json').write_text(json.dumps({'input_sha256_before':before,'input_sha256_after':sha(),'views':metrics,'settings':'Cycles CPU 16 samples 1320x990; source materials/world/lights unchanged; temporary cameras only; no model saves','version':bpy.app.version_string,'platform':platform.platform()},indent=2));print('Fixed R3 diagnostic rendering complete; source unchanged')
