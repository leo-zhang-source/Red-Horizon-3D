"""Fixed first-piece render only; temporary cameras, explicit optical section clip, never save."""
from pathlib import Path
import bpy,json,time,resource,hashlib
from mathutils import Vector
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent
(R/'renders/preview/a4').mkdir(exist_ok=True);p=R/'workfiles/core_contact_a4.blend';before=hashlib.sha256(p.read_bytes()).hexdigest();bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=24;s.cycles.use_denoising=True;s.render.resolution_x=1200;s.render.resolution_y=900;s.render.resolution_percentage=100
views={'core_top':((0,-67.5,1000),(0,-67.5,240),590,.1),'core_low_sample_front':((280,570,375),(0,-30,247),530,.1),'sample_side':((370,78,260),(0,78,249),155,.1),'outer_foot':((85,210,278),(0,117,238),105,.1),'inner_landing':((82,5,325),(0,63,254),150,.1),'section_x6':((350,85,248),(0,85,248),145,344)}
metrics={}
for n,(loc,target,scale,near) in views.items():
 d=bpy.data.cameras.new('B18.review.'+n);o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;d.clip_start=near;d.clip_end=10000;s.camera=o;s.render.filepath=str(R/'renders/preview/a4'/(n+'.png'));t=time.monotonic();bpy.ops.render.render(write_still=True);metrics[n]={'seconds':time.monotonic()-t,'location':loc,'target':target,'scale':scale,'near_clip':near,'section_disclosure':'Camera near-plane cuts at world X=6; no geometry saved or hidden' if near>1 else 'All geometry visible, original lights/world'}
(R/'data/render_metrics_a4.json').write_text(json.dumps({'candidate_sha256':before,'views':metrics,'settings':'Cycles CPU24 samples1200x900 original lighting/world/materials','peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2));assert hashlib.sha256(p.read_bytes()).hexdigest()==before
