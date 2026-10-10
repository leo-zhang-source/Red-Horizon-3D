extends SceneTree
var hub:Node3D
var cam:Camera3D
var out:String
func _initialize():call_deferred("run")
func drawn(n):
 var last=Engine.get_frames_drawn();var guard=0
 while Engine.get_frames_drawn()<last+n and guard<3000:
  await process_frame;guard+=1
 if guard>=3000:push_error("No drawn frame for closeup");quit(4)
func run():
 out=OS.get_cmdline_user_args()[0]
 hub=load("res://场景/机库开场3D/hangar_intro_3d.tscn").instantiate();root.add_child(hub);current_scene=hub
 var robot:AresRobotArm=hub.get_node("RobotArm")
 robot.set_auto_repeat(false);robot.work_loop();robot.player.seek(1.0,true);robot.player.pause()
 hub._on_boarding_requested();hub.start_preflight();hub.preflight.set_process(false)
 hub.get_node("InspectionUI").hide()
 hub.get_node("Quality").get("_label").hide()
 cam=Camera3D.new();hub.add_child(cam);cam.make_current();cam.fov=62
 var p:HangarPreflight3D=hub.preflight
 var views=[
  ["01_socket_connected",0.0,Vector3(-4.8,3.5,6.6),Vector3(-2.2,1.3,3.1)],
  ["02_plug_withdrawn",1.0,Vector3(-4.8,3.5,6.6),Vector3(-2.2,1.3,3.1)],
  ["03_cable_returned",3.25,Vector3(-10,2.4,5.2),Vector3(-8.9,.3,1.3)],
  ["05_arm_parked_wide",6.8,Vector3(1.2,7.5,-9.5),Vector3(5.8,1.8,-2.7)]
 ]
 for v in views:
  if not v[0].ends_with("wide"):continue
  p._apply(v[1]);cam.look_at_from_position(v[2],v[3],Vector3.UP)
  await drawn(3)
  root.get_texture().get_image().save_png(out+"/"+v[0]+".png")
 print("PREFLIGHT_CLOSEUPS_DONE")
 current_scene=null;hub.free();await process_frame;quit()
