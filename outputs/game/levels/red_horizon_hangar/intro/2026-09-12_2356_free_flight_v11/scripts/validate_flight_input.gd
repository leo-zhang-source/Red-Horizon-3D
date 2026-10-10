extends SceneTree
var failures:Array[String]=[]
var checks:=0
func _initialize():call_deferred('run')
func check(ok:bool,label:String):
 checks+=1
 if not ok:failures.append(label);push_error(label)
func settle(n):
 for i in n:await physics_frame
func key(code:Key,down:bool):
 var event:=InputEventKey.new();event.keycode=code;event.physical_keycode=code;event.pressed=down;Input.parse_input_event(event);Input.flush_buffered_events()
func run():
 var hub=load('res://场景/机库开场3D/hangar_intro_3d.tscn').instantiate();root.add_child(hub);current_scene=hub
 await settle(30);hub._on_boarding_requested();await settle(3);hub.preflight.finish_safely();await settle(3)
 key(KEY_W,true)
 for i in 1200:
  await physics_frame
  if hub.flight.active:break
 check(hub.flight.active,'normal physics and W enter free flight')
 await settle(120);key(KEY_W,false)
 key(KEY_E,true);await settle(120);key(KEY_E,false)
 check(hub.flight.bank>.4,'E produces right roll in normal input/physics')
 check(hub.boarding_count==1,'E roll cannot board twice')
 key(KEY_Q,true);await settle(120);key(KEY_Q,false)
 check(hub.flight.bank<-.4,'Q produces left roll')
 await settle(180)
 check(absf(hub.flight.bank)<.01,'normal physics returns roll to level')
 var pos:Vector3=hub.flight.body.position
 paused=true;await create_timer(.25,true).timeout
 check(hub.flight.body.position==pos,'free-flight pause holds stable pose')
 paused=false;await settle(30)
 check(hub.flight.body.position.distance_to(pos)>1,'free flight resumes after pause')
 key(KEY_R,true);await settle(20);key(KEY_R,false)
 var fresh=current_scene
 check(fresh!=hub and fresh.state==fresh.State.ON_FOOT,'R resets from free flight to new walker')
 check(fresh.ground_player.input_enabled and fresh.ground_player.collision_layer!=0,'R restores ground input and collision')
 check(not fresh.flight.active and not fresh.launch.active,'R removes old flight controllers')
 FileAccess.open(OS.get_cmdline_user_args()[0]+'/flight_input.json',FileAccess.WRITE).store_string(JSON.stringify({'checks':checks,'failures':failures,'physical_controller':'not tested'},'  '))
 print('FLIGHT_INPUT ',checks,' ',failures)
 current_scene=null;fresh.free();await settle(3);quit(0 if failures.is_empty() else 1)
