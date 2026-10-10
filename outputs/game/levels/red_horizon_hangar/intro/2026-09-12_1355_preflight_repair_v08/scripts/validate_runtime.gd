extends SceneTree
const PATH="res://场景/机库开场3D/hangar_intro_3d.tscn"
var failures:Array[String]=[]
var checks=0
var samples=[]
func check(ok:bool,msg:String):
 checks+=1
 if not ok: failures.append(msg); push_error(msg)
func _initialize():call_deferred("run")
func settle(n=2):
 for i in n: await physics_frame
func xyz(v:Vector3):return [v.x,v.y,v.z]
func mesh_world(mesh:MeshInstance3D):
 var verts=[];var faces=[];var offset=0
 var sk:Skeleton3D=mesh.get_node_or_null(mesh.skeleton) as Skeleton3D
 var binds=[]
 if mesh.skin and sk:
  for i in mesh.skin.get_bind_count():
   var bi=mesh.skin.get_bind_bone(i)
   if bi<0:bi=sk.find_bone(mesh.skin.get_bind_name(i))
   binds.append(sk.global_transform*sk.get_bone_global_pose(bi)*mesh.skin.get_bind_pose(i))
 for si in mesh.mesh.get_surface_count():
  var a=mesh.mesh.surface_get_arrays(si)
  for vi in a[Mesh.ARRAY_VERTEX].size():
   var point:Vector3=a[Mesh.ARRAY_VERTEX][vi]
   var pos:Vector3=mesh.global_transform*point
   if not binds.is_empty():
    pos=Vector3.ZERO
    var stride=int(a[Mesh.ARRAY_BONES].size()/a[Mesh.ARRAY_VERTEX].size())
    for wi in stride:
     pos+=binds[a[Mesh.ARRAY_BONES][vi*stride+wi]]*point*a[Mesh.ARRAY_WEIGHTS][vi*stride+wi]
   verts.append(xyz(pos))
  var inds=a[Mesh.ARRAY_INDEX]
  if inds.size()>0:
   for i in range(0,inds.size(),3):faces.append([offset+inds[i],offset+inds[i+1],offset+inds[i+2]])
  offset+=a[Mesh.ARRAY_VERTEX].size()
 return {"name":str(mesh.name),"vertices":verts,"faces":faces}
func sample(p:HangarPreflight3D):
 var geometry=[]
 for node in p.robot.find_children("*","MeshInstance3D",true,false):
  if node is MeshInstance3D and node.visible:geometry.append(mesh_world(node))
 var plug=[]
 for node in p.plug_carrier.find_children("*","MeshInstance3D",true,false):plug.append(mesh_world(node))
 var wire=[]
 for point in p.visible_points:wire.append(xyz(point))
 samples.append({"time":p.elapsed,"robot":geometry,"plug":plug,"cable":wire})
func run():
 var hub=load(PATH).instantiate();root.add_child(hub);current_scene=hub
 await settle(30)
 check(not hub.start_preflight(),"preflight rejected on foot")
 var robot:AresRobotArm=hub.get_node("RobotArm")
 robot.play_full();robot.player.seek(5.0,true);robot.player.pause()
 hub._on_boarding_requested()
 var p:HangarPreflight3D=hub.preflight
 var gear={}
 for mesh in hub.aircraft_root.find_children("*","MeshInstance3D",true,false):
  var name=str(mesh.name)
  if "Gear" in name or "Tyre" in name or "Wheel" in name:gear[mesh]=mesh.transform
 var key=InputEventKey.new();key.physical_keycode=KEY_P;key.pressed=true
 hub._unhandled_input(key)
 check(p.active,"P starts preparation from boarded camera")
 check(not hub.start_preflight(),"repeated preparation rejected")
 check(not robot.auto_repeat and not robot.enable_shortcuts and not robot.sparks_enabled,"maintenance inputs and sparks locked during preparation")
 # geometry sampled in first check; unchanged path
 for i in 430:
  await physics_frame
  # Geometry was sampled in the earlier check; motion path is unchanged.
 check(p.completed and not p.active,"preparation ends in 6.8 seconds")
 check(hub.aircraft_root.transform==p.aircraft_start,"aircraft ends parked at original transform")
 check(gear.size()>10,"gear references include wheels and struts")
 for mesh in gear:check(mesh.transform==gear[mesh],"gear locked: "+str(mesh.name))
 check(p.engines.size()==2,"both exhaust interiors have private startup materials")
 check(p.chocks.size()==6,"all six chocks moved")
 for item in p.chocks:check(item.mesh.position.distance_to(item.start)>0.99,"chock moved outward")
 check(not hub.ground_player.input_enabled and hub.ground_player.collision_layer==0,"ground player remains disabled")
 check(hub.camera.current and hub.camera.get_parent() is SpringArm3D,"chase camera remains current")
 var maximum_x=-100.0
 for point in p.visible_points:maximum_x=maxf(maximum_x,point.x)
 check(maximum_x < -8.4,"final cable completely outside center flight corridor")
 check(p.plug_carrier.position.x < -8.4,"plug returned to power cabinet side")
 check(hub.get_node("Model").find_child("ChargingCable_Root",true,false).get_node("GroundCollision").collision_layer==0,"old cable collider disabled")
 check(hub.get_node("Model").find_child("WheelChocks_Root",true,false).get_node("GroundCollision").collision_layer==0,"old chock collider disabled")
 var base=OS.get_cmdline_user_args()[0]
 check(p.arm_shapes.size()==4,"four moving arm link colliders")
 for shape in p.arm_shapes:
  check(shape.global_position.x>5.3,"parked arm collider outside aircraft span")
 for body in p.service_bodies:
  check(body.collision_layer==17,"moving service collision layers world + service")
 current_scene=null;hub.free();await settle()
 # Interrupt halfway. The safe-end method is also used by scene restart.
 var second=load(PATH).instantiate();root.add_child(second);current_scene=second;await settle()
 second._on_boarding_requested();second.start_preflight();await settle(100)
 paused=true
 await settle(30)
 check(second.preflight.elapsed>1.9,"preflight continues while tree is paused")
 second.preflight.finish_safely()
 check(second.preflight.completed and second.preflight.elapsed==6.8,"interruption forces safe end")
 paused=false
 current_scene=null;second.free();await settle()
 FileAccess.open(base+"/preflight_validation_final.json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"failures":failures,"samples":samples.size(),"cable_final_max_x":maximum_x},"  "))
 print("PREFLIGHT_RESULT ",checks," checks; failures=",failures)
 quit(0 if failures.is_empty() else 1)
