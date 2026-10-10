extends SceneTree
const PATH="res://场景/机库开场3D/hangar_intro_3d.tscn"
var failures:Array[String]=[]
var checks=0
var samples=[]
func check(ok:bool,msg:String):
 checks+=1
 if not ok: failures.append(msg); push_error(msg)
func _initialize():call_deferred("run")
func settle(n=2):
 for i in n: await physics_frame
func xyz(v:Vector3):return [v.x,v.y,v.z]
func mesh_world(mesh:MeshInstance3D):
 var verts=[];var faces=[];var offset=0
 var sk:Skeleton3D=mesh.get_node_or_null(mesh.skeleton) as Skeleton3D
 var binds=[]
 if mesh.skin and sk:
  for i in mesh.skin.get_bind_count():
   var bi=mesh.skin.get_bind_bone(i)
   if bi<0:bi=sk.find_bone(mesh.skin.get_bind_name(i))
   binds.append(sk.global_transform*sk.get_bone_global_pose(bi)*mesh.skin.get_bind_pose(i))
 for si in mesh.mesh.get_surface_count():
  var a=mesh.mesh.surface_get_arrays(si)
  for vi in a[Mesh.ARRAY_VERTEX].size():
   var point:Vector3=a[Mesh.ARRAY_VERTEX][vi]
   var pos:Vector3=mesh.global_transform*point
   if not binds.is_empty():
    pos=Vector3.ZERO
    var stride=int(a[Mesh.ARRAY_BONES].size()/a[Mesh.ARRAY_VERTEX].size())
    for wi in stride:
     pos+=binds[a[Mesh.ARRAY_BONES][vi*stride+wi]]*point*a[Mesh.ARRAY_WEIGHTS][vi*stride+wi]
   verts.append(xyz(pos))
  var inds=a[Mesh.ARRAY_INDEX]
  if inds.size()>0:
   for i in range(0,inds.size(),3):faces.append([offset+inds[i],offset+inds[i+1],offset+inds[i+2]])
  offset+=a[Mesh.ARRAY_VERTEX].size()
 return {"name":str(mesh.name),"vertices":verts,"faces":faces}
func sample(p:HangarPreflight3D):
 var geometry=[]
 for node in p.robot.find_children("*","MeshInstance3D",true,false):
  if node is MeshInstance3D and node.visible:geometry.append(mesh_world(node))
 var plug=[]
 for node in p.plug_carrier.find_children("*","MeshInstance3D",true,false):plug.append(mesh_world(node))
 var wire=[]
 for point in p.visible_points:wire.append(xyz(point))
 samples.append({"time":p.elapsed,"robot":geometry,"plug":plug,"cable":wire})
func matrix(t:Transform3D):
 return [xyz(t.basis.x),xyz(t.basis.y),xyz(t.basis.z),xyz(t.origin)]
func run():
 var hub=load(PATH).instantiate();root.add_child(hub);current_scene=hub
 await settle(30)
 var robot:AresRobotArm=hub.get_node("RobotArm")
 robot.set_auto_repeat(false)
 var assets=[]
 for node in robot.find_children("*","MeshInstance3D",true,false):
  var mesh=node as MeshInstance3D
  if not mesh.visible:continue
  var surfaces=[];var binds=[]
  if mesh.skin:
   for i in mesh.skin.get_bind_count():
    var bi=mesh.skin.get_bind_bone(i)
    if bi<0:bi=robot.skeleton.find_bone(mesh.skin.get_bind_name(i))
    binds.append({"bone":bi,"pose":matrix(mesh.skin.get_bind_pose(i))})
  for si in mesh.mesh.get_surface_count():
   var a=mesh.mesh.surface_get_arrays(si);var vs=[]
   for v in a[Mesh.ARRAY_VERTEX]:vs.append(xyz(v))
   surfaces.append({"vertices":vs,"indices":Array(a[Mesh.ARRAY_INDEX]),"bones":Array(a[Mesh.ARRAY_BONES]) if a[Mesh.ARRAY_BONES]!=null else [],"weights":Array(a[Mesh.ARRAY_WEIGHTS]) if a[Mesh.ARRAY_WEIGHTS]!=null else []})
  assets.append({"name":str(mesh.name),"surfaces":surfaces,"binds":binds,"world":matrix(mesh.global_transform)})
 var scenarios=[]
 for clip in robot.CLIPS:
  var length=robot.player.get_animation(clip).length
  for fraction in [0.0,0.25,0.5,0.75,0.99]:scenarios.append([clip,length*fraction])
 scenarios.append(["folded",0.0])
 var frames=[]
 for scenario in scenarios:
  if scenario[0]=="folded":robot.reset_folded()
  else:
   robot.play_clip(scenario[0]);robot.player.seek(scenario[1],true);robot.player.pause()
  var p:HangarPreflight3D=HangarPreflight3D.new();hub.add_child(p);p.configure(hub)
  p._prepare_robot();p._prepare_hydraulic_pins()
  var before=[]
  for i in robot.skeleton.get_bone_count():before.append(robot.skeleton.get_bone_pose(i))
  for i in 92:
   var t=float(i)*0.05
   p._update_robot(t)
   var poses=[]
   for bi in robot.skeleton.get_bone_count():poses.append(matrix(robot.skeleton.global_transform*robot.skeleton.get_bone_global_pose(bi)))
   frames.append({"scenario":scenario,"time":t,"poses":poses})
  p.free()
 var base=OS.get_cmdline_user_args()[0]
 FileAccess.open(base+"/arm_pose_sweep.json",FileAccess.WRITE).store_string(JSON.stringify({"assets":assets,"frames":frames}))
 print("ARM_POSE_SWEEP scenarios=",scenarios.size()," frames=",frames.size())
 current_scene=null;hub.free();await settle();quit()
