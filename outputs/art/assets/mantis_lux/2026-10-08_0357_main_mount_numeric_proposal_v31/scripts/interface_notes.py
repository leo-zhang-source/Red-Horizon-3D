from pathlib import Path
import json,sys,math
sys.dont_write_bytecode=True
from proposal_geometry import *
D=json.loads((RUN/'data/full_actual_geometry.json').read_text());G=proposed(D);h=G['B14.laser.optical_hull'];xs=[]
y,z=-704,157
for t in h:
 a,b,c=t;u=[b[1]-a[1],b[2]-a[2]];v=[c[1]-a[1],c[2]-a[2]];w=[y-a[1],z-a[2]];det=u[0]*v[1]-u[1]*v[0]
 if abs(det)<1e-12:continue
 s=(w[0]*v[1]-w[1]*v[0])/det;r=(u[0]*w[1]-u[1]*w[0])/det
 if s>=-1e-9 and r>=-1e-9 and s+r<=1+1e-9:xs.append(a[0]+s*(b[0]-a[0])+r*(c[0]-a[0]))
xs=sorted(set(round(v,8) for v in xs));assert len(xs)==2
# Exact convex64-sided frame clipping for each rectangular foot.
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/scripts'));import deck_math as M
frame=[[64*math.cos(i*math.tau/64),-736+44*math.sin(i*math.tau/64)] for i in range(64)];feet=[]
for q in P['yokes']['contact_patches']:
 a,b=q['x'];c,d=q['y'];poly=[[a,c],[b,c],[b,d],[a,d]];cut=M.clip(poly,frame);feet.append({'foot':q,'actual_polygon_overlap_area':M.area(cut),'foot_outside_area':M.area(poly)-M.area(cut)})
maxsource=P['ring_analysis']['source_z_range'][1]
out={'axle_axis_actual_optical_hull_intersections_x':xs,'shaft_inner_x_abs':33,'axis_embed_each_side_m':min(abs(v) for v in xs)-33,'axle_to_optical_full_cylinder_contact':'axis only; full region/solid intended contact needs future actual geometry check, not established by centerline','yoke_frame_contacts':feet,'body_yoke_x_gap_neutral_pitch':3,'pitch_rotation_keeps_x_gap':True,'height_accounting':{'annular_source_max':maxsource,'lowest_possible_plateau_for_this_footprint_at_nominal_gap':maxsource+.008,'chosen_plateau':112,'chosen_extra_plateau_clearance':112-(maxsource+.008),'chosen_foundation_thickness':2,'chosen_bearing_height':3,'chosen_frame_height':6.5,'chosen_frame_top':123.5,'source_B24_neutral_body_min_z':88.5,'chosen_body_delta_z':42,'new_body_min_z':130.5,'chosen_sampled_gap_above_frame':7,'note':'Only source nonpenetration at the chosen footprint is a necessary lower bound. Footprint,112,2/3/6.5 and+42 are this failed proposal choices, not globally necessary dimensions or proof of impossibility.'},'load_chain':['actual original highest deck -> complete fixed-seat bottom','full fixed-seat upper annulus -> foundation','foundation -> titanium bearing','bearing titanium + bronze inset complementary top -> frame','frame -> left/right actual rectangular lower yoke faces','thick yokes -> trunnions -> protected optical body (axis embedding sampled; entire joint region requires future full check)'],'bronze_exterior_nonoverlap':'L-section bearing at r42..44/Z116.4..117 removed from titanium; copper occupies it. Outer exposed r44 wall split atZ116.4, top radial domains r12..42 and42..44 complementary. Internal floor andr42 wall intentional mating only; actual future meshes must independently verify zero exposed overlap.'}
(RUN/'data/interface_height_notes.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
