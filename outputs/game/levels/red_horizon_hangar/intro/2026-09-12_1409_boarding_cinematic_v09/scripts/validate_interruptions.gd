extends SceneTree
var failures:Array[String]=[]
var checks:=0
func check(ok:bool,label:String):
 checks+=1
 if not ok:failures.append(label);push_error(label)
func _initialize():call_deferred("run")
func settle(n=2):
 for i in n:await physics_frame
func make_hub():
 var hub=load("res://场景/机库开场3D/hangar_intro_3d.tscn").instantiate();root.add_child(hub);current_scene=hub
 return hub
func board(hub):
 hub.ground_player.position=Vector3(-5.99,1.67,-1.0)
 hub.ground_player.camera.look_at(hub.ground_player.camera.global_position+Vector3.RIGHT,Vector3.UP)
 await settle(20)
 var e=InputEventKey.new();e.physical_keycode=KEY_E;e.pressed=true;hub._unhandled_input(e)
 await settle(3)
func run():
 var hub=make_hub();await settle(20);await board(hub)
 var ready=[0];hub.preflight_ready.connect(func():ready[0]+=1)
 paused=true;await settle(425)
 check(hub.preflight.completed and hub.state==hub.State.PREFLIGHT_READY,"pause cannot stall automatic preparation")
 check(hub.boarding_camera.handed_over and hub.camera.get_parent() is SpringArm3D,"camera completes while paused")
 check(ready[0]==1,"paused completion emits ready once")
 check(not hub.ground_player.input_enabled,"paused completion keeps walker disabled")
 paused=false;current_scene=null;hub.free();await settle()
 for frames in [10,130]:
  hub=make_hub();await settle(20);await board(hub);await settle(frames)
  var signals=[0];hub.preflight_ready.connect(func():signals[0]+=1)
  var r=InputEventKey.new();r.physical_keycode=KEY_R;r.pressed=true;hub._unhandled_input(r)
  check(hub.preflight.completed and hub.boarding_camera.handed_over,"R finishes service and camera safely before reload")
  check(signals[0]==1,"R emits one safe-ready signal")
  await settle(25)
  var fresh=current_scene
  check(fresh!=null and fresh.boarding_count==0 and fresh.state==fresh.State.ON_FOOT,"R reloads fresh on-foot state")
  check(fresh.ground_player.input_enabled and fresh.ground_player.collision_layer==4,"R restores ground collision and input")
  check(fresh.ground_player.camera.current and not fresh.preflight.active,"R restores walking camera, no leftover cinematic")
  current_scene=null;fresh.free();await settle()
 var base=OS.get_cmdline_user_args()[0]
 FileAccess.open(base+"/interruptions.json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"failures":failures},"  "))
 print("INTERRUPTION_CHECKS ",checks," ",failures);quit(0 if failures.is_empty() else 1)
