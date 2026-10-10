"""Diagnostic only: temporary cameras and sampled rotations, never saves blend."""
from pathlib import Path
import bpy,json,hashlib,time,resource,math
from mathutils import Vector
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
candidate=Path(bpy.data.filepath);label=candidate.stem.split('_')[-1];old_sha=hashlib.sha256(candidate.read_bytes()).hexdigest();out=RUN/'renders/preview'/label;out.mkdir(parents=True,exist_ok=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=16;sc.cycles.use_denoising=True;sc.cycles.device='CPU';sc.render.resolution_x=1000;sc.render.resolution_y=800;sc.render.resolution_percentage=100
views={'main_front':((260,-1060,267),(0,-785,133),300,False,False),'main_side':((360,-786,150),(0,-786,130),245,False,False),'main_rear':((220,-550,270),(0,-786,145),300,False,False),'interface_section':((360,-786,95),(0,-786,95),225,True,False),'extreme_pose':((260,-1060,267),(0,-785,133),315,False,True),'context':((470,-1220,380),(0,-780,110),650,False,False)}
yaw=bpy.data.objects['B14.laser.yaw'];pitch=bpy.data.objects['B14.laser.pitch'];yr=yaw.rotation_euler.copy();pr=pitch.rotation_euler.copy();metrics={}
for name,(loc,target,scale,section,extreme) in views.items():
 yaw.rotation_euler=yr;pitch.rotation_euler=pr
 if extreme:yaw.rotation_euler.z=math.radians(25);pitch.rotation_euler.x=math.radians(-20)
 bpy.context.view_layer.update();d=bpy.data.cameras.new('B21.review.'+name);o=bpy.data.objects.new(d.name,d);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;d.clip_end=15000
 if section:d.clip_start=360.01
 sc.camera=o;sc.render.filepath=str(out/(name+'.png'));t=time.monotonic();bpy.ops.render.render(write_still=True);metrics[name]=time.monotonic()-t
assert hashlib.sha256(candidate.read_bytes()).hexdigest()==old_sha
(out/'metrics.json').write_text(json.dumps({'candidate_sha256':old_sha,'seconds':metrics,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'settings':'Cycles CPU 16 samples 1000x800 original material/light/world; no save','section_note':'interface_section camera near clip at world X≈0 omits positive-X half, no section cap added, no geometry edited','pose_note':'extreme_pose yaw25/elev20 temporary only'},indent=2))
