"""One original-light diagnostic view per registered bounded command; never save scene."""
import bpy,json,sys,time,hashlib,resource
from pathlib import Path
from mathutils import Vector
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());R=Path(__file__).resolve().parents[1]
view=sys.argv[sys.argv.index('--')+1];check=json.loads((R/'data/context_check.json').read_text());assert check['passed'];p=ROOT/check['input']['path'];sha=lambda:hashlib.sha256(p.read_bytes()).hexdigest();h=sha();assert h==check['input']['sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=24;s.cycles.use_denoising=True;s.render.resolution_x=1200;s.render.resolution_y=900;s.render.resolution_percentage=100
views={'full_core_context':((280,570,375),(0,-30,247),530),'local_top':((-21,87,350),(-21,87,238),62),'local_side':((-115,87,244),(-21,87,238),62),'local_low':((-70,220,237),(-21,87,238.4),62)}
loc,target,scale=views[view];cam=bpy.data.cameras.new('B58.diagnostic.'+view);o=bpy.data.objects.new(cam.name,cam);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();cam.type='ORTHO';cam.ortho_scale=scale;cam.clip_start=.1;cam.clip_end=10000;s.camera=o;s.render.filepath=str(R/'renders/preview'/(view+'.png'));T=time.monotonic();bpy.ops.render.render(write_still=True)
(R/'data'/('render_'+view+'.json')).write_text(json.dumps({'input':check['input'],'view':view,'location':loc,'target':target,'scale':scale,'seconds':time.monotonic()-T,'settings':'Cycles CPU24 samples1200x900 denoising','disclosure':'All original materials/lights/world and object visibility retained; ephemeral diagnostic camera; no scene save. Occluded interfaces not visually accepted.','blender':bpy.app.version_string,'peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2));assert sha()==h
