from deck_math import *
results=[]
for cy in [-780,-774,-770,-766]:
 for r in [48,56,58]:
  domain=[[r*math.cos(i*math.tau/64),cy+r*math.sin(i*math.tau/64)*math.cos(angle)] for i in range(64)]
  a=analyze('cy_'+str(cy)+'_radius_'+str(r),domain);a['center_y']=cy;a['center_deck_z']=height(0,cy)[0];a['radius']=r;results.append(a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def rotate(v,n,a):
 c,s=math.cos(a),math.sin(a);cross=[n[1]*v[2]-n[2]*v[1],n[2]*v[0]-n[0]*v[2],n[0]*v[1]-n[1]*v[0]]
 return [v[i]*c+cross[i]*s+n[i]*dot(n,v)*(1-c) for i in range(3)]
axis=[0,-math.sin(angle),math.cos(angle)];directions=[]
for yaw in [-25,-12.5,0,12.5,25]:
 for elev in [0,10,20]:
  v=rotate([0,-1,0],[1,0,0],math.radians(-elev));v=rotate(v,axis,math.radians(yaw));directions.append({'input_yaw':yaw,'input_elev':elev,'world_direction':v,'world_heading_deg':math.degrees(math.atan2(v[0],-v[1])),'world_elevation_deg':math.degrees(math.asin(v[2]))})
out={'queries':results,'tilted_axis_direction_effect':directions,'status':'comparison only; no model/axis approval','seconds':time.monotonic()-T}
(RUN/'data/footprint_comparison.json').write_text(json.dumps(out,indent=2));print(json.dumps(dict(out,queries=[{k:v for k,v in a.items() if k not in ['cells','domain']} for a in results]),indent=2))
