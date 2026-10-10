extends SceneTree
const PATH="res://场景/机库开场3D/hangar_intro_3d.tscn"
var hub:Node3D
var framing:=[]
var flight_frames:=0
func _initialize():call_deferred("run")
func settle(n):
 for i in n:
  await physics_frame
  if is_instance_valid(hub) and is_instance_valid(hub.flight) and hub.flight.active:
   flight_frames+=1
   if flight_frames%30==0:record_framing()
func intent(direction:Vector2):
 for action in ["move_left","move_right","move_forward","move_back"]:Input.action_release(action)
 if direction.x<0:Input.action_press("move_left",-direction.x)
 if direction.x>0:Input.action_press("move_right",direction.x)
 if direction.y<0:Input.action_press("move_forward",-direction.y)
 if direction.y>0:Input.action_press("move_back",direction.y)
func walk(target:Vector3):
 for i in 500:
  var player=hub.ground_player
  var diff=Vector2(target.x-player.position.x,target.z-player.position.z)
  intent(diff.normalized()*minf(1.0,diff.length()/.25))
  await physics_frame
  if diff.length()<.06:
   intent(Vector2.ZERO);await settle(10);return
 push_error("Capture route timed out");quit(2)
func run():
 hub=load(PATH).instantiate();root.add_child(hub);current_scene=hub
 var robot:AresRobotArm=hub.get_node("RobotArm")
 robot.set_auto_repeat(false);robot.work_loop();robot.player.seek(1.0,true);robot.player.pause()
 Input.mouse_mode=Input.MOUSE_MODE_VISIBLE
 await settle(30)
 await walk(Vector3(-6.8,1.65,2.25))
 await walk(Vector3(-6.8,1.65,-1.0))
 for i in 35:
  hub.ground_player.camera.rotation.y=lerpf(0,-PI/2,smoothstep(0,1,float(i)/34))
  await physics_frame
 await walk(Vector3(-5.99,1.65,-1.0))
 await settle(30)
 var click=InputEventMouseButton.new();click.button_index=MOUSE_BUTTON_LEFT;click.pressed=true
 click.position=hub.ground_player.camera.unproject_position(hub.boarding_area.target_point)
 hub._unhandled_input(click)
 if hub.boarding_count!=1:push_error("Capture click rejected");quit(3);return
 while not hub.preflight.completed:await physics_frame
 await settle(30)
 var key=InputEventKey.new();key.keycode=KEY_W;key.physical_keycode=KEY_W;key.pressed=true;Input.parse_input_event(key)
 var guard=0
 while not hub.launch.cleared and guard<1500:
  await physics_frame;guard+=1
 key=InputEventKey.new();key.keycode=KEY_W;key.physical_keycode=KEY_W;key.pressed=false;Input.parse_input_event(key)
 if not hub.launch.cleared:push_error("Launch capture did not reach exit");quit(4);return
 if not hub.flight.active:push_error("No flight handoff");quit(5);return
 press(KEY_W,true);press(KEY_UP,true);await settle(60);press(KEY_UP,false)
 press(KEY_D,true);await settle(60);press(KEY_D,false)
 press(KEY_E,true);await settle(30);press(KEY_E,false)
 await settle(90)
 press(KEY_A,true);await settle(60);press(KEY_A,false)
 press(KEY_DOWN,true);await settle(30);press(KEY_DOWN,false)
 press(KEY_W,false);press(KEY_S,true);await settle(90);press(KEY_S,false)
 await settle(90)
 print("CAPTURE_FREE_FLIGHT_COMPLETED position=",hub.flight.body.position," speed=",hub.flight.speed)
 FileAccess.open(OS.get_cmdline_user_args()[0]+"/capture_framing_current.json",FileAccess.WRITE).store_string(JSON.stringify(framing,"  "))
 current_scene=null;hub.free();await settle(4);quit()
func press(code:Key,down:bool):
 var event=InputEventKey.new();event.keycode=code;event.physical_keycode=code;event.pressed=down;Input.parse_input_event(event)

func record_framing():
 var minimum:=Vector2(INF,INF);var maximum:=Vector2(-INF,-INF)
 for mesh in hub.aircraft_root.find_children("*","MeshInstance3D",true,false):
  var box:AABB=mesh.get_aabb()
  for corner in 8:
   var point:Vector3=mesh.global_transform*box.get_endpoint(corner)
   var screen:Vector2=hub.camera.unproject_position(point)
   minimum=minimum.min(screen);maximum=maximum.max(screen)
 framing.append({"frame":flight_frames,"minimum":[minimum.x,minimum.y],"maximum":[maximum.x,maximum.y],"viewport":[hub.camera.get_viewport().get_visible_rect().size.x,hub.camera.get_viewport().get_visible_rect().size.y],"bank":hub.flight.bank})
