extends SceneTree
func _initialize():call_deferred("run")
func settle(n=2):
 for i in n:await physics_frame
func xyz(v:Vector3):return [v.x,v.y,v.z]
func run():
 var hub=load("res://场景/机库开场3D/hangar_intro_3d.tscn").instantiate();root.add_child(hub);current_scene=hub
 await settle(20);hub._on_boarding_requested();await settle(3);hub.preflight.finish_safely();await settle(3)
 var body=CharacterBody3D.new();body.name="AircraftLaunchBody";body.collision_layer=32;body.collision_mask=17
 var meshes=[];var bounds=AABB();var first=true
 for node in hub.aircraft_root.find_children("*","MeshInstance3D",true,false):
  var mesh=node as MeshInstance3D
  var shape=mesh.mesh.create_convex_shape(true,false)
  var points=PackedVector3Array();var local=hub.aircraft_root.global_transform.affine_inverse()*mesh.global_transform
  for point in shape.points:
   var v=local*point;points.append(v)
   if first:bounds=AABB(v,Vector3.ZERO);first=false
   else:bounds=bounds.expand(v)
  shape.points=points
  var collision=CollisionShape3D.new();collision.name=mesh.name;collision.shape=shape;body.add_child(collision);collision.owner=body
  meshes.append({"name":str(mesh.name),"points":points.size()})
 var base=OS.get_cmdline_user_args()[0]
 var packed=PackedScene.new();packed.pack(body);ResourceSaver.save(packed,base+"/aircraft_launch_body.scn")
 root.add_child(body);await settle(3)
 var tests=[]
 var hit=KinematicCollision3D.new()
 var transform=Transform3D.IDENTITY
 var blocked=body.test_move(transform,Vector3(0,.5,0),hit,.001,false,4)
 tests.append({"step":"lift","blocked":blocked,"body":str(hit.get_collider().get_path()) if blocked else ""})
 for i in 101:
  transform.origin=Vector3(0,.5,float(i)*.5)
  blocked=body.test_move(transform,Vector3(0,0,.5),hit,.001,false,4)
  if blocked:tests.append({"step":"forward","z":transform.origin.z,"body":str(hit.get_collider().get_path()),"normal":xyz(hit.get_normal()),"shape":hit.get_local_shape()})
 var doors=[]
 for mesh in hub.get_node("Model").find_children("*","MeshInstance3D",true,false):
  var name=str(mesh.get_meta("extras",{}).get("source_object_name",mesh.name))
  if "Door" in name or "Threshold" in name:
   var a=mesh.global_transform*mesh.get_aabb();doors.append({"name":name,"min":xyz(a.position),"max":xyz(a.end)})
 FileAccess.open(base+"/collision_build.json",FileAccess.WRITE).store_string(JSON.stringify({"meshes":meshes,"bounds":{"min":xyz(bounds.position),"max":xyz(bounds.end)},"path_checks":tests,"doors":doors},"  "))
 print("AIRCRAFT_PARTS ",meshes.size()," bounds=",bounds," path=",tests)
 body.free();current_scene=null;hub.free();await settle();quit()
