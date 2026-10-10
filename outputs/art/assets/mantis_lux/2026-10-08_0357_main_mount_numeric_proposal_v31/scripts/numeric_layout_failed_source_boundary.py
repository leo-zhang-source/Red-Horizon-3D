"""Single P12 analytical layout; no Blender/model generation. Pure coordinates and sections."""
from pathlib import Path
import json,math,sys
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/scripts'));import deck_math as M
cy=-736.;N=64
foot=[[-68,-826],[68,-826],[78,-816],[78,-678],[68,-668],[-68,-668],[-78,-678],[-78,-816]]
if M.signed(foot)<0:foot.reverse()
seat=M.analyze('one longitudinal chamfered seat',foot)
ring=M.analyze('foundation outer44',[[46*math.cos(i*math.tau/N),cy+46*math.sin(i*math.tau/N)] for i in range(N)])
# Upper fixed-seat envelope: few plane patches, NOT a radial cone or separate cosmetic shell.
tail0=M.height(0,-826)[0]+2
slope=(112-tail0)/42
planes={'plateau':[0,0,112],'aft_ramp':[0,slope,tail0+slope*826],'right_chamfer':[-2,0,212],'left_chamfer':[2,0,212]}
def top(x,y):return max(M.height(x,y)[0]+2,min(a*x+b*y+c for a,b,c in planes.values()))
body_ids=['B14.laser.'+s for s in ['optical_hull','rear_collar','muzzle_armor','focus_bezel','focus_outer','focus_red','recessed_lens','inner_optic','dorsal_cap']]
body={n:{'vertices':[[x,y+42,z+36] for x,y,z in M.D['owned'][n]['vertices']],'triangles':M.D['owned'][n]['triangles']} for n in body_ids}
poses=[]
for yaw in [-25,-20,-15,-12.5,-10,-5,0,5,10,12.5,15,20,25]:
 for pitch in [0,2.5,5,7.5,10,12.5,15,17.5,20]:
  a=math.radians(-pitch);b=math.radians(yaw);p=[]
  for d in body.values():
   for x,y,z in d['vertices']:
    u,v=y+704,z-157;y=-704+u*math.cos(a)-v*math.sin(a);z=157+u*math.sin(a)+v*math.cos(a);u,v=x,y-cy;x=u*math.cos(b)-v*math.sin(b);y=cy+u*math.sin(b)+v*math.cos(b);p.append([x,y,z])
  poses.append({'yaw':yaw,'pitch':pitch,'bounds':[[min(v[i] for v in p) for i in range(3)],[max(v[i] for v in p) for i in range(3)]],'body_global_min_z_above_frame_top':min(v[2] for v in p)-123.5})
frame=[]
for yaw in [-25,-20,-15,-12.5,-10,-5,0,5,10,12.5,15,20,25]:
 a=math.radians(yaw);dom=[]
 for i in range(N):
  x,y=64*math.cos(i*math.tau/N),44*math.sin(i*math.tau/N);dom.append([x*math.cos(a)-y*math.sin(a),cy+x*math.sin(a)+y*math.cos(a)])
 q=M.analyze('rotor_'+str(yaw),dom);frame.append({'yaw':yaw,'source_z_range':q['source_z_range'],'missing_area':q['missing_area_m2'],'deck_clearance':117-q['source_z_range'][1],'fixed_seat_clearance':117-max(top(*v) for c in q['cells'] for v in c['polygon']),'domain':dom})
factor=N/2*math.sin(math.tau/N)
params={'status':'single numeric proposal; no model produced or authorized','world_axes':{'yaw':'world+Z +-25deg','pitch':'independent local X with -0..20deg in neutral world frame, no added roll'},'roots':{'platform':[0,cy,M.height(0,cy)[0]+.008],'yaw':[0,cy,117],'pitch':[0,-704,157]},'body_delta_from_l0':[0,42,36],'body_delta_from_B24_correction1':[0,42,42],'body_ids':body_ids,'shaft_trim_cap_delta_from_l0':[0,32,21],'fixed_seat':{'id':'B14.laser.fitted_plinth','footprint':foot,'bottom':'highest actual source +.008','top':'max(highest source+2, min(all four declared planes))','upper_planes':planes,'plateau_z':112,'material':'B14.ceramic_violet','load_domain':seat,'side_chamfer_slope':2,'tail_ramp_angle_deg':math.degrees(math.atan(slope))},'foundation':{'id':'B14.laser.foundation','radii':[12,46],'z':[112,114],'material':'B14.ceramic_violet'},'bearing':{'id':'B14.laser.bearing','cross_section_radius_z':[[12,114],[44,114],[44,116.4],[42,116.4],[42,117],[12,117]],'material':'B14.titanium'},'inlay':{'id':'B14.laser.bearing_inlay','radii':[42,44],'z':[116.4,117],'material':'B14.muted_bronze'},'yaw_frame':{'id':'B21.laser.support.yaw_bridge','ellipse':[64,44],'z':[117,123.5],'material':'B14.titanium'},'yokes':{'ids':['B14.laser.yoke.-1','B14.laser.yoke.1'],'x_intervals':[[-60,-48],[48,60]],'yz_profile':[[-750,123.5],[-722,123.5],[-686,148],[-686,171],[-704,177],[-719,170],[-738,142],[-754,139],[-754,130]],'material':'B14.titanium','contact_patches':[{'x':[-60,-48],'y':[-750,-722],'z':123.5,'area':336},{'x':[48,60],'y':[-750,-722],'z':123.5,'area':336}]},'interfaces':{'seat_foundation':factor*(46**2-12**2),'foundation_bearing':factor*(44**2-12**2),'bearing_frame_titanium':factor*(42**2-12**2),'inlay_frame_bronze':factor*(44**2-42**2),'bearing_inlay_floor':factor*(44**2-42**2),'bearing_frame_total':factor*(44**2-12**2),'radius_segments':64,'area_tolerance_fraction':.01},'new_ids':[],'removed_existing_ids':[],'source_absent_do_not_recreate':['B15.laser.support.'+s+'.'+str(k) for s in ['fore_web','aft_web'] for k in [-1,1]],'expected_object_count':1938,'unchanged_non_target_count':1913,'ring_analysis':ring,'pose_vertex_bounds':poses,'frame_domains':frame,'limitations':['mathematical specifications only, not actual saved geometry validation','vertex separation proves whole optical body above horizontal frame at sampled poses (linear triangle interiors), not neighbor clearance','fixed-seat max/min plane arrangement and full geometry preflight require further numerical coverage before release','continuous sweep and full solid containment not yet proven']}
(RUN/'data/proposed_parameters.json').write_text(json.dumps(params,indent=2));(RUN/'data/proposed_optical_coordinates.json').write_text(json.dumps(body,separators=(',',':')))
print(json.dumps({'source_area':seat['area_m2'],'missing':seat['missing_area_m2'],'source_z':seat['source_z_range'],'ring_source_z':ring['source_z_range'],'tail_angle':params['fixed_seat']['tail_ramp_angle_deg'],'min_body_frame_clearance':min(x['body_global_min_z_above_frame_top'] for x in poses),'min_rotor_deck':min(x['deck_clearance'] for x in frame),'min_rotor_fixed_seat':min(x['fixed_seat_clearance'] for x in frame),'areas':params['interfaces']},indent=2))
