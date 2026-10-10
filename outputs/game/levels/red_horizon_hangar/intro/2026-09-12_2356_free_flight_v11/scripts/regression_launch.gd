extends SceneTree
var checks:=0
var failures:Array[String]=[]
func check(ok:bool,label:String):
 checks+=1
 if not ok:failures.append(label);push_error(label)
func _initialize():call_deferred("run")
func settle(n=2):
 for i in n:await physics_frame
func xyz(v:Vector3):return [v.x,v.y,v.z]
func run():
 var hub=load("res://场景/机库开场3D/hangar_intro_3d.tscn").instantiate();root.add_child(hub);current_scene=hub
 await settle(20)
 hub.intro_finished.connect(func():hub.flight.set_physics_process(false))
 check(not hub.launch.active,"launch inactive on foot")
 hub._on_boarding_requested();await settle(3);hub.preflight.finish_safely();await settle(3)
 var launch=hub.launch
 check(launch.active and hub.state==hub.State.LAUNCH_ASSIST,"preparation automatically arms launch")
 if not failures.is_empty():current_scene=null;hub.free();quit(2);return
 launch.set_physics_process(false)
 var initial=launch.body.global_transform
 var parts={}
 for mesh in hub.aircraft_root.find_children("*","MeshInstance3D",true,false):parts[mesh]=mesh.transform
 var service=[]
 for group in ['ChargingCable_Root','WheelChocks_Root','Maintenance_Root']:
  var node=hub.get_node('Model').find_child(group,true,false);service.append([node,node.global_transform])
 for i in 60:launch.step(1.0/60.0,0);await physics_frame
 check(launch.body.global_transform==initial,"no movement without throttle")
 var rows=[];var overlaps=[];var sweeps=[];var previous:Vector3=hub.camera.global_position
 var q=PhysicsShapeQueryParameters3D.new();var sphere=SphereShape3D.new();sphere.radius=.25;q.shape=sphere;q.collision_mask=17
 var pause_tested=false
 for i in 1800:
  launch.step(1.0/60.0,1)
  await physics_frame
  var pos:Vector3=launch.body.global_position;var cam:Vector3=hub.camera.global_position
  q.transform.origin=cam;q.motion=Vector3.ZERO
  var hits=hub.get_world_3d().direct_space_state.intersect_shape(q)
  if not hits.is_empty():overlaps.append({'i':i,'body':str(hits[0].collider.get_path()),'cam':xyz(cam)})
  q.transform.origin=previous;q.motion=cam-previous
  if hub.get_world_3d().direct_space_state.cast_motion(q)[0]<1:sweeps.append(i)
  previous=cam
  rows.append({'i':i,'position':xyz(pos),'camera':xyz(cam),'speed':launch.speed,'blocked':launch.blocked,'spring_length':hub.chase_arm.get_hit_length(),'exit_seen':launch.exit_seen})
  if not pause_tested and launch.progress>10:
   var before=launch.progress
   for j in 150:launch.step(1.0/60.0,0);await physics_frame
   check(launch.speed==0 and launch.progress>before,"release throttle brakes to rest")
   var stopped=launch.body.global_transform
   for j in 30:launch.step(1.0/60.0,0);await physics_frame
   check(launch.body.global_transform==stopped,"released throttle stays stopped")
   previous=hub.camera.global_position;pause_tested=true
  if launch.blocked or launch.cleared:break
 check(launch.block_count==0,"compound aircraft sweep clears full path")
 check(launch.cleared and hub.state==hub.State.FREE_FLIGHT,"whole aircraft and camera end outside hangar")
 check(launch.exit_seen,"real exit trigger observed aircraft")
 check(overlaps.is_empty() and sweeps.is_empty(),"camera body and swept path clear all environment")
 check(absf(launch.body.position.x)<.0001 and launch.body.rotation.is_zero_approx(),"aircraft position X and orientation stay locked")
 for mesh in parts:check(mesh.transform==parts[mesh],"aircraft part follows unchanged: "+str(mesh.name))
 for item in service:check(item[0].global_transform==item[1],"service equipment stays in hangar")
 check(hub.aircraft_root.get_parent()==launch.body,"all aircraft attached to flight body")
 check(hub.aircraft_root.get_node('GroundCollision').collision_layer==0,"old aircraft collider disabled")
 var base=OS.get_cmdline_user_args()[0]
 FileAccess.open(base+'/launch_validation.json',FileAccess.WRITE).store_string(JSON.stringify({'checks':checks,'failures':failures,'block_count':launch.block_count,'last_obstacle':launch.last_obstacle,'camera_overlaps':overlaps,'camera_sweeps':sweeps,'frames':rows},'  '))
 print('LAUNCH_CHECKS ',checks,' failures=',failures,' obstacle=',launch.last_obstacle)
 current_scene=null;hub.free();await settle();quit(0 if failures.is_empty() else 1)
