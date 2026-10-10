extends SceneTree
var failures:Array[String]=[]
var checks:=0
func _initialize():call_deferred('run')
func check(ok:bool,label:String):
 checks+=1
 if not ok:failures.append(label);push_error(label)
func settle(n):
 for i in n:await physics_frame
func run():
 var hub=load('res://场景/机库开场3D/hangar_intro_3d.tscn').instantiate();root.add_child(hub);current_scene=hub
 await settle(20);hub.intro_finished.connect(func():hub.flight.set_physics_process(false))
 hub._on_boarding_requested();await settle(3);hub.preflight.finish_safely();await settle(3);hub.launch.set_physics_process(false)
 for i in 1000:
  hub.launch.step(1.0/60,1);await physics_frame
  if hub.flight.active:break
 check(hub.flight.active,'normal exit still hands over to flight')
 var f=hub.flight
 check(not f.distance_boundary_enabled,'distance boundary disabled by default')
 f.body.global_transform=Transform3D(Basis.IDENTITY,Vector3(0,90,950));f.yaw=0;f.pitch=0;f.bank=0;f.yaw_velocity=0;f.age=10;f.speed=45
 await settle(3)
 for i in 180:f._advance(1.0/60,{'throttle':1});await physics_frame
 check(f.body.position.z>1080,'passes former 800 m radius without hard stop')
 check(f.boundary_weight==0 and absf(f.yaw)<.0001,'no automatic return steering outside old soft boundary')
 check(absf(f.speed-45)<.01,'no distance-driven slowdown')
 f._update_status();check(not hub.status.text.contains('返航'),'no return warning')
 var end:Vector3=f.body.position
 f.distance_boundary_enabled=true
 f._advance(1.0/60,{'throttle':1})
 check(f.boundary_weight>0 and f.speed==0,'single toggle restores both soft and hard distance protection')
 f.distance_boundary_enabled=false
 f.body.global_transform=Transform3D(Basis.IDENTITY,Vector3(0,135,950));f.yaw=0;f.pitch=0;f.bank=0;f.yaw_velocity=0;f.speed=12
 await settle(3)
 for i in 60:f._advance(1.0/60,{'pitch':1});await physics_frame
 check(f.pitch<0 and f.body.position.y<135,'height protection still lowers nose and descends')
 var report={'checks':checks,'failures':failures,'unrestricted_end':[end.x,end.y,end.z],'scope':'crosses old radius; not unlimited-distance performance/precision validation'}
 FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE).store_string(JSON.stringify(report,'  '));print(report)
 current_scene=null;hub.free();await settle(2);quit(0 if failures.is_empty() else 1)
