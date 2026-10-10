"""Read-only fixed-sample preview; no geometry/material/light/world changes or saves."""
import sys,json,time,resource,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
import bpy
from mathutils import Vector
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
source=Path(bpy.data.filepath);sha=lambda:hashlib.sha256(source.read_bytes()).hexdigest();before=sha();sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=16;sc.cycles.use_denoising=True;sc.cycles.device='CPU';sc.render.resolution_x=1320;sc.render.resolution_y=990;sc.render.resolution_percentage=100
out=RUN/'renders/preview'/source.stem;out.mkdir(parents=True,exist_ok=True)
views={'hero':((1700,-2300,2300),(0,-60,45),2900),'top':((0,0,3600),(0,0,0),2900),'repair_zone':((720,-860,700),(220,-390,120),580),'shield_detail':((780,-650,750),(415,-217,180),520),'shield_edge':((650,-490,218),(405,-290,181),370),'root_edge':((730,-340,248),(400,-135,196),330)}
metrics={}
for n,(loc,target,scale) in views.items():
 d=bpy.data.cameras.new('B20.inspect.'+n);o=bpy.data.objects.new(d.name,d);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;d.clip_end=15000;sc.camera=o;sc.render.filepath=str(out/(n+'.png'));t=time.monotonic();bpy.ops.render.render(write_still=True);metrics[n]={'seconds':time.monotonic()-t,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'camera':loc,'target':target,'scale':scale}
assert sha()==before
(RUN/'data'/('render_'+source.stem+'.json')).write_text(json.dumps({'candidate':str(source.relative_to(ROOT)),'sha256_before':before,'sha256_after':sha(),'views':metrics,'settings':'Cycles CPU16 samples1320x990; original material/light/world; transient cameras; no save'},indent=2));print('Rendered six sample diagnostic views; source unchanged')
