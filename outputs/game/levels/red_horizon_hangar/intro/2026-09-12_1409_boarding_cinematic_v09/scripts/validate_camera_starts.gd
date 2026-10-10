extends SceneTree
func _initialize():call_deferred("run")
func settle(n=2):
 for i in n:await physics_frame
func xyz(v:Vector3):return [v.x,v.y,v.z]
func run():
 var hub=load("res://场景/机库开场3D/hangar_intro_3d.tscn").instantiate();root.add_child(hub);current_scene=hub
 await settle(20)
 var player=hub.ground_player
 var positions=[];var rejected=[]
 for x in [-6.3,-6.1,-5.9,-5.7]:
  for z in [-2.8,-2.4,-1.9,-1.4,-1.0]:
   player.position=Vector3(x,1.67,z);player.velocity=Vector3.ZERO
   player.camera.look_at(player.camera.global_position+Vector3.RIGHT,Vector3.UP)
   await settle(20)
   if hub.boarding_area.refresh():positions.append(player.position)
   else:rejected.append(xyz(player.position))
 var query=PhysicsShapeQueryParameters3D.new();var sphere=SphereShape3D.new();sphere.radius=.25;query.shape=sphere;query.collision_mask=19
 var failures=[];var samples=0
 for pos in positions:
  player.position=pos
  var motion=hub.BOARDING_CAMERA.new();hub.add_child(motion);motion.configure(hub)
  var previous:Vector3=motion.start_pose.origin
  for i in 391:
   var time=float(i)/60.0;var at:Vector3=motion.desired_pose(time).origin
   query.transform.origin=at;query.motion=Vector3.ZERO
   var hits=hub.get_world_3d().direct_space_state.intersect_shape(query)
   if not hits.is_empty():failures.append({"start":xyz(pos),"t":time,"kind":"overlap","body":str(hits[0].collider.get_path())})
   query.transform.origin=previous;query.motion=at-previous
   if hub.get_world_3d().direct_space_state.cast_motion(query)[0]<1.0:failures.append({"start":xyz(pos),"t":time,"kind":"sweep"})
   previous=at;samples+=1
  motion.free()
 var base=OS.get_cmdline_user_args()[0]
 var starts=[]
 for pos in positions:starts.append(xyz(pos))
 FileAccess.open(base+"/camera_start_grid.json",FileAccess.WRITE).store_string(JSON.stringify({"accepted":starts,"rejected":rejected,"samples":samples,"failures":failures},"  "))
 print("CAMERA_STARTS ",positions.size()," samples=",samples," failures=",failures.size())
 current_scene=null;hub.free();await settle();quit(0 if failures.is_empty() and positions.size()>5 else 1)
