extends SceneTree
var checks := 0
var failures: Array[String] = []
var hub: Node3D
var rows := []
var camera_hits := []
var camera_sweeps := []
var min_clearance := INF
var max_radius := 0.0
var max_altitude := 0.0
var previous_camera := Vector3.ZERO
var original_parts := {}
var handoffs := 0
var sample_index := 0
func check(ok: bool, label: String):
 checks += 1
 if not ok: failures.append(label);push_error(label)
func _initialize(): call_deferred('run')
func settle(n=2):
 for i in n: await physics_frame
func xyz(v: Vector3): return [v.x,v.y,v.z]
func key(code: Key, down: bool):
 var event := InputEventKey.new();event.keycode=code;event.physical_keycode=code;event.pressed=down;Input.parse_input_event(event);Input.flush_buffered_events()
func sample(tag: String):
 sample_index += 1
 var flight=hub.flight;var body=flight.body
 var p: Vector3=body.global_position;var c:Vector3=hub.camera.global_position
 var query:=PhysicsShapeQueryParameters3D.new();var ball:=SphereShape3D.new();ball.radius=.25;query.shape=ball;query.collision_mask=17;query.transform.origin=c
 if not hub.get_world_3d().direct_space_state.intersect_shape(query,1).is_empty():camera_hits.append([tag,sample_index,xyz(c)])
 query.transform.origin=previous_camera;query.motion=c-previous_camera
 if hub.get_world_3d().direct_space_state.cast_motion(query)[0]<.9999:camera_sweeps.append([tag,sample_index])
 previous_camera=c
 var ground:float=flight.ground_at(p)
 var clearance:float=p.y-ground
 min_clearance=minf(min_clearance,clearance)
 max_altitude=maxf(max_altitude,p.y)
 var radius:=Vector2(p.x-flight.boundary_center.x,p.z-flight.boundary_center.z).length()
 max_radius=maxf(max_radius,radius)
 if sample_index%15==0:rows.append({'tag':tag,'p':xyz(p),'camera':xyz(c),'speed':flight.speed,'pitch':flight.pitch,'bank':flight.bank,'camera_roll':flight.chase.camera_roll,'clearance':clearance,'radius':radius,'blocked':flight.blocked})
func tick(n:int,input:Dictionary,tag:String):
 for i in n:
  hub.flight.step(1.0/60,input);await physics_frame;sample(tag)
func pose(p:Vector3):
 var f=hub.flight
 f.body.global_transform=Transform3D(Basis.IDENTITY,p)
 f.yaw=0;f.pitch=0;f.bank=0;f.yaw_velocity=0;f.speed=12;f.age=10;f.blocked=false
 f.chase.follow_pitch=0;f.chase.heading=0;f.chase.camera_roll=0;f.chase.height=6.2
 hub.chase_arm.global_position=p+Vector3(0,2.4,3)
 hub.chase_arm.look_at(p+Vector3(0,2.4,3)-Vector3(0,3.8,-13),Vector3.UP)
 hub.chase_arm.spring_length=Vector3(0,3.8,-13).length()
 hub.camera.position=Vector3(0,0,hub.chase_arm.spring_length)
 await settle(3);previous_camera=hub.camera.global_position
func run():
 hub=load('res://场景/机库开场3D/hangar_intro_3d.tscn').instantiate();root.add_child(hub);current_scene=hub
 await settle(30)
 hub.intro_finished.connect(func():handoffs+=1;hub.flight.set_physics_process(false))
 check(not hub.flight.active,'no free-flight activation on foot')
 hub.flight.activate();check(not hub.flight.active,'early activation rejected')
 hub._on_boarding_requested();await settle(3);hub.preflight.finish_safely();await settle(3)
 hub.launch.set_physics_process(false)
 for mesh in hub.aircraft_root.find_children('*','MeshInstance3D',true,false):original_parts[mesh]=mesh.transform
 var parked:Transform3D=hub.launch.body.global_transform
 for i in 30:hub.launch.step(1.0/60,0);await physics_frame
 check(parked==hub.launch.body.global_transform,'preflight still waits for player throttle')
 key(KEY_D,true);key(KEY_UP,true)
 var locked=true
 for i in 1400:
  hub.launch.step(1.0/60,1);await physics_frame
  if absf(hub.launch.body.position.x)>.0001 or not hub.launch.body.rotation.is_zero_approx():locked=false
  if hub.launch.cleared:break
 key(KEY_D,false);key(KEY_UP,false)
 check(locked,'held steering and pitch ignored until entire formation exits')
 check(hub.launch.cleared and hub.flight.active and hub.state==hub.State.FREE_FLIGHT,'automatic handoff to FREE_FLIGHT')
 check(hub.launch._entire_formation_outside(),'tail and camera really outside at handoff')
 check(hub.flight.speed==hub.launch.speed and hub.flight.speed>9.9,'handoff carries speed without stopping or jumping to 12')
 check(handoffs==1,'intro_finished emitted once')
 hub.flight.activate();hub._on_boarding_requested();check(handoffs==1 and hub.boarding_count==1,'repeat boarding and handoff rejected')
 check(not hub.ground_player.visible and hub.ground_player.collision_layer==0,'walker hidden and collision disabled')
 var before_cam:Vector3=hub.camera.global_position
 previous_camera=before_cam
 await tick(1,{},'handoff')
 check(before_cam.distance_to(hub.camera.global_position)<.5,'camera handoff continuous')
 key(KEY_W,true);key(KEY_UP,true)
 check(hub.flight.controls().throttle==1 and hub.flight.controls().pitch==1,'physical W and up mapped')
 for i in 150:hub.flight.step(1.0/60,hub.flight.controls());await physics_frame;sample('climb')
 key(KEY_UP,false)
 check(hub.flight.body.position.y>8 and hub.flight.pitch>.25,'actual pitch input climbs')
 key(KEY_D,true)
 for i in 90:hub.flight.step(1.0/60,hub.flight.controls());await physics_frame;sample('turn_right')
 key(KEY_D,false)
 check(hub.flight.yaw<-.8,'D turns toward screen right (-X)')
 check(hub.flight.bank>.2,'turn produces bank')
 check(hub.flight.chase.camera_roll>0 and hub.flight.chase.camera_roll<hub.flight.bank*.41,'camera follows only part of bank')
 check(absf(angle_difference(hub.flight.chase.heading,hub.flight.yaw))>.05,'camera turning has bounded lag')
 await tick(180,{'throttle':1},'auto_level')
 check(absf(hub.flight.pitch)<.01 and absf(hub.flight.bank)<.01 and absf(hub.flight.yaw_velocity)<.01,'release levels pitch and roll with yaw damping')
 check(absf(hub.flight.speed-45)<.01,'45 m/s upper cruise speed')
 key(KEY_W,false);key(KEY_S,true)
 for i in 180:hub.flight.step(1.0/60,hub.flight.controls());await physics_frame;sample('brake')
 key(KEY_S,false)
 check(absf(hub.flight.speed-12)<.01,'S reduces speed to 12 m/s')
 for mesh in original_parts:check(mesh.transform==original_parts[mesh],'fixed aircraft part '+str(mesh.name))
 await pose(Vector3(100,35,250))
 await tick(600,{'throttle':1,'pitch':-1},'terrain_protection')
 var dive_low:=INF
 for row in rows:
  if row.tag=='terrain_protection':dive_low=minf(dive_low,row.p[1])
 check(dive_low<25,'down input actually descends before terrain rises')
 check(hub.flight.body.position.y-hub.flight.ground_at(hub.flight.body.position)>8,'held dive is softened above terrain')
 await pose(Vector3(100,90,250))
 await tick(1200,{'throttle':1,'pitch':1},'ceiling')
 check(max_altitude<140,'continuous climb stays below hard altitude limit')
 await pose(Vector3(0,30,700))
 var boundary_activated=false;var radius_peak=0.0
 for i in 2400:
  hub.flight.step(1.0/60,{'throttle':1});await physics_frame;sample('boundary')
  boundary_activated=boundary_activated or hub.flight.boundary_weight>.5
  radius_peak=maxf(radius_peak,Vector2(hub.flight.body.position.x,hub.flight.body.position.z-200).length())
 check(boundary_activated and radius_peak<800,'soft boundary turns aircraft before 800 m')
 check(hub.flight.block_count==0,'ordinary flight scenarios have no collision stops')
 # A real temporary wall verifies compound forward collision at maximum speed.
 await pose(Vector3(100,30,250))
 var wall:=StaticBody3D.new();wall.collision_layer=1;wall.collision_mask=0
 var shape:=CollisionShape3D.new();var box:=BoxShape3D.new();box.size=Vector3(20,30,.5);shape.shape=box;wall.add_child(shape);hub.add_child(wall);wall.global_position=Vector3(100,35,275)
 await settle(3);hub.flight.speed=45
 await tick(90,{'throttle':1},'obstacle')
 print('WALL_RESULT ',hub.flight.block_count,' pos=',hub.flight.body.position,' obstacle=',hub.flight.last_obstacle)
 check(hub.flight.block_count>0 and hub.flight.body.position.z+6.2<274.76,'high-speed wall blocks whole aircraft before nose penetrates')
 wall.free();await settle(3);var z_before:float=hub.flight.body.position.z
 await tick(90,{'throttle':1},'recover')
 check(hub.flight.body.position.z>z_before+2,'movement resumes when obstacle removed')
 # Static side wall lies beside the starting camera, in its orbit during a right turn.
 await pose(Vector3(100,30,250))
 wall=StaticBody3D.new();wall.collision_layer=1;wall.collision_mask=0
 shape=CollisionShape3D.new();box=BoxShape3D.new();box.size=Vector3(.4,15,20);shape.shape=box;wall.add_child(shape);hub.add_child(wall);wall.global_position=Vector3(105,36,239)
 await settle(3);var clamps_before:int=hub.flight.chase.clamps
 for i in 90:
  hub.flight.yaw=-float(i)/90*PI*.5;hub.flight.body.basis=Basis(Vector3.UP,hub.flight.yaw)
  hub.flight.chase.advance(1.0/60,hub.flight.yaw,.4);await physics_frame;sample('camera_wall')
 check(hub.flight.chase.clamps>clamps_before,'camera orbit reacts to side wall')
 wall.free();await settle(2)
 check(camera_hits.is_empty(),'camera sphere never overlaps environment')
 check(camera_sweeps.is_empty(),'camera temporal sweep never passes through environment')
 var output={'checks':checks,'failures':failures,'camera_hits':camera_hits,'camera_sweeps':camera_sweeps,'min_root_clearance':min_clearance,'max_altitude':max_altitude,'max_radius':max_radius,'rotation_blocks':hub.flight.rotation_blocks,'samples':sample_index,'rows':rows}
 FileAccess.open(OS.get_cmdline_user_args()[0]+'/flight_validation_current.json',FileAccess.WRITE).store_string(JSON.stringify(output,'  '))
 print('FLIGHT_CHECKS ',checks,' failures=',failures,' samples=',sample_index)
 current_scene=null;hub.free();await settle(3);quit(0 if failures.is_empty() else 1)
