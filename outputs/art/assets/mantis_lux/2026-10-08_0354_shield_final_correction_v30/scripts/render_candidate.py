"""Original light/world/material views; transient cameras, no model save."""
from pathlib import Path
import bpy,sys,json,time,resource,hashlib
from mathutils import Vector
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());source=Path(bpy.data.filepath);sha=lambda:hashlib.sha256(source.read_bytes()).hexdigest();before=sha();sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=16;sc.cycles.use_denoising=True;sc.cycles.device='CPU';sc.render.resolution_x=1320;sc.render.resolution_y=990;sc.render.resolution_percentage=100
views={'hero':((1700,-2300,2300),(0,-60,45),2900),'top':((0,0,3600),(0,0,0),2900),'repair_zone':((720,-860,700),(220,-390,120),580),'shield_detail':((780,-650,750),(415,-217,180),520),'shield_edge':((650,-490,218),(405,-290,181),370),'root_edge':((730,-340,248),(400,-135,196),330),'seams':((650,-600,650),(400,-320,162),380),'bridge':((570,-555,315),(375,-348,142),240),'root_foot':((536,-146,170),(482,-112,161),95),'inner_foot':((460,-347,165),(404,-288,165),95)}
sel=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(views);out=R/'renders/preview';out.mkdir(parents=True,exist_ok=True);metrics={}
for name in sel:
 loc,target,scale=views[name];d=bpy.data.cameras.new('B30.transient.'+name);o=bpy.data.objects.new(d.name,d);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;d.clip_end=15000;sc.camera=o;sc.render.filepath=str(out/(name+'.png'));t=time.monotonic();bpy.ops.render.render(write_still=True);metrics[name]={'seconds':time.monotonic()-t,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'camera':loc,'target':target,'scale':scale}
assert sha()==before
(R/'data'/('render_'+sel[0]+'.json')).write_text(json.dumps({'candidate':str(source.relative_to(ROOT)),'sha256_before':before,'sha256_after':sha(),'views':metrics,'settings':'Cycles CPU16 samples1320x990, denoising; original material/light/world; transient cameras; no save'},indent=2));print(json.dumps(metrics))
