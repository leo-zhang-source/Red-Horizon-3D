extends SceneTree
const PATH="res://场景/机库开场3D/hangar_intro_3d.tscn"
var hub:Node3D
func _initialize():call_deferred("run")
func settle(n):
 for i in n:await physics_frame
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
 await settle(90)
 print("CAPTURE_LAUNCH_COMPLETED")
 current_scene=null;hub.free();await settle(4);quit()
