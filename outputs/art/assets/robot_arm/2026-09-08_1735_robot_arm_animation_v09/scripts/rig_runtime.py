import bpy,math,json
from mathutils import Vector,Matrix
from pathlib import Path
B=Path(__file__).resolve().parents[1]
FOLD=[40,-20,-30,-70];WORK=[1.75,0,0,0]
CHAIN=['CTRL_Robot_02_BasePitch','CTRL_Robot_03_Shoulder','CTRL_Robot_04_Elbow','CTRL_Robot_05_Wrist']
def set_source(a,yaw=0,roll=0,jaw=0):
 for n,v in zip(CHAIN,a):bpy.data.objects[n].rotation_euler.y=math.radians(v)
 bpy.data.objects['CTRL_Robot_01_BaseYaw'].rotation_euler.z=math.radians(yaw)
 bpy.data.objects['CTRL_Robot_06_ToolRoll'].rotation_euler.x=math.radians(roll)
 for i in [1,2]:
  o=bpy.data.objects[f'CTRL_Robot_Jaw_{i}']
  if 'v09_base_y' not in o:o['v09_base_y']=o.location.y
  o.location.y=o['v09_base_y']+jaw*(-1 if i==1 else 1)
 bpy.context.view_layer.update()
def hose_path(i,t):
 pa=bpy.data.objects[CHAIN[i]].matrix_world;pb=bpy.data.objects[CHAIN[i+1]].matrix_world
 a=pa@Vector((0,.28,0));b=pb@Vector((0,.28,0));out=pa.to_3x3()@Vector((0,1,0));za=pa.to_3x3()@Vector((0,0,1));zb=pb.to_3x3()@Vector((0,0,1));bow=.40+.04*(1-za.dot(zb))
 p=[a,a+(b-a)/3+out*bow+za*.06,b-(b-a)/3+out*bow+zb*.06,b]
 v=(1-t)**3*p[0]+3*(1-t)**2*t*p[1]+3*(1-t)*t*t*p[2]+t**3*p[3]
 tangent=3*(1-t)**2*(p[1]-p[0])+6*(1-t)*t*(p[2]-p[1])+3*t*t*(p[3]-p[2]);y=tangent.normalized();x=y.cross(out).normalized();z=x.cross(y).normalized();m=Matrix(((x.x,y.x,z.x,v.x),(x.y,y.y,z.y,v.y),(x.z,y.z,z.z,v.z),(0,0,0,1)))
 return m

def desired_matrices(rig):
 mats={};dg=bpy.context.evaluated_depsgraph_get()
 for b in rig.data.bones:
  if b.name=='Root':mats[b.name]=Matrix.Identity(4)
  elif b.name=='SOCKET_FX_EngineContact':mats[b.name]=mats['ToolRoll']@Matrix.Translation(Vector(rig['socket_tool_local']))
  elif b.name.startswith('HOSE_'):
   _,i,k=b.name.split('_');mats[b.name]=hose_path(int(i),int(k)/5)
  else:mats[b.name]=bpy.data.objects[b['source_controller']].evaluated_get(dg).matrix_world.copy()
 return mats

def sync_rig(rig):
 mats=desired_matrices(rig)
 for n,m in mats.items():
  b=rig.data.bones[n];rig.pose.bones[n].matrix_basis=b.matrix_local.inverted()@m if b.parent is None else b.matrix_local.inverted()@b.parent.matrix_local@mats[b.parent.name].inverted()@m
 bpy.context.view_layer.update();return mats

def attachment_metrics(rig):
 dg=bpy.context.evaluated_depsgraph_get();hose=[]
 for i in range(3):
  o=bpy.data.objects[f'EXP_Robot_HydraulicHose_{i}'];e=o.evaluated_get(dg);m=e.to_mesh();centers=[sum((e.matrix_world@m.vertices[k].co for k in range(start,start+12)),Vector())/12 for start in [0,40*12]];errors=[(center-hose_path(i,t).translation).length for center,t in zip(centers,[0,1])];hose.append({'hose':i,'endpoint_error_m':errors});e.to_mesh_clear()
 hyd=[]
 for k in ['Shoulder','Elbow']:
  a=bpy.data.objects[f'Robot_{k}Hydraulic_BasePin'].matrix_world.translation;b=bpy.data.objects[f'Robot_{k}Hydraulic_RodPin'].matrix_world.translation;d=(b-a).length;l0=rig[f'hydraulic_{k}_length'];direction=rig.pose.bones[f'HYD_{k}_Barrel'].matrix.to_3x3()@Vector((0,0,1));err=(direction.normalized()-(b-a).normalized()).length
  hyd.append({'name':k,'endpoint_distance':d,'overlap_m':1.24*l0-d,'closed_end_clearance_m':d-.65*l0-.05,'aim_direction_error':err})
 return {'hoses':hose,'hydraulics':hyd}
