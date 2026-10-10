from deck_math import *
Q=json.loads((RUN/'data/vertical_axis_candidate_v2.json').read_text());cy=-788
# Exact analytic seat specification over verified real source; not new mesh geometry.
def top(x,y):
 dy=y-cy;r=math.hypot(x,dy)
 if r<=22:return 75.3
 ry=24 if dy>=0 else 36;outer=1/math.sqrt((x/r/66)**2+(dy/r/ry)**2);t=max(0,min(1,(r-22)/(outer-22)));return 75.3*(1-t)+(height(x,y)[0]+2)*t
sections=[]
for yy in [-823.9,-817,-810,-800,-788,-776,-766,-764.1]:
 ry=24 if yy>=cy else 36;w=66*math.sqrt(1-((yy-cy)/ry)**2);points=[]
 for i in range(401):
  x=-w+2*w*i/400;z=height(x,yy)[0]+.008;points.append({'x':x,'bottom_z':z,'top_z':top(x,yy),'thickness':top(x,yy)-z})
 thickness=[p['thickness'] for p in points];crossarea=sum((a['thickness']+b['thickness'])/2*(b['x']-a['x']) for a,b in zip(points,points[1:]));sections.append({'world_y':yy,'width_m':2*w,'bottom_z_range':[min(p['bottom_z'] for p in points),max(p['bottom_z'] for p in points)],'top_z_range':[min(p['top_z'] for p in points),max(p['top_z'] for p in points)],'thickness_range':[min(thickness),max(thickness)],'numeric_cross_section_area_m2':crossarea,'integration_samples':401})
frame=[[60*math.cos(i*math.tau/64),cy+20*math.sin(i*math.tau/64)] for i in range(64)];contacts=[]
for sign in [-1,1]:
 d=D['owned']['B14.laser.yoke.'+str(sign)];patches=[]
 for f in d['triangles']:
  vs=[d['vertices'][i] for i in f]
  if all(abs(v[2]-93)<1e-5 for v in vs):
   poly=[p[:2] for p in vs]
   if signed(poly)<0:poly.reverse()
   patch=clip(poly,frame)
   if patch:patches.append(patch)
 contacts.append({'yoke':d['name'],'z_after_translation':87,'contact_patch_m2':sum(area(p) for p in patches),'polygons':patches})
out={'status':'unbuilt mathematical spec sections on actual source, not saved candidate verification','seat_sections':sections,'actual_l0_yoke_translated_to_proposed_frame_contact':contacts,'predicted_frame_x0_section_area':300,'predicted_polygon_bearing_contact_area':64/2*math.sin(math.tau/64)*(20**2-9**2),'tail_transition_centerline':{'start_y':-824,'start_top_z':top(0,-824),'inner_y':-810,'inner_top_z':75.3,'run_m':14,'rise_m':75.3-top(0,-824),'angle_deg':math.degrees(math.atan((75.3-top(0,-824))/14))},'limits':['401-sample section integration is approximate, actual post-build sections mandatory','no candidate created, no exact full collision proof','steep tail chamfer remains a visual risk; contour must pass same side view']}
(RUN/'data/seat_sections_v2.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items() if k!='actual_l0_yoke_translated_to_proposed_frame_contact'},indent=2));print('YOKE_CONTACTS',[(p['yoke'],p['contact_patch_m2']) for p in contacts]);assert all(p['contact_patch_m2']>100 for p in contacts)
