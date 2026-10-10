from pathlib import Path
import json,math
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
D=json.loads((RUN/'data/deck_domains.json').read_text());theta=math.radians(D['slope_angle_deg']);tilted=[0,-math.sin(theta),math.cos(theta)]
dot=lambda a,b:sum(x*y for x,y in zip(a,b));cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def rotate(v,n,a):
 c,s=math.cos(a),math.sin(a);w=cross(n,v)
 return [v[i]*c+w[i]*s+n[i]*dot(n,v)*(1-c) for i in range(3)]
def orientation(yaw,pitch,n):
 r=[rotate(rotate(v,[1,0,0],math.radians(-pitch)),n,math.radians(yaw)) for v in [[1,0,0],[0,-1,0],[0,0,1]]];right,fwd,up=r
 h=math.atan2(fwd[0],-fwd[1]);e=math.asin(max(-1,min(1,fwd[2])));hr=[math.cos(h),math.sin(h),0];hu=cross(fwd,hr);roll=math.atan2(dot(right,hu),dot(right,hr))
 return {'heading':math.degrees(h),'elevation':math.degrees(e),'roll':math.degrees(roll),'forward':fwd,'right':right,'up':up}
rows=[];inverse=[]
for y in [-25,-12.5,0,12.5,25]:
 for p in [0,5,10,15,20]:
  base=orientation(y,p,[0,0,1]);new=orientation(y,p,tilted);rows.append({'joint_yaw':y,'joint_pitch':p,'world_vertical_axis':base,'slope_axis':new,'delta_degrees':{k:new[k]-base[k] for k in ['heading','elevation','roll']}})
  h,e=map(math.radians,[y,p]);v=[math.sin(h)*math.cos(e),-math.cos(h)*math.cos(e),math.sin(e)];ip=math.asin(max(-1,min(1,dot(tilted,v))))-theta;u=rotate([0,-1,0],[1,0,0],-ip);iy=math.atan2(dot(tilted,cross(u,v)),dot(u,v)-dot(tilted,u)*dot(tilted,v));ip,iy=map(math.degrees,[ip,iy]);o=orientation(iy,ip,tilted)
  inverse.append({'target_world_heading':y,'target_world_elevation':p,'required_joint_yaw':iy,'required_joint_pitch':ip,'within_original_limits':abs(iy)<=25+1e-8 and -1e-8<=ip<=20+1e-8,'result_world':o,'direction_residual':max(abs(a-b) for a,b in zip(v,o['forward']))})
summary={'tilt_deg':math.degrees(theta),'world_ranges':{k:[min(r['slope_axis'][k] for r in rows),max(r['slope_axis'][k] for r in rows)] for k in ['heading','elevation','roll']},'delta_ranges':{k:[min(r['delta_degrees'][k] for r in rows),max(r['delta_degrees'][k] for r in rows)] for k in ['heading','elevation','roll']},'inverse_joint_yaw_range':[min(r['required_joint_yaw'] for r in inverse),max(r['required_joint_yaw'] for r in inverse)],'inverse_joint_pitch_range':[min(r['required_joint_pitch'] for r in inverse),max(r['required_joint_pitch'] for r in inverse)],'inverse_violations':sum(not r['within_original_limits'] for r in inverse),'max_direction_residual':max(r['direction_residual'] for r in inverse)}
out={'summary':summary,'forward_grid_25':rows,'inverse_world_target_grid_25':inverse,'conventions':'Forward neutral world-Y; right+X; up+Z. R=rotation_about_yaw_axis(q)*rotation_worldX(-pitch). Roll from horizontal right to actual right around forward. Original two physical joint ranges yaw+-25,pitch0..20.','disposition':'Tilted yaw changes actual action semantics. Numeric proposal not approved. No geometry/model operation.'}
(RUN/'data/axis_semantics.json').write_text(json.dumps(out,indent=2));print(json.dumps(summary,indent=2));assert summary['max_direction_residual']<1e-8
