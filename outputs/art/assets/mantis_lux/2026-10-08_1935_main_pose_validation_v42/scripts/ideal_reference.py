"""Binary64 ideal reference; no bpy/mathutils or actual posed-matrix dependency."""
import math
YAW_PIVOT=(0.0,-789.0,84.5)
PITCH_PIVOT=(0.0,-752.0,116.0)
def transform(v,yaw,pitch,group):
 x,y,z=v
 if group=='fixed':return [x,y,z]
 if group=='pitch':
  a=math.radians(-pitch);c,s=math.cos(a),math.sin(a)
  dy,dz=y-PITCH_PIVOT[1],z-PITCH_PIVOT[2]
  y=PITCH_PIVOT[1]+c*dy-s*dz;z=PITCH_PIVOT[2]+s*dy+c*dz
 a=math.radians(yaw);c,s=math.cos(a),math.sin(a)
 dx,dy=x-YAW_PIVOT[0],y-YAW_PIVOT[1]
 return [YAW_PIVOT[0]+c*dx-s*dy,YAW_PIVOT[1]+s*dx+c*dy,z]
def apply(m,v):return [sum(float(m[i][j])*float(v[j]) for j in range(3))+float(m[i][3]) for i in range(3)]
def difference(a,b):return [x-y for x,y in zip(a,b)]
def metric(vectors):
 coordinate=0.;distance=0.;vi=0;axis=0;signed=0.;distance_vi=0
 for k,v in enumerate(vectors):
  for j,x in enumerate(v):
   if abs(x)>coordinate:coordinate=abs(x);vi=k;axis=j;signed=x
  dist=math.sqrt(sum(x*x for x in v))
  if dist>distance:distance=dist;distance_vi=k
 return {'max_coordinate_m':coordinate,'max_distance_m':distance,'coordinate_vertex':vi,'coordinate_axis':axis,'coordinate_signed_m':signed,'distance_vertex':distance_vi}
