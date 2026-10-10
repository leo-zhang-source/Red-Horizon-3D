import sys,json,math,hashlib
sys.dont_write_bytecode=True
from proposal_geometry import *
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/scripts'));import deck_math as M
F=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json').read_text());G=proposed(F)
circle=lambda r:[[r*math.cos(i*math.tau/64),-789+r*math.sin(i*math.tau/64)] for i in range(64)]
contact=[]
for yaw in [-25,-20,-15,-12.5,-10,-5,0,5,10,12.5,15,20,25]:
 a=math.radians(yaw);frame=[]
 for i in range(64):
  x,y=64*math.cos(i*math.tau/64),32*math.sin(i*math.tau/64);frame.append([x*math.cos(a)-y*math.sin(a),-789+x*math.sin(a)+y*math.cos(a)])
 ar={r:M.area(M.clip(circle(r),frame)) for r in [14,33,35]};contact.append({'yaw':yaw,'titanium_frame_area':ar[33]-ar[14],'bronze_frame_area':ar[35]-ar[33],'total_frame_area':ar[35]-ar[14],'exposed_bearing_top_area':P['interfaces']['bearing_top_total_gross_area']-(ar[35]-ar[14])})
feet=[];frame=[[64*math.cos(i*math.tau/64),-789+32*math.sin(i*math.tau/64)] for i in range(64)]
for q in P['yokes']['contact_patches']:
 a,b=q['x'];c,d=q['y'];poly=[[a,c],[b,c],[b,d],[a,d]];feet.append({'foot':q,'actual_polygon_overlap_area':M.area(M.clip(poly,frame))})
axis=[]
for n in ['B14.laser.optical_hull','B14.laser.rear_collar']:
 xs=[]
 for t in G[n]:
  a,b,c=t;u=[b[1]-a[1],b[2]-a[2]];v=[c[1]-a[1],c[2]-a[2]];w=[-752-a[1],116-a[2]];det=u[0]*v[1]-u[1]*v[0]
  if abs(det)<1e-12:continue
  s=(w[0]*v[1]-w[1]*v[0])/det;r=(u[0]*w[1]-u[1]*w[0])/det
  if s>=-1e-9 and r>=-1e-9 and s+r<=1+1e-9:xs.append(a[0]+s*(b[0]-a[0])+r*(c[0]-a[0]))
 axis.append({'part':n,'actual_axis_intersections_x':sorted(set(round(x,8) for x in xs))})
# Exact integration of linear thickness over each convex numerical cell.
volume=0
for c in S['cells']:
 for tri in fan(c['polygon']):volume+=M.area(tri)*sum(evalp(c['top_plane'],p)-evalp(c['bottom_plane'],p) for p in tri)/3
contacts=S['contact_cells'];contact_maxthick=max(max(80.5-evalp(c['bottom_plane'],p) for p in c['polygon']) for c in S['cells'] if c['top_label']=='plateau')
# Actual connected vertical stack maximum restricted to seat plateau AND annular foundation.
combined=0
for c in S['cells']:
 if c['top_label']!='plateau':continue
 patch=M.clip(c['polygon'],circle(36))
 if not patch:continue
 for p in patch:
  if math.hypot(p[0],p[1]+789)>=14-1e-6:combined=max(combined,83-evalp(c['bottom_plane'],p))
result={'seat_foundation_contact_area':S['summary']['seat_foundation_contact_area'],'foundation_whole_annulus_area':P['interfaces']['foundation_whole_annulus_area'],'actual_frame_contact_by_yaw':contact,'correction_to_initial_nominal_labels':'Initial interface formulas are GROSS annulus areas, not all direct frame-contact areas: frame minor radius32 is less than bearing35. Actual intersections above govern any future1% checks; do not silently test gross full contact or lower threshold. No geometry changed.','area_tolerance_fraction':.01,'yoke_frame_actual_contacts':feet,'joint_axis_contacts':axis,'explicit_allowed_joint_regions':{'trunnion_to_optical_hull_or_rear_collar':'same side33<=absX<=45 and (Y+752)^2+(Z-116)^2<=10^2, finite true shaft region; full point/contact check still required at pitches','trunnion_to_yoke':'same side48<=absX<=60, same radius10 cylinder','trunnion_to_cap':'same side62.2<=absX<=64, radius10','trunnion_to_trim':'same side59.5<=absX<=62, radius10','yoke_to_trim':'same side59.5<=absX<=60, radius18 actual64-sided/octagonal trim boundary, no root-region exemption','fixed_layer_interfaces':'only declared horizontal planes and actual intersection polygons','inlay_socket':'only actual64-gon radius33 inner wall Z84..84.5 and floorZ84/r33..35, exposed titanium/bronze outer faces complementary'},'seat_volume_m3':volume,'thickness_basis':'A22.142 compares fitted_plinth only, verified actual B24 facets. Foundation is a distinct existing fixed ring and is separately disclosed; no hiding a solid extension in another ID.','new_connected_seat_plus_foundation_vertical_max':combined,'new_fitted_plinth_max':S['summary']['thickness_range'][1],'limits':['joint full-surface/containment classifications pending; centerline is not sufficient alone','combined fixed stack disclosed separately;22.142 comparison uses the same fitted_plinth-only basis as the actual B24 baseline, not a hidden object split','geometric continuous connected annulus does not certify stress under rear cantilever']}
(RUN/'data/interface_preflight.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k not in ['explicit_allowed_joint_regions','actual_frame_contact_by_yaw']},indent=2));print('frame areas',contact)
