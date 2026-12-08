"""Read-only model, four temporary original-light review views; no blend save."""
import sys,time,json
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from common import *
START=time.monotonic();receipt=json.loads((RUN/'data/candidate_receipt.json').read_text());candidate=RUN/receipt['candidate']
assert Path(bpy.data.filepath).resolve()==candidate.resolve() and sha(candidate)==receipt['sha256']
g=geom(bpy.data.objects[P['target']]);vs=[Vector(v) for v in g['vertices']];lo=Vector([min(v[i] for v in vs) for i in range(3)]);hi=Vector([max(v[i] for v in vs) for i in range(3)]);center=(lo+hi)/2
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.resolution_x=1320;scene.render.resolution_y=990;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
views=[('whole_oblique',(430,-350,320),center,390),('side',(490,20,120),center,350),('low_inner',(-360,-200,45),center,350),('neighbors',(520,-520,650),Vector((650,-280,120)),830)]
outputs=[]
for name,offset,aim,scale in views:
 data=bpy.data.cameras.new('P53.review.'+name);ob=bpy.data.objects.new('P53.review.'+name,data);scene.collection.objects.link(ob);ob.location=aim+Vector(offset);ob.rotation_euler=(aim-ob.location).to_track_quat('-Z','Y').to_euler();data.type='ORTHO';data.ortho_scale=scale;data.clip_end=10000;scene.camera=ob
 path=RUN/'renders/preview'/ (name+'.png');assert not path.exists(),'View exists, no unregistered retry';scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);outputs.append({'view':name,'path':str(path.relative_to(RUN)),'sha256':sha(path),'eye':list(ob.location),'aim':list(aim),'scale':scale});print('P53_VIEW',name,flush=True)
write('data/render_receipt.json',{'candidate_sha256':receipt['sha256'],'views':outputs,'elapsed_seconds':time.monotonic()-START,'source_lights_world_materials':'unchanged; render configuration/cameras temporary only','visual_review':'not_yet_viewed','model_saved':False});assert sha(candidate)==receipt['sha256']
