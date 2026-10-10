extends SceneTree
func _initialize(): call_deferred("run")
func run():
 var robot=load("res://robot_arm/robot_arm.tscn").instantiate()
 root.add_child(robot)
 await physics_frame
 var s:Skeleton3D=robot.skeleton
 var result={"bones":[],"clips":{}}
 for i in s.get_bone_count():
  result.bones.append({"i":i,"name":s.get_bone_name(i),"parent":s.get_bone_parent(i),"rest":str(s.get_bone_rest(i)),"global":str(s.get_bone_global_rest(i))})
 for clip in robot.CLIPS:
  var a=robot.player.get_animation(clip)
  var tracks=[]
  for i in a.get_track_count():
   tracks.append({"path":str(a.track_get_path(i)),"type":a.track_get_type(i),"first":str(a.track_get_key_value(i,0)),"last":str(a.track_get_key_value(i,a.track_get_key_count(i)-1))})
  result.clips[clip]={"length":a.length,"tracks":tracks}
 FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE).store_string(JSON.stringify(result,"  "))
 robot.free()
 await physics_frame
 quit()
