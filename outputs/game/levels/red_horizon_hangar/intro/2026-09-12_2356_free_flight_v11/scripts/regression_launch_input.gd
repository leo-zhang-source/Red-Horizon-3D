extends SceneTree
var checks:=0
var failures:Array[String]=[]
func check(ok:bool,label:String):
 checks+=1
 if not ok:failures.append(label);push_error(label)
func _initialize():call_deferred("run")
func settle(n=2):
 for i in n:await physics_frame
func key(code:Key,pressed:bool):
 var event=InputEventKey.new();event.keycode=code;event.physical_keycode=code;event.pressed=pressed;Input.parse_input_event(event)
func run():
 var hub=load("res://场景/机库开场3D/hangar_intro_3d.tscn").instantiate();root.add_child(hub);current_scene=hub
 await settle(20);hub._on_boarding_requested();await settle(3);hub.preflight.finish_safely();await settle(3)
 var launch=hub.launch
 var initial=launch.body.global_transform
 for k in [KEY_A,KEY_D,KEY_S,KEY_SPACE,KEY_LEFT,KEY_UP]:key(k,true)
 await settle(40)
 check(launch.body.global_transform==initial,"steering, pitch and jump inputs cannot move the aircraft")
 for k in [KEY_A,KEY_D,KEY_S,KEY_SPACE,KEY_LEFT,KEY_UP]:key(k,false)
 key(KEY_W,true);await settle(120)
 check(launch.progress>1 and launch.speed>0,"physical W input advances aircraft through normal physics loop")
 check(not launch._entire_formation_outside() and not launch.cleared,"direction assist does not end inside hangar")
 key(KEY_W,false);await settle(120)
 check(launch.speed==0,"releasing physical W brakes to zero")
 var stopped=launch.body.global_transform;await settle(30)
 check(launch.body.global_transform==stopped,"no continued autopilot after throttle release")
 # A temporary test barrier is never saved into the production scene.
 var wall=StaticBody3D.new();wall.collision_layer=1;wall.collision_mask=0
 var shape=CollisionShape3D.new();var box=BoxShape3D.new();box.size=Vector3(13,7,.3);shape.shape=box;wall.add_child(shape)
 wall.position=Vector3(0,3.5,launch.progress+8);hub.add_child(wall);await settle(3)
 key(KEY_W,true);await settle(140);key(KEY_W,false)
 check(launch.block_count>0 and launch.speed==0,"actual obstacle blocks propulsion")
 check(launch.body.global_position.z+6.2<wall.global_position.z,"nose stops before barrier")
 check(absf(launch.body.global_position.x)<.0001 and launch.body.rotation.is_zero_approx(),"blocked aircraft does not slide sideways or rotate")
 check(not launch.cleared,"blocked flight never emits exit completion")
 var before=launch.progress;wall.free();await settle(3)
 key(KEY_W,true);await settle(120);key(KEY_W,false)
 check(launch.progress>before+1 and not launch.blocked,"propulsion resumes after obstacle is cleared")
 var r=InputEventKey.new();r.physical_keycode=KEY_R;r.pressed=true;hub._unhandled_input(r);await settle(25)
 var fresh=current_scene
 check(fresh.state==fresh.State.ON_FOOT and not fresh.launch.active,"R resets flight to walking")
 check(fresh.ground_player.input_enabled and fresh.ground_player.camera.current,"R restores walking controls and camera")
 var base=OS.get_cmdline_user_args()[0]
 FileAccess.open(base+'/launch_input.json',FileAccess.WRITE).store_string(JSON.stringify({'checks':checks,'failures':failures,'gamepad':'RT mapping implemented; no physical controller connected/tested'},'  '))
 current_scene=null;fresh.free();await settle();print('LAUNCH_INPUT ',checks,' ',failures);quit(0 if failures.is_empty() else 1)
