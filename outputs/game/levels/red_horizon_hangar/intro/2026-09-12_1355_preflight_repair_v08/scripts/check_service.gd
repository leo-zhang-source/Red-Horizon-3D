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
func run():
 var hub=load(PATH).instantiate();root.add_child(hub);current_scene=hub
 await settle(20)
 hub._on_boarding_requested();hub.start_preflight()
 var p:HangarPreflight3D=hub.preflight;p.set_process(false)
 var rows=[];var minimum=100.0
 for i in 137:
  var t=float(i)*0.05;p._apply(t)
  var row={"t":t,"chocks":[]}
  for item in p.chocks:row.chocks.append(mesh_world(item.mesh))
  for mesh in p.plug_carrier.find_children("*","MeshInstance3D",true,false):
   for v in mesh_world(mesh).vertices:minimum=minf(minimum,v[1])
  rows.append(row)
 check(minimum>=p.plug_mesh_floor_clearance-0.0001,"whole plug and lock ring stay above ground")
 var base=OS.get_cmdline_user_args()[0]
 FileAccess.open(base+"/chock_sweep.json",FileAccess.WRITE).store_string(JSON.stringify(rows))
 FileAccess.open(base+"/plug_floor.json",FileAccess.WRITE).store_string(JSON.stringify({"minimum_mesh_y":minimum,"required":p.plug_mesh_floor_clearance,"failures":failures}))
 current_scene=null;hub.free();await settle();quit(0 if failures.is_empty() else 1)
