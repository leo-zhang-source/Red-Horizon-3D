import bpy,math,json,hashlib,shutil
from pathlib import Path
from mathutils import Vector,Matrix
B=Path(__file__).resolve().parents[1]
SRC=B.parent/'2026-09-08_0759_material_surface_refinement_v07/models/Red_Horizon_ARES07_Aircraft_v07.blend'
OUT=B/'models/Red_Horizon_ARES07_Aircraft_v08.blend'
bpy.ops.wm.open_mainfile(filepath=str(SRC));s=bpy.context.scene
original={o.name:o.matrix_world.copy() for o in bpy.data.objects}
orig_names=set(original);new=[];rig=[];matlog=[]
C=bpy.data.collections.new('Animation_Controls');s.collection.children.link(C)
M=bpy.data.collections['Machinery'];A=bpy.data.collections['Aircraft']
def attach(o,p):
 if isinstance(o,str):o=bpy.data.objects.get(o)
 if not o:return
 bpy.context.view_layer.update()
 w=o.matrix_world.copy();o.parent=p;o.matrix_world=w;bpy.context.view_layer.update()
def control(name,loc,parent=None,axis=None,kind='ROTATION',note=''):
 o=bpy.data.objects.new(name,None);C.objects.link(o);o.empty_display_type='ARROWS';o.empty_display_size=.22;o.location=loc;bpy.context.view_layer.update()
 if parent:attach(o,parent)
 o.rotation_mode='XYZ';o['motion_axis']=axis or 'ASSEMBLY';o['role']=note;o['rest_pose']='v08 saved rest; no animation keys'
 if axis:
  o.lock_rotation=tuple(kind!='ROTATION' or a!=axis for a in 'XYZ');o.lock_location=tuple(kind!='TRANSLATION' or a!=axis for a in 'XYZ');o.lock_scale=(True,True,True)
 rig.append(o.name);return o

def material_copy(src,name,metal,lo,hi,coat=0):
 m=bpy.data.materials[src].copy();m.name=name;nt=m.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 for key,val in [('Metallic',metal),('Coat Weight',coat),('Coat Roughness',.25)]:
  for l in list(p.inputs[key].links):nt.links.remove(l)
  p.inputs[key].default_value=val
 # Preserve existing roughness texture, remap its output into a controlled range.
 sock=p.inputs['Roughness'];old=sock.links[0].from_socket if sock.is_linked else None
 if old:
  r=nt.nodes.new('ShaderNodeMapRange');r.name='v08 restrained metal roughness';r.inputs['From Min'].default_value=0;r.inputs['From Max'].default_value=1;r.inputs['To Min'].default_value=max(.1,lo-.15);r.inputs['To Max'].default_value=hi-.08
  nt.links.new(old,r.inputs['Value']);nt.links.new(r.outputs['Result'],sock)
 else:sock.default_value=(lo+hi)/2
 matlog.append({'material':name,'source':src,'metallic':metal,'roughness_target':[lo,hi]});return m
paint=material_copy('Paint | safety ochre metal','Robot | enamel over industrial steel',.36,.33,.46,.20)
cast=material_copy('Aircraft | load-bearing gunmetal','Robot | cast bearing housings',.80,.27,.38)
steel=material_copy('Aircraft | worn machined rims','Robot | machined steel',.86,.23,.32)
piston=material_copy('Metal | exposed edges','Robot | hydraulic rod steel',.88,.18,.26)
rubber=bpy.data.materials['Aircraft | rubber seals and recesses']
# Apply isolated variants only to aircraft and mechanical arm, preserve shared building materials.
replace={}
for name,met,lo,hi,coat in [('Aircraft | main oxblood armor',.70,.35,.46,.14),('Aircraft | secondary burnt umber armor',.68,.38,.49,.10),('Aircraft | removable muted copper panels',.73,.32,.43,.10),('Aircraft | load-bearing gunmetal',.82,.27,.38,0),('Aircraft | worn machined rims',.87,.22,.32,0),('Aircraft | dark engine gunmetal',.80,.31,.42,0),('Metal | exposed edges',.85,.23,.34,0)]:
 replace[name]=material_copy(name,name+' — v08 aircraft',met,lo,hi,coat)
for o in list(A.objects):
 for slot in o.material_slots:
  if slot.material and slot.material.name in replace:slot.material=replace[slot.material.name]
for o in list(M.objects):
 if not o.name.startswith('Robot_'):continue
 for sl in o.material_slots:
  if sl.material:
   if sl.material.name=='Paint | safety ochre metal':sl.material=paint
   elif sl.material.name=='Metal | aged graphite':sl.material=cast
   elif sl.material.name=='Metal | exposed edges':sl.material=steel

def finish(o,name,mat,parent=None):
 o.name=name
 for c in list(o.users_collection):c.objects.unlink(o)
 M.objects.link(o);o.data.materials.clear();o.data.materials.append(mat)
 if o.type=='MESH':
  b=o.modifiers.new('Manufactured edge radius','BEVEL');b.width=.008;b.segments=2
 if parent:attach(o,parent)
 new.append(name);return o

def box(name,loc,size,mat,parent=None):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.scale=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);return finish(o,name,mat,parent)
def cyl(name,a,b,r,mat,parent=None,vertices=16):
 a,b=Vector(a),Vector(b);d=b-a
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=d.length,location=(a+b)/2);o=bpy.context.object;o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
 for f in o.data.polygons:f.use_smooth=len(f.vertices)==4
 return finish(o,name,mat,parent)
def beam(name,a,b,w,depth,mat,parent=None):
 a,b=Vector(a),Vector(b);o=box(name,(a+b)/2,(w,depth,(b-a).length),mat);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();bpy.context.view_layer.update()
 if parent:attach(o,parent)
 return o

def bolts(name,center,r,ydepth,parent,count=6):
 c=Vector(center)
 for k in range(count):
  v=c+Vector((r*math.cos(k*2*math.pi/count),0,r*math.sin(k*2*math.pi/count)))
  cyl(name+f'_{k+1:02}',v,v+Vector((0,ydepth,0)),.025,steel,parent,6)
root=control('CTRL_Robot_Root',(6.8,3.7,0),note='Whole maintenance robot assembly')
yaw=control('CTRL_Robot_01_BaseYaw',(6.8,3.7,.73),root,'Z')
attach('Robot_ServiceBase',root);attach('Robot_RotaryBase',yaw)
ps=[Vector(v) for v in [(6.8,3.7,1),(6.7,3.7,2.45),(5.2,3.5,3.6),(3.45,3.4,2.87),(2.78,3.55,2.55)]]
cs=[];prev=yaw
for i in range(4):
 c=control(f'CTRL_Robot_{i+2:02}_{["BasePitch","Shoulder","Elbow","Wrist"][i]}',ps[i],prev,'Y',note='Rigid FK joint; local Y hinge; separate stator and rotor')
 cs.append(c);attach(f'Robot_ArmSegment_{i}',c);attach(f'Robot_Pivot_{i}',c)
 r=.28 if i<2 else .18
 # Stationary outer gearbox on incoming link, moving bearing and link cheeks on outgoing link.
 cyl(f'Robot_Joint_{i}_GearCase',ps[i]+Vector((0,-.38,0)),ps[i]+Vector((0,-.235,0)),r*1.16,cast,prev)
 cyl(f'Robot_Joint_{i}_RotorCap',ps[i]+Vector((0,-.405,0)),ps[i]+Vector((0,-.38,0)),r*.70,steel,c)
 cyl(f'Robot_Joint_{i}_RearBearing',ps[i]+Vector((0,.235,0)),ps[i]+Vector((0,.285,0)),r*.87,steel,prev)
 bolts(f'Robot_Joint_{i}_CoverBolt',ps[i]+Vector((0,-.407,0)),r*.88,-.022,prev)
 for side in [-1,1]:
  # Each cheek joins the beam side to the pin housing. Fixed overlap is intentional bolt seating.
  a=ps[i]+Vector((0,side*.205,0));b=ps[i].lerp(ps[i+1],.24)+Vector((0,side*.205,0))
  beam(f'Robot_Link_{i}_Clevis_{side}',a,b,r*.98,.075,cast,c)
 # Smaller service lid on outer face of each link, backed by arm housing.
 a=ps[i].lerp(ps[i+1],.38)+Vector((0,-.185 if i<2 else -.135,0));b=ps[i].lerp(ps[i+1],.70)+Vector((0,-.185 if i<2 else -.135,0))
 beam(f'Robot_Link_{i}_ServiceLid',a,b,.15,.028,cast,c)
 prev=c
for i,n in enumerate(['Robot_HydraulicHose','Robot_HydraulicHose.001','Robot_HydraulicHose.002']):attach(n,cs[i])
# Base flange and floor anchors, no changed footprint.
cyl('Robot_Base_FixedFlange',(6.8,3.7,.50),(6.8,3.7,.55),.64,cast,root)
cyl('Robot_Base_SlewRing',(6.8,3.7,.86),(6.8,3.7,.925),.61,steel,yaw)
for x in [6.12,7.48]:
 for y in [2.98,4.42]:
  box(f'Robot_Base_AnchorSeat_{x}_{y}',(x,y,.515),(.18,.18,.03),cast,root)
  cyl(f'Robot_Base_AnchorBolt_{x}_{y}',(x,y,.53),(x,y,.57),.045,steel,root,6)
# External hydraulic drives: separate barrel and rod with native tracking constraints.
hyd=[]
def actuator(name,a,b,pa,pb):
 a,b=Vector(a),Vector(b);L=(b-a).length
 ca=control(name+'_BasePin',a,pa,note='Cylinder base anchor');cb=control(name+'_RodPin',b,pb,note='Cylinder rod anchor')
 aim_a=control(name+'_BarrelAim',a,ca);aim_b=control(name+'_RodAim',b,cb)
 for base,target in [(aim_a,cb),(aim_b,ca)]:
  con=base.constraints.new('DAMPED_TRACK');con.target=target;con.track_axis='TRACK_Z'
 bpy.context.view_layer.update()
 def localc(n,z0,z1,r,mat,par):
  o=cyl(n,(0,0,z0),(0,0,z1),r,mat);o.parent=par;o.matrix_parent_inverse=Matrix.Identity(4);o.location=(0,0,(z0+z1)/2);o.rotation_euler=(0,0,0);return o
 localc(name+'_Barrel',.05,L*.59,.088,cast,aim_a)
 localc(name+'_Gland',L*.54,L*.61,.10,steel,aim_a)
 localc(name+'_Rod',.04,L*.65,.037,piston,aim_b)
 for suffix,p,par in [('Base',a,pa),('Rod',b,pb)]:
  cyl(name+'_'+suffix+'Eye',p+Vector((0,-.075,0)),p+Vector((0,.075,0)),.092,cast,par)
  cyl(name+'_'+suffix+'Pin',p+Vector((0,-.09,0)),p+Vector((0,.09,0)),.04,steel,par)
  # stand-off to the original link, explaining the offset actuator plane.
  cyl(name+'_'+suffix+'StandOff',p+Vector((0,.055,0)),p+Vector((0,.50,0)),.065,cast,par)
 hyd.append((ca,cb,L))
actuator('Robot_ShoulderHydraulic',(6.75,3.10,1.63),(5.95,3.05,3.03),cs[0],cs[1])
actuator('Robot_ElbowHydraulic',(5.85,3.02,3.12),(4.65,2.99,3.35),cs[1],cs[2])
# wrist end flange and gripper slide provide attachment for formerly simple jaws.
tool=control('CTRL_Robot_06_ToolRoll',ps[4],cs[3],'X',note='Tool carriage; local X roll preparation')
box('Robot_Tool_SlideHousing',(2.79,3.55,2.56),(.17,.44,.20),cast,tool)
cyl('Robot_Tool_GuideRail',(2.755,3.30,2.57),(2.755,3.80,2.57),.028,steel,tool)
for k,n in enumerate(['Robot_ToolJaw','Robot_ToolJaw.001']):
 o=bpy.data.objects[n];c=control('CTRL_Robot_Jaw_'+str(k+1),o.location.copy(),tool,'Y','TRANSLATION','Independent jaw slide, matched Y motion')
 attach(o,c);box('Robot_Tool_JawCarriage_'+str(k),(2.77,3.42+k*.26,2.53),(.12,.10,.15),steel,c)
# Aircraft assembly and existing movable assemblies. Keep separate geometry, no merging.
ar=control('CTRL_Aircraft_Root',(0,0,0),note='Aircraft assembly; do not move during environment review')
for o in list(A.objects):
 if o.parent is None:attach(o,ar)
can=control('CTRL_Aircraft_Canopy_Hinge',(0,-.77,2.93),ar,'X',note='Aft canopy hinge; fixed rim stays on aircraft')
for n in ['Aircraft_CanopyGlass','Aircraft_CanopyCenterSpine','Aircraft_CanopyRearHoop','Aircraft_Canopy_SpineSeal','Aircraft_Canopy_AftSealFrame']:attach(n,can)
hatch=control('CTRL_Aircraft_DorsalHatch_Hinge',(-.705,1.55,2.925),ar,'Y')
for o in list(A.objects):
 if o.name=='Aircraft_DorsalAccessPlate' or o.name.startswith(('Aircraft_DorsalCoolingLouver','Aircraft_DorsalLouver_Curb')):attach(o,hatch)
for side in ['Nose','Port','Starboard']:
 prefix='Aircraft_'+side+'_';tr=bpy.data.objects[prefix+'GearTrunnion'];g=control('CTRL_Aircraft_'+side+'_GearHinge',tr.matrix_world.translation,ar,'X',note='Retraction pivot prepared; torque linkage IK is not solved')
 for o in list(A.objects):
  if o.name.startswith(prefix) and any(k in o.name[len(prefix):] for k in ['GearPiston','GearBrace','GearTrunnion','Tyre','Wheel','Torque','AxleFork']):attach(o,g)
 for suf in ['', '.001']:
  tyre=bpy.data.objects[prefix+'Tyre'+suf];spin=control('CTRL_Aircraft_'+side+'_WheelSpin'+suf,tyre.matrix_world.translation,g,'X')
  attach(tyre,spin);attach(prefix+'WheelHub'+suf,spin)
# Crane independent bridge/trolley/hoist; exact rest poses retained.
cr=control('CTRL_Crane_Root',(0,0,0));bridge=control('CTRL_Crane_BridgeTravel',(0,2.9,11.8),cr,'Y','TRANSLATION');trolley=control('CTRL_Crane_TrolleyTravel',(2.15,2.9,12.28),bridge,'X','TRANSLATION');hook=control('CTRL_Crane_Hoist',(2.15,2.9,5.2),trolley,'Z','TRANSLATION')
for o in list(bpy.data.objects):
 if o.name.startswith(('Crane_BridgeGirder','Crane_EndCarriage','Crane_LoadRating')):attach(o,bridge)
 if o.name in ['Crane_HoistTrolley','Crane_WinchDrum']:attach(o,trolley)
 if o.name in ['Crane_HookBlock','Crane_UnloadedHook']:attach(o,hook)
 if o.name.startswith('Crane_RunwayWheel'):
  c=control('CTRL_'+o.name+'_Spin',o.matrix_world.translation,bridge,'X');attach(o,c)
for n in ['Crane_LoadCable','Crane_LoadCable.001']:
 o=bpy.data.objects[n];vs=[o.matrix_world@v.co for v in o.data.vertices];a=Vector((o.matrix_world.translation.x,2.9,max(v.z for v in vs)));b=Vector((a.x,a.y,min(v.z for v in vs)))
 upper=control('CTRL_'+n+'_Upper',a,trolley);lower=control('CTRL_'+n+'_Lower',b,hook)
 # Existing mesh retained; relocate its local origin to top so native stretch follows both anchors.
 mw=o.matrix_world.copy();world=[mw@v.co for v in o.data.vertices];o.parent=None;o.matrix_world=Matrix.Translation(a)
 for v,w in zip(o.data.vertices,world):v.co=w-a
 attach(o,upper);tr=o.constraints.new('DAMPED_TRACK');tr.target=lower;tr.track_axis='TRACK_NEGATIVE_Z'
 f=o.driver_add('scale',2);d=f.driver;v=d.variables.new();v.name='span';v.type='LOC_DIFF';v.targets[0].id=upper;v.targets[1].id=lower;d.expression=f'span/{(a-b).length:.9f}'
winch=bpy.data.objects['Crane_WinchDrum'];wc=control('CTRL_Crane_WinchSpin',winch.matrix_world.translation,trolley,'X');attach(winch,wc)
# Door stages separated but safety locked; not offered as an unsafe downward controller.
dr=control('CTRL_Door_FailOpen_Root',(0,-29,0),note='Fail-open locked assembly; clearance must remain 13 x 7 m')
for i in range(1,7):
 ns=[o for o in list(M.objects) if o.name.startswith(f'Door_Telescopic_{i:02}_')]
 if not ns:continue
 c=control(f'CTRL_Door_Stage_{i:02}_LOCKED',(0,-29,0),dr,note='Safety pawls engaged: locked rest stage. Repair/release required before animation.')
 c.lock_location=(True,True,True);c.lock_rotation=(True,True,True);c.lock_scale=(True,True,True)
 for o in ns:
  if 'EndRoller' in o.name:
   r=control('CTRL_'+o.name+'_Spin',o.matrix_world.translation,c,'X');attach(o,r)
  else:attach(o,c)
# Existing cart wheels prepared independently; fixed supports remain as before.
for o in list(bpy.data.objects):
 if o.name.startswith('MaintenancePlatform_Caster'):
  c=control('CTRL_'+o.name+'_Spin',o.matrix_world.translation,None,'X');attach(o,c)
leaf=bpy.data.objects.get('Rear_PersonnelDoor')
if leaf:
 c=control('CTRL_Rear_PersonnelDoor_Hinge',(7.35,29.89,0),None,'Z');attach(leaf,c)
 for n in ['Rear_PersonnelDoor_Inset']:attach(n,c)
# Rest-position verification, then small FK functionality tests and restore.
bpy.context.view_layer.update()
def err(a,b):return max(abs(a[i][j]-b[i][j]) for i in range(4) for j in range(4))
# Crane cable origins deliberately relocated without changing their world geometry.
errors={n:err(bpy.data.objects[n].matrix_world,w) for n,w in original.items() if n not in ['Crane_LoadCable','Crane_LoadCable.001'] and err(bpy.data.objects[n].matrix_world,w)>2e-4}
assert not errors,errors
proof=[]
for c,axis,amount,child in [(cs[1],1,.12,'Robot_ArmSegment_2'),(yaw,2,.10,'Robot_ToolJaw'),(can,0,.10,'Aircraft_CanopyGlass'),(hatch,1,.10,'Aircraft_DorsalAccessPlate')]:
 o=bpy.data.objects[child];before=o.matrix_world.copy();rest=c.rotation_euler.copy();c.rotation_euler[axis]+=amount;bpy.context.view_layer.update();delta=err(o.matrix_world,before);assert delta>.001;c.rotation_euler=rest;bpy.context.view_layer.update();assert err(o.matrix_world,before)<2e-4;proof.append({'controller':c.name,'test_radians':amount,'child_followed':delta,'rest_restored':True})
# Physical rest clearance based on evaluated door geometry.
dg=bpy.context.evaluated_depsgraph_get();door_min=999;hits=[]
for o in bpy.data.objects:
 if not o.name.startswith('Door_') or o.type not in ['MESH','CURVE']:continue
 e=o.evaluated_get(dg);vs=[e.matrix_world@Vector(v) for v in e.bound_box];lo=[min(v[k] for v in vs) for k in range(3)];hi=[max(v[k] for v in vs) for k in range(3)]
 if o.name.startswith('Door_Telescopic_'):door_min=min(door_min,lo[2])
 if all(hi[k]>[-6.5,-32,0][k]+.001 and lo[k]<[6.5,-20,7][k]-.001 for k in range(3)):hits.append(o.name)
assert door_min>7.2,(door_min,hits)
# Store rig manifest and report data. No keyframes or animations are baked.
manifest={'source':str(SRC),'source_sha256':hashlib.sha256(SRC.read_bytes()).hexdigest(),'output':str(OUT),'new_detail_objects':new,'controls':[{'name':n,'parent':bpy.data.objects[n].parent.name if bpy.data.objects[n].parent else None,'axis':bpy.data.objects[n]['motion_axis'],'note':bpy.data.objects[n]['role']} for n in rig],'materials':matlog,'rest_matrix_errors':errors,'fk_tests':proof,'door_panel_min_z':door_min,'door_aabb_clearance_hits':hits,'original_objects':len(original),'final_objects':len(bpy.data.objects)}
(B/'data/build_manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False))
# Preserve original active camera; controls visible in viewport only.
for o in C.objects:o.hide_render=True
bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=None
s['v08_animation_notes']='Rigid FK preparation: robot Y joints, base Z yaw, sliding jaws; hydraulic tracks live. Aircraft gear retraction and flexible hoses need future IK/deformation. Door stages locked fail-open.'
s.render.engine='CYCLES';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT));print('BUILD_V08_COMPLETE',len(new),'new detail meshes',len(rig),'controls','door_min',door_min,'clearance',hits)
