"""Original scene lighting/materials; temporary cameras/pose only, no model save."""
from pathlib import Path
import bpy,json,hashlib,time,math,resource
from mathutils import Vector,Matrix
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
candidate=Path(bpy.data.filepath);oldsha=hashlib.sha256(candidate.read_bytes()).hexdigest();out=RUN/'renders/preview/correction1';out.mkdir(parents=True,exist_ok=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=16;sc.cycles.use_denoising=True;sc.cycles.device='CPU';sc.render.resolution_x=1000;sc.render.resolution_y=800;sc.render.resolution_percentage=100
# First five are exactly l0 camera locations/targets/scales.
views={'main_front':((260,-1060,267),(0,-785,133),300,False),'main_side':((360,-786,150),(0,-786,130),245,False),'main_rear':((220,-550,270),(0,-786,145),300,False),'extreme_pose':((260,-1060,267),(0,-785,133),315,True),'context':((470,-1220,380),(0,-780,110),650,False),'low_aft':((180,-1100,100),(0,-790,115),320,False),'interface_actual':((260,-805,78),(0,-788,78),180,False)}
yaw=bpy.data.objects['B14.laser.yaw'];pitch=bpy.data.objects['B14.laser.pitch'];yr=yaw.matrix_basis.copy();pr=pitch.matrix_basis.copy();metrics={}
for name,(loc,target,scale,extreme) in views.items():
 yaw.matrix_basis=yr;pitch.matrix_basis=pr
 if extreme:yaw.matrix_basis=yr@Matrix.Rotation(math.radians(25),4,'Z');pitch.matrix_basis=pr@Matrix.Rotation(math.radians(-20),4,'X')
 bpy.context.view_layer.update();d=bpy.data.cameras.new('B24.review.'+name);o=bpy.data.objects.new(d.name,d);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;d.clip_start=.1;d.clip_end=15000;sc.camera=o;sc.render.filepath=str(out/(name+'.png'));t=time.monotonic();bpy.ops.render.render(write_still=True);metrics[name]=time.monotonic()-t
assert hashlib.sha256(candidate.read_bytes()).hexdigest()==oldsha
(out/'metrics.json').write_text(json.dumps({'candidate_sha256':oldsha,'seconds':metrics,'total_seconds':sum(metrics.values()),'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'settings':'Cycles CPU16 samples1000x800, original lights/materials/world, no hidden neighbors or model save','camera_specs':views,'diagnostic_notes':{'low_aft':'full weapon and rearward slope visible from lower aft camera; no geometry clipping','interface_actual':'local low-side contact evidence without clip/transparency; upper optical body outside local framing, complete body retained in original five views','extreme_pose':'temporary world-Z yaw25/pitch20; no save'}},indent=2));print('Seven views complete, fixed input unchanged',oldsha)
