"""P06 candidate views, temporary cameras/settings only; never save model."""
import bpy,json,time,hashlib,resource
from pathlib import Path
from mathutils import Vector
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
candidate=RUN/'workfiles/carrier05_t0.blend';sha=hashlib.sha256(candidate.read_bytes()).hexdigest();bpy.ops.wm.open_mainfile(filepath=str(candidate));s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=24;s.cycles.use_denoising=True;s.render.resolution_x=1200;s.render.resolution_y=900;s.render.resolution_percentage=100
views={'local_top':((25,87,350),(25,87,238),55),'local_low_oblique':((70,220,237),(25,87,238.4),55),'side_back_interface':((115,87,242),(25,87,238),52),'full_core_context':((280,570,375),(0,-30,247),530)}
metrics={}
for name,(loc,target,scale) in views.items():
 cam=bpy.data.cameras.new('P06.review.'+name);o=bpy.data.objects.new(cam.name,cam);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();cam.type='ORTHO';cam.ortho_scale=scale;cam.clip_start=.1;cam.clip_end=10000;s.camera=o;s.render.filepath=str(RUN/'renders/preview'/(name+'.png'));t=time.monotonic();bpy.ops.render.render(write_still=True);metrics[name]={'seconds':time.monotonic()-t,'location':loc,'target':target,'scale':scale,'disclosure':'Original materials/lights/world, no object hidden; neighboring geometry may occlude the thin carrier'}
(RUN/'data/render_metrics_t0.json').write_text(json.dumps({'candidate_sha256':sha,'views':metrics,'settings':'CyclesCPU24samples1200x900;temporary cameras only, no save','peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2));assert hashlib.sha256(candidate.read_bytes()).hexdigest()==sha
