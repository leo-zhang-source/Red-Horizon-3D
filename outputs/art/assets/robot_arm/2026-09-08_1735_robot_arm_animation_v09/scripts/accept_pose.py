import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from robot_common import *
cs=[[40,-20,-30,-70],[40,-20,-35,-65],[40,-20,-40,-60]]
rs=[checked(a) for a in cs]
for r in rs:assert r['pass'],r
(B/'data/accepted_fold_candidates.json').write_text(json.dumps(rs,indent=2))
chosen=rs[0];setpose(chosen['angles']);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(B/'workfiles/RobotArm_v09_stage1_folded.blend'))
(B/'data/selected_pose.json').write_text(json.dumps(chosen,indent=2))
trajectory=[]
for f in range(73):
 t=f/72;r=checked([a*(1-t) for a in chosen['angles']]);r['sample']=f;trajectory.append(r)
(B/'data/preliminary_transition_check.json').write_text(json.dumps(trajectory,indent=2))
print('TRANSITION_FAILURES',[(r['sample'],r['aircraft_intersections'],r['new_self_intersections']) for r in trajectory if not r['pass']],flush=True)
setpose([0,0,0,0]);point=Vector((2.52,3.55,2.49));nearest=[]
for n,g in airgeo.items():
 h=bvh(g).find_nearest(point)
 if h[0] is not None:nearest.append((h[3],n,list(h[0]),list(h[1])))
print('NEAREST_ENGINE',sorted(nearest)[:12],flush=True)
(B/'data/work_contact_nearest.json').write_text(json.dumps(sorted(nearest)[:20],indent=2))
# Candidate previews use a separate review camera, original scene cameras untouched.
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=True;s.render.resolution_x=960;s.render.resolution_y=650;s.render.resolution_percentage=100
for vl in s.view_layers:vl.use=vl.name=='Main_Scene'
for c in bpy.data.collections:
 if c.name.startswith('Review_'):c.hide_render=True
p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices()
for d in p.devices:d.use=d.type=='METAL'
s.cycles.device='GPU'
d=bpy.data.cameras.new('ReviewOnly_v09_Pose');cam=bpy.data.objects.new(d.name,d);s.collection.objects.link(cam);cam.location=(11,-5,5.7);cam.rotation_euler=(Vector((5.45,3.55,1.9))-cam.location).to_track_quat('-Z','Y').to_euler();d.lens=54;s.camera=cam
for m in s.timeline_markers:m.camera=None
for i,a in enumerate(cs,1):
 setpose(a);s.camera=cam;s.render.filepath=str(B/f'renders/preview/fold_candidate_{i:02}.png');bpy.ops.render.render(write_still=True)
print('STAGE1_ACCEPTED',chosen,flush=True)
