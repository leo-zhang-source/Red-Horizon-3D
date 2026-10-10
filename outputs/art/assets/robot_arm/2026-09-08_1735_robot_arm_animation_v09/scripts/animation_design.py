from rig_runtime import *
NAMES={'Robot_Deploy_OneShot':72,'Robot_Work_Loop':96,'Robot_Retract_OneShot':72,'Robot_Maintenance_Full_OneShot':288}
def ease(t):return t*t*(3-2*t)
def interp_keys(f,keys):
 if f<=keys[0][0]:return keys[0][1]
 for (fa,a),(fb,b) in zip(keys,keys[1:]):
  if f<=fb:
   t=ease((f-fa)/(fb-fa));return [x*(1-t)+y*t for x,y in zip(a,b)]
 return keys[-1][1]
def pose(name,f):
 if name=='Robot_Deploy_OneShot':return interp_keys(f,[(1,FOLD+[0,0,0]),(7,FOLD+[0,0,0]),(32,[30,-12,-18,-40,0,0,0]),(56,[6,-2,-4,-10,0,0,0]),(72,WORK+[0,0,0])])
 if name=='Robot_Retract_OneShot':return interp_keys(f,[(1,WORK+[0,0,0]),(12,[3.75,0,0,0,0,0,0]),(30,[8,-2,-4,-25,0,0,0]),(50,[24,-10,-18,-60,0,0,0]),(72,FOLD+[0,0,0])])
 if name=='Robot_Work_Loop':return interp_keys(f,[(1,WORK+[0,0,0]),(13,[1.75,0,4,6,.6,5,.006]),(25,WORK+[0,0,0]),(49,[1.75,0,4,6,-.6,-5,.006]),(73,WORK+[0,0,0]),(85,[1.75,0,1.5,2,0,2,.002]),(96,WORK+[0,0,0])])
 if f<=24:return FOLD+[0,0,0]
 if f<=96:return pose('Robot_Deploy_OneShot',f-24)
 if f<=192:return pose('Robot_Work_Loop',f-96)
 if f<=264:return pose('Robot_Retract_OneShot',f-192)
 return FOLD+[0,0,0]
def apply_design(name,f):
 a=pose(name,f);set_source(a[:4],yaw=a[4],roll=a[5],jaw=a[6]);return a
