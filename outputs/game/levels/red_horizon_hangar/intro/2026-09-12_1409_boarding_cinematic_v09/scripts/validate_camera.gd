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
 var player=hub.ground_player
 player.position=Vector3(-5.99,1.67,-1.0)
 player.camera.look_at(player.camera.global_position+Vector3.RIGHT,Vector3.UP)
 await settle(20)
 var start=player.camera.global_transform
 var ready_count=[0];hub.preflight_ready.connect(func():ready_count[0]+=1)
 var key=InputEventKey.new();key.physical_keycode=KEY_E;key.pressed=true;hub._unhandled_input(key)
 check(hub.boarding_count==1,"level E boards once")
 check(hub.camera.global_transform.is_equal_approx(start),"camera begins at exact live walking pose")
 check(not player.input_enabled and player.collision_layer==0,"walker disabled immediately")
 await settle(3)
 check(hub.preflight.active,"preparation starts automatically without P")
 hub._unhandled_input(key)
 if not failures.is_empty():
  current_scene=null;hub.free();quit(2);return
 var p=hub.preflight;p.set_process(false)
 var rows=[];var overlaps=[];var sweeps=[];var max_step:=0.0
 var prior=hub.camera.global_position
 var sphere=SphereShape3D.new();sphere.radius=.25
 var q=PhysicsShapeQueryParameters3D.new();q.shape=sphere;q.collision_mask=19
 for i in 409:
  var t=float(i)/60.0
  p.elapsed=t;p._apply(t);hub._on_preflight_progress(t)
  await physics_frame
  var at:Vector3=hub.camera.global_position
  q.transform.origin=at;q.motion=Vector3.ZERO
  var hits=hub.get_world_3d().direct_space_state.intersect_shape(q)
  if not hits.is_empty():overlaps.append({"time":t,"collider":str(hits[0].collider.get_path())})
  q.transform.origin=prior;q.motion=at-prior
  if hub.get_world_3d().direct_space_state.cast_motion(q)[0]<1.0:sweeps.append(t)
  max_step=maxf(max_step,at.distance_to(prior));prior=at
  rows.append({"t":t,"position":xyz(at),"fov":hub.camera.fov,"state":hub.state})
 p.finish_safely()
 check(overlaps.is_empty(),"camera sphere never overlaps aircraft or environment")
 check(sweeps.is_empty(),"camera swept segments stay clear")
 check(hub.boarding_camera.collision_clamps==0,"default cinematic needs no collision clamping")
 check(max_step<.2,"60Hz camera movement remains continuous")
 check(hub.state==hub.State.PREFLIGHT_READY and ready_count[0]==1,"one parked-ready signal after completion")
 check(hub.boarding_count==1 and not hub.start_preflight(),"repeated E and preparation rejected")
 check(hub.camera.get_parent() is SpringArm3D and hub.boarding_camera.handed_over,"smooth handover to SpringArm")
 check(hub.aircraft_root.transform==p.aircraft_start,"aircraft remains parked")
 check(hub.camera.global_position.distance_to(Vector3(0,6.2,-10))<.02,"final chase position preserved")
 var base=OS.get_cmdline_user_args()[0]
 FileAccess.open(base+"/camera_validation.json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"failures":failures,"overlaps":overlaps,"sweeps":sweeps,"max_step":max_step,"clamps":hub.boarding_camera.collision_clamps,"samples":rows},"  "))
 current_scene=null;hub.free();await settle();print("CAMERA_CHECKS ",checks," ",failures);quit(0 if failures.is_empty() else 1)
