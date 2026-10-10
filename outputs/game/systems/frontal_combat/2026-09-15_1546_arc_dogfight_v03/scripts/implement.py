from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
def edit(path,fn):
 p=ROOT/'godot_project'/path; p.write_text(fn(p.read_text()))
def player(s):
 s=s.replace('## Six-direction position flight inside a CombatSpace3D. Heading stays +Z; bank and pitch are\n## visual only and never reach the camera. Enemy rounds hit only the small core; the arena edge\n## and blockers stop the whole hull. The parent must sit at the world origin (positions are local).','## Four-direction flight on a vertical semicircular surface. X input means arc distance,\n## Y means altitude; the root faces the arena centre and visual banking stays on the pivot.\n## Enemy rounds hit the transformed core. The parent must sit at the world origin.')
 s=s.replace('lateral_speed := 14.0','lateral_speed := 18.0').replace('vertical_speed := 10.0','vertical_speed := 12.0').replace('@export var depth_speed := 8.0\n','')
 s=s.replace('dash_distance := 9.0','dash_distance := 5.5').replace('dash_duration := 0.22','dash_duration := 0.32').replace('dash_invuln_end := 0.19','dash_invuln_end := 0.26').replace('dash_recharge := 2.0','dash_recharge := 1.6')
 s=s.replace('var space: CombatSpace3D','var orbit_center := Vector3(0, 13, 70)\nvar orbit_radius := 72.0\nvar orbit_angle := 0.0\nvar angle_limit := PI * 0.5\nvar world_velocity := Vector3.ZERO\nvar space: CombatSpace3D')
 s=s.replace('\tspace = combat_space','\tspace = combat_space\n\t# A conservative sphere around the visual pivot includes banking wings at the edges.\n\tangle_limit = PI * 0.5 - asin(hull_radius() / orbit_radius)',1)
 s=s.replace('return position + core_offset','return global_transform * core_offset')
 s=s.replace('\tposition = space.clamp_origin(origin, hull)','\torbit_angle = clampf(atan2(origin.x - orbit_center.x, orbit_center.z - origin.z), -angle_limit, angle_limit)\n\tposition.y = clampf(origin.y, min_altitude(), max_altitude())\n\t_apply_orbit()\n\tworld_velocity = Vector3.ZERO')
 s=s.replace('\tif dash_pressed: dash.try_start(intent)\n\tvar target := Vector3(intent.x * lateral_speed, intent.y * vertical_speed, intent.z * depth_speed)','\tintent.z = 0.0\n\tintent = intent.limit_length(1.0)\n\tif dash_pressed: dash.try_start(intent)\n\tvar target := Vector3(intent.x * lateral_speed, intent.y * vertical_speed, 0.0)')
 s=s.replace('\t_move(velocity * dt + dash.advance(dt))','\tvar before := position\n\t_move(velocity * dt + dash.advance(dt))\n\tworld_velocity = (position - before) / maxf(dt, 0.000001)')
 a=s.index('## Axis by axis'); b=s.index('func can_be_hit()',a)
 s=s[:a]+'''## Arc endpoints and altitude stop the full visual hull, including bank/pitch allowance.
func hull_radius() -> float:
	var radius := 0.0
	for i in 8: radius = maxf(radius, (hull.get_endpoint(i) - Ares07Visual.CENTER).length())
	return radius

func altitude_padding() -> float:
	return hull_radius() * sin(deg_to_rad(bank_degrees + pitch_degrees))

func min_altitude() -> float:
	return space.arena.position.y - hull.position.y + altitude_padding()

func max_altitude() -> float:
	return space.arena.end.y - hull.end.y - altitude_padding()

func forward_direction() -> Vector3:
	return global_basis.z.normalized()

func _apply_orbit() -> void:
	position.x = orbit_center.x + sin(orbit_angle) * orbit_radius
	position.z = orbit_center.z - cos(orbit_angle) * orbit_radius
	rotation = Vector3(0, -orbit_angle, 0)

func _move(motion: Vector3) -> void:
	var wanted := orbit_angle + motion.x / orbit_radius
	orbit_angle = clampf(wanted, -angle_limit, angle_limit)
	if absf(wanted - orbit_angle) > 0.000001:
		velocity.x = 0.0
		blocked_steps += 1
	var y := position.y + motion.y
	position.y = clampf(y, min_altitude(), max_altitude())
	if absf(y - position.y) > 0.000001:
		velocity.y = 0.0
		blocked_steps += 1
	_apply_orbit()

func edge_margins() -> PackedFloat32Array:
	return PackedFloat32Array([(orbit_angle + angle_limit) * orbit_radius,
		(angle_limit - orbit_angle) * orbit_radius, position.y - min_altitude(),
		max_altitude() - position.y, INF, INF])

'''+s[b:]
 s=s.replace('\tif dash.active(): bank += -dash.direction.x * 16.0\n','')
 s=s.replace('# Face the camera, which always looks along +Z.','# Faces backward along the aircraft heading.')
 return s
edit('战斗/combat_player_3d.gd',player)
edit('战斗/combat_input.gd',lambda s:s.replace('\t"combat_back": [KEY_Q],\n\t"combat_forward": [KEY_E],\n','').replace('KEYS.keys() + MOUSE.keys():','KEYS.keys() + MOUSE.keys() + ["combat_back", "combat_forward"]:').replace('## Movement intent in world axes. The combat camera looks along +Z, so screen-right is world -X.','## Movement intent in the aircraft tangent frame: positive X goes screen-left along the arc.').replace('Input.get_action_strength("combat_forward") - Input.get_action_strength("combat_back")','0.0'))
def dash(s):
 s=s.replace('duration := 0.22','duration := 0.32').replace('distance := 9.0','distance := 5.5').replace('invuln_end := 0.19','invuln_end := 0.26').replace('recharge_time := 2.0','recharge_time := 1.6')
 s=s.replace('\tif active() or charges <= 0', '\tintent.z = 0.0\n\tif active() or charges <= 0')
 s=s.replace('return 1.0 - (1.0 - x) * (1.0 - x) # Ease-out: fast start, settles at the end.','return x - sin(TAU * x) / TAU # Smooth boost: zero extra speed at both ends, exact extra distance.')
 s=s.replace('\t\tif elapsed >= duration: elapsed = -1.0','\t\tif elapsed >= duration:\n\t\t\telapsed = -1.0\n\t\t\trecharge += maxf(0.0, dt - (duration - from))')
 return s
edit('战斗/combat_dash.gd',dash)
edit('战斗/combat_camera_3d.gd',lambda s:s.replace('## Fixed-heading combat camera behind and above the player. It always looks along +Z, never\n## rolls or yaws, never follows the mouse, and translates only a fraction of the player\'s offset\n## from the arena anchor. FOV stays fixed during forward/back moves and dashes.','## Chase camera aligned with the front arc. Fixed FOV, world-up horizon and no dash kick.\n## Fast position follow leaves a small movement cue without losing the enemy at arc endpoints.').replace('follow_response := 5.0','follow_response := 12.0').replace('return anchor + (player.core_position() - anchor) * follow_fraction','return player.core_position()').replace('var eye := focus + Vector3(0.0, height, -back_distance)\n\ttransform = Transform3D(Basis.IDENTITY, eye).looking_at(focus + Vector3(0.0, look_height, look_ahead), Vector3.UP)','var forward := player.forward_direction()\n\tvar eye := focus - forward * back_distance + Vector3.UP * height\n\ttransform = Transform3D(Basis.IDENTITY, eye).looking_at(focus + forward * look_ahead + Vector3.UP * look_height, Vector3.UP)'))
def gun(s):
 s=s.replace('fixed +Z heading','aircraft heading').replace('var aim_depth_z := 70.0','var aim_plane_point := Vector3(0, 13, 70)')
 s=s.replace('if normal.z > 0.01: aim_point = origin + normal * ((aim_depth_z - origin.z) / normal.z)','var forward := player.forward_direction()\n\tvar denominator := normal.dot(forward)\n\tif denominator > 0.01:\n\t\taim_point = origin + normal * maxf(1.0, (aim_plane_point - origin).dot(forward) / denominator)')
 s=s.replace('Vector3.BACK.angle_to','player.forward_direction().angle_to').replace('Vector3.BACK.slerp','player.forward_direction().slerp')
 return s
edit('战斗/combat_gun_3d.gd',gun)
def enemy(s):
 s=s.replace('altitude_max := 24.0','altitude_max := 40.0')
 s=s.replace('const EMITTER := Vector3(0, 0.2, -6.4)','const EMITTER := Vector3(0, 0.2, -6.4)\nconst MUZZLES := [Vector3(-6.5, 0.0, -2.4), Vector3(6.5, 0.0, -2.4)]')
 s=s.replace('emitter.radius = 1.1','emitter.radius = 0.45').replace('emitter.height = 2.2','emitter.height = 0.9').replace('\t_part(emitter, _emitter_material, EMITTER)','\tfor muzzle in MUZZLES:\n\t\t_part(emitter, _emitter_material, muzzle)')
 s=s.replace('func step(dt: float, player_core_y: float)', 'func step(dt: float, player_core: Vector3)')
 s=s.replace('player_core_y + altitude_offset','player_core.y + altitude_offset')
 s=s.replace('\trotation.z = clampf(velocity.x * 0.03, -0.3, 0.3)','\tface_player(player_core, dt)')
 s=s.replace('func _apply_flash() -> void:', '''func face_player(core: Vector3, dt: float) -> void:
	var toward := core - position
	rotation.y = lerp_angle(rotation.y, atan2(-toward.x, -toward.z), 1.0 - exp(-8.0 * dt))
	rotation.z = 0.0 # Weapon and hit transforms stay aligned with the visible airframe.

func muzzle_positions() -> PackedVector3Array:
	var positions := PackedVector3Array()
	for muzzle in MUZZLES: positions.append(global_transform * muzzle)
	return positions

func set_weapon_glow(strength: float) -> void:
	if _emitter_material != null:
		_emitter_material.albedo_color = Color(1.0, 0.22, 0.65) * (0.8 + 1.8 * strength)

func _apply_flash() -> void:''')
 s=s.replace('return position + EMITTER','return global_transform * EMITTER').replace('position + Vector3(sphere.x, sphere.y, sphere.z)','global_transform * Vector3(sphere.x, sphere.y, sphere.z)').replace('position + BOUNDS.get_endpoint(i)','global_transform * BOUNDS.get_endpoint(i)')
 return s
edit('场景/正面弹幕测试/enemy_gunship_3d.gd',enemy)
def bullets(s):
 s=s.replace('@export var kill_z := -45.0 ## Rounds are recycled after passing this depth.','var arena_center := Vector3.ZERO\nvar arena_radius := 72.0 ## Once beyond the entire flight surface, bullets can safely fade.')
 s=s.replace('grow_time := 0.35','grow_time := 0.06').replace('trail_length := 2.6','trail_length := 2.0')
 start=s.index('## Rounds travel toward -Z.');end=s.index('@export var spent_fade',start)
 s=s[:start]+'## Retirement uses arena radius, so a bullet at a different azimuth stays dangerous.\n'+s[end:]
 s=s.replace('var remove := p1.z < kill_z or age[i] > max_life','var remove := age[i] > max_life')
 s=s.replace('elif moving and p1.z < core_to.z - (r + core_radius) - 0.3:', 'elif moving and Vector2(p1.x - arena_center.x, p1.z - arena_center.z).length() > arena_radius + r + core_radius + 1.0:')
 s=s.replace('not on the first wall','not on the first burst').replace('# Waiting rounds pulse slightly brighter so a forming wall reads as a warning.','# Optional held rounds pulse; the gunship pattern emits immediately from its muzzles.')
 return s
edit('战斗/bullet_field_3d.gd',bullets)
