extends SceneTree
## Stage 6 logic checks (A1 movement/bounds, A4 3D hits, A5 wall solvability, A6 dash) plus the
## parameter table actually used. Deterministic, headless; says nothing about feel or frame rate.
const SCENE_SCRIPT := "res://场景/正面弹幕测试/frontal_combat_test.gd"
const DT := 1.0 / 60.0
var failures := []
var results := {}

func check(ok: bool, label: String, detail: Variant = "") -> void:
	results[label] = {"ok": ok, "detail": str(detail)}
	if not ok:
		failures.append(label)
		print("CHECK FAILED: ", label, " ", detail)

func _initialize() -> void:
	create_timer(180.0).timeout.connect(func():
		print("CHECK FAILED: WATCHDOG 180 s")
		quit(3))
	await process_frame
	var cfg = load(SCENE_SCRIPT).new()
	var space := CombatSpace3D.new(cfg.arena, 0.0)
	space.blockers.append(cfg.ridge)
	space.blockers.append_array(cfg.pillars)
	var player := CombatPlayer3D.new()
	root.add_child(player)
	player.configure(space, null)
	_movement(space, player, cfg)
	_dash(space, player, cfg)
	_hits(space, player)
	_pattern(space, player, cfg)
	_params(player, cfg)
	cfg.free()
	var out := {"failures": failures, "checks": results.size(), "results": results}
	var file := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	file.store_string(JSON.stringify(out, " "))
	file.close()
	print("LOGIC_RESULT checks=%d failures=%d" % [results.size(), failures.size()])
	quit(1 if failures.size() > 0 else 0)

func _hold(player: CombatPlayer3D, intent: Vector3, seconds: float) -> Dictionary:
	var worst := INF
	var overlap := false
	for i in int(seconds / DT):
		player.step(DT, intent, false)
		for v in player.edge_margins(): worst = minf(worst, v)
		overlap = overlap or player.space.hull_overlaps(player.position, player.hull)
	return {"worst": worst, "overlap": overlap}

func _movement(space: CombatSpace3D, player: CombatPlayer3D, cfg) -> void:
	var worst := INF
	var overlap := false
	for x in [-1, 0, 1]:
		for y in [-1, 0, 1]:
			for z in [-1, 0, 1]:
				var intent := Vector3(x, y, z)
				if intent == Vector3.ZERO: continue
				player.reset(cfg.spawn)
				var r := _hold(player, intent.normalized(), 6.0)
				worst = minf(worst, r.worst)
				overlap = overlap or r.overlap
	check(worst >= -0.0001 and not overlap, "A1 26 directions x 6 s: hull never leaves arena or enters blockers", "worst margin %.4f" % worst)
	# Each face reachable (hull touches it). Face order: -x, +x, -y, +y, -z, +z. +X low is ridge side.
	var starts := [Vector3(0, 12, 0), Vector3(0, 12, 0), Vector3(-6, 12, 0), Vector3(0, 12, 0), Vector3(0, 12, 0), Vector3(0, 12, 0)]
	var pushes := [Vector3(-1, 0, 0), Vector3(1, 0, 0), Vector3(0, -1, 0), Vector3(0, 1, 0), Vector3(0, 0, -1), Vector3(0, 0, 1)]
	var reached := []
	for i in 6:
		player.reset(starts[i])
		_hold(player, pushes[i], 5.0)
		reached.append(snappedf(player.edge_margins()[i], 0.001))
	check(reached.max() < 0.01, "A1 all six faces reachable (hull outline, not centre)", reached)
	player.reset(cfg.spawn)
	_hold(player, Vector3(1, 1, 0).normalized(), 1.0)
	var diagonal := player.velocity.length()
	check(diagonal <= player.lateral_speed + 0.001, "A1 diagonal is not faster than a single axis", "diag %.2f m/s, lateral %.1f" % [diagonal, player.lateral_speed])
	player.reset(cfg.spawn)
	_hold(player, Vector3(1, 0, 0), 1.0)
	var frames := 0
	while player.velocity.length() > 0.05 and frames < 120:
		player.step(DT, Vector3.ZERO, false)
		frames += 1
	check(frames * DT <= 0.3, "A1 releasing input settles quickly", "%.3f s" % (frames * DT))
	player.reset(Vector3(0, 3.5, 0))
	var r := _hold(player, Vector3(1, 0, 0), 3.0)
	var ridge_stop: float = cfg.ridge.position.x - player.hull.end.x
	check(not r.overlap and player.position.x <= ridge_stop + 0.001 and player.position.x > ridge_stop - 0.05, "A1 low flight stops at the ridge side", "x %.3f, ridge limit %.3f" % [player.position.x, ridge_stop])
	player.reset(Vector3(10, 12, 0))
	r = _hold(player, Vector3(0, -1, 0), 3.0)
	check(not r.overlap and absf(player.position.y - cfg.ridge.end.y) < 0.05, "A1 descending over the ridge stops on its top", "y %.3f" % player.position.y)

func _dash(space: CombatSpace3D, player: CombatPlayer3D, cfg) -> void:
	var d := CombatDash.new()
	check(not d.try_start(Vector3.ZERO) and d.charges == 1, "A6 no direction: no dash, no charge spent")
	check(d.try_start(Vector3.RIGHT) and d.charges == 0, "A6 dash spends the charge")
	check(not d.try_start(Vector3.RIGHT), "A6 no charge: no second dash")
	var h := 1.0 / 240.0
	var t := 0.0
	var first := -1.0
	var last := -1.0
	var moved := 0.0
	var ended := -1.0
	var recharged := -1.0
	while t < 3.0:
		moved += d.advance(h).length()
		t += h
		if d.invulnerable():
			if first < 0.0: first = t
			last = t
		if ended < 0.0 and not d.active(): ended = t
		if recharged < 0.0 and d.charges == 1: recharged = t
	check(absf(first - d.invuln_start) < 0.01 and absf(last - d.invuln_end) < 0.01, "A6 invulnerable only inside its window", "%.3f-%.3f s" % [first, last])
	check(absf(moved - d.distance) < 0.01 and absf(ended - d.duration) < 0.01, "A6 dash distance and duration", "%.3f m in %.3f s" % [moved, ended])
	check(absf(recharged - (d.duration + d.recharge_time)) < 0.02, "A6 recharge starts after the dash ends", "%.3f s" % recharged)
	var limits := space.origin_limits(player.hull)
	player.reset(Vector3(limits.end.x - 2.0, 14, 0))
	player.step(DT, Vector3(1, 0, 0), true)
	var invuln_after := -1.0
	for i in 60:
		player.step(DT, Vector3(1, 0, 0), false)
		if player.dash.invulnerable(): invuln_after = (i + 1) * DT
	check(player.position.x <= limits.end.x + 0.0001 and invuln_after < player.dash_invuln_end + DT, "A6 dash into the arena edge is truncated; invulnerability still ends on time", "x %.3f / %.3f, last invuln %.3f s" % [player.position.x, limits.end.x, invuln_after])
	player.reset(Vector3(0, 3.5, 0))
	player.step(DT, Vector3(1, 0, 0), true)
	var r := _hold(player, Vector3(1, 0, 0), 1.0)
	check(not r.overlap, "A6 dash cannot pass through the ridge")
	player.reset(cfg.spawn)
	player.step(DT, Vector3.ZERO, true)
	check(player.dash.uses == 0 and player.dash.charges == 1, "A6 Space without direction does nothing")

func _hits(space: CombatSpace3D, player: CombatPlayer3D) -> void:
	check(CombatSpace3D.swept_contact(Vector3(0, 0, 10), Vector3(0, 0, -10), Vector3.ZERO, Vector3.ZERO, 1.0) >= 0.0, "A4 a round crossing the core in one long step still hits")
	check(CombatSpace3D.swept_contact(Vector3(-10, 0, 5), Vector3(10, 0, 5), Vector3.ZERO, Vector3.ZERO, 1.35) < 0.0, "A4 a round passing 5 m in front does not hit")
	check(CombatSpace3D.swept_contact(Vector3(0, 0, 0.5), Vector3(0, 0, 0.5), Vector3(-5, 0, 0), Vector3(5, 0, 0), 1.35) >= 0.0, "A4 a dash sweeping through a waiting round is detected")
	# Screen overlap with depth separation: a round 12 m behind the core on the same camera ray.
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.transform = Transform3D(Basis.IDENTITY, Vector3(0, 21, -26)).looking_at(Vector3(0, 12, 40), Vector3.UP)
	player.reset(Vector3(0, 9, -2))
	var core := player.core_position()
	var behind := core + (core - camera.global_position).normalized() * 12.0
	var screen_gap := camera.unproject_position(core).distance_to(camera.unproject_position(behind))
	var field := BulletField3D.new()
	root.add_child(field)
	field.configure(space)
	field.spawn(behind, Vector3.ZERO, 0.8)
	var hp := player.hp
	for i in 30: field.step(DT, core, core, player.core_radius, player.take_hit)
	check(screen_gap < 1.0 and player.hp == hp, "A4 same screen position, 12 m deeper: no hit", "screen gap %.2f px" % screen_gap)
	field.clear()
	field.spawn(core, Vector3.ZERO, 0.8)
	for i in 10: field.step(DT, core, core, player.core_radius, player.take_hit)
	check(field.hits_total == 1 and player.hp == hp - 1 and field.count == 0, "A4 one round damages once and is consumed", "hits %d hp %d" % [field.hits_total, player.hp])
	player.reset(Vector3(0, 9, -2))
	field.clear()
	for i in 3: field.spawn(core, Vector3.ZERO, 0.8)
	var drops := []
	for i in 150:
		var before := player.hp
		field.step(DT, core, core, player.core_radius, player.take_hit)
		player.protection = maxf(0.0, player.protection - DT)
		if player.hp < before: drops.append(snappedf(i * DT, 0.001))
	var spaced := drops.size() == 3
	for i in range(1, drops.size()): spaced = spaced and drops[i] - drops[i - 1] >= player.hurt_protection - DT - 0.001
	check(spaced, "A4 hurt protection stops same-instant drain but never chains into permanent invulnerability", drops)
	player.reset(Vector3(0, 9, -2))
	field.clear()
	field.spawn(core, Vector3.ZERO, 0.8)
	player.dash.try_start(Vector3.RIGHT)
	player.dash.advance(0.05)
	field.step(DT, core, core, player.core_radius, player.take_hit)
	var during := player.hp
	check(during == player.max_hp and field.count == 1, "A4 dash invulnerability lets a round pass without consuming it")
	# r3 started this line at (13, 5, 4), inside the ridge (t = 0). Start above the ridge instead.
	# Spent rounds (capture r1: passed walls flew into the camera). A round passing 3 m beside the
	# core is retired and faded out soon after; a spent round never damages, even if the core
	# moves onto it afterwards.
	player.reset(Vector3(0, 9, -2))
	field.clear()
	field.reset_stats()
	var c2 := player.core_position()
	field.spawn(c2 + Vector3(3.0, 0.0, 6.0), Vector3(0, 0, -13), 0.8)
	var gone := 0
	while field.count > 0 and gone < 240:
		field.step(DT, c2, c2, player.core_radius, player.take_hit)
		gone += 1
	check(field.spent_total == 1 and field.hits_total == 0 and gone * DT < 1.0, "A4 a round that passed the core is retired and fades out", "%.2f s" % (gone * DT))
	field.reset_stats()
	field.spawn(c2 + Vector3(0.0, 0.0, -2.0), Vector3(0, 0, -13), 0.8)
	field.step(DT, c2, c2, player.core_radius, player.take_hit)
	var onto: Vector3 = field.pos[0] if field.count > 0 else c2 # r6: "behind" was already taken in this scope.
	field.step(DT, c2, onto, player.core_radius, player.take_hit)
	check(field.spent_total == 1 and field.hits_total == 0 and player.hp == player.max_hp, "A4 a spent round never damages (core moved onto it)")
	field.clear()
	var blocked := space.segment_blocked(Vector3(13, 9, 4), Vector3(10, 12, 70), 0.12)
	check(blocked > 0.0 and blocked < 1.0, "A4 a muzzle-to-target line through a pillar is blocked", "t %.3f" % blocked)
	field.queue_free()
	camera.queue_free()

func _pattern(space: CombatSpace3D, player: CombatPlayer3D, cfg) -> void:
	var pattern := GapWallPattern.new()
	var limits := space.origin_limits(player.hull)
	var off := player.core_offset
	pattern.region = Rect2(Vector2(limits.position.x + off.x, limits.position.y + off.y), Vector2(limits.size.x, limits.size.y))
	pattern.spacing = cfg.wall_spacing
	pattern.round_radius = cfg.round_radius
	pattern.core_radius = player.core_radius
	pattern.gap_size = cfg.gap_size
	var clear := pattern.clearance()
	check(pattern.max_hole_radius() < clear, "A5 hex spacing leaves no hole the core fits through", "hole %.3f < clearance %.3f" % [pattern.max_hole_radius(), clear])
	var core_zs := [limits.position.z + off.z, limits.end.z + off.z]
	# Rounds within `clearance` of the gap are removed, so the true safe area is the gap plus a rim
	# (r3 counted that rim as uncovered). A safe spot beyond clearance + spacing from the gap would
	# be a second, disconnected safe place (e.g. a blocker shadow): that is the failure.
	var rim_limit := clear + pattern.spacing
	var uncovered := 0
	var far_uncovered := 0
	var rim_extent := 0.0
	var unsafe_gap := 0
	var invalid_gap := 0
	var samples := 0
	var walls := pattern.gap_sequence.size() + pattern.teaching_walls - 1
	for w in walls:
		var points := pattern.build(w)
		var gap := pattern.gap_rect(w)
		for gx in 5:
			for gy in 5:
				var c := gap.position + gap.size * Vector2(gx / 4.0, gy / 4.0)
				for z in core_zs:
					if space.hull_overlaps(Vector3(c.x - off.x, c.y - off.y, z - off.z), player.hull): invalid_gap += 1
				if _nearest(points, c) < clear: unsafe_gap += 1
		for z in core_zs:
			var live := PackedVector2Array()
			for p in points:
				if space.segment_blocked(Vector3(p.x, p.y, cfg.wall_form_z), Vector3(p.x, p.y, z), cfg.round_radius) < 0.0: live.append(p)
			var y := pattern.region.position.y
			while y <= pattern.region.end.y + 0.001:
				var x := pattern.region.position.x
				while x <= pattern.region.end.x + 0.001:
					var c := Vector2(minf(x, pattern.region.end.x), minf(y, pattern.region.end.y))
					if not gap.has_point(c) and not space.hull_overlaps(Vector3(c.x - off.x, c.y - off.y, z - off.z), player.hull):
						samples += 1
						if _nearest(live, c) >= clear:
							uncovered += 1
							var d := GapWallPattern.distance_to_rect(c, gap)
							rim_extent = maxf(rim_extent, d)
							if d > rim_limit: far_uncovered += 1
					x += 0.6
				y += 0.6
	check(invalid_gap == 0, "A5 every gap is a legal hull position (ridge respected)", invalid_gap)
	check(unsafe_gap == 0, "A5 the core is safe anywhere inside the gap", unsafe_gap)
	check(far_uncovered == 0, "A5 the only safe place is the gap and its rim (no blocker shadow or edge refuge)", "%d safe samples, rim reaches %.2f m past the gap (limit %.2f), %d beyond, of %d samples" % [uncovered, rim_extent, rim_limit, far_uncovered, samples])
	var front: float = core_zs[1]
	var reaction_static: float = cfg.wall_telegraph + (cfg.wall_form_z - clear - front) / cfg.wall_speed
	check(reaction_static >= 1.2, "A5 warning to first possible hit (player waiting at the front)", "%.2f s" % reaction_static)
	var speeds := Vector2(player.lateral_speed, player.vertical_speed)
	var worst_first := INF
	var y := pattern.region.position.y
	while y <= pattern.region.end.y:
		var x := pattern.region.position.x
		while x <= pattern.region.end.x:
			var need := GapWallPattern.travel_time(Vector2(x, y), pattern.gap_rect(0), speeds, 0.25)
			worst_first = minf(worst_first, cfg.first_wall_delay + reaction_static - need)
			x += 1.0
		y += 1.0
	check(worst_first > 0.3, "A5 first wall reachable from anywhere without dashing", "worst margin %.2f s" % worst_first)
	var worst_next := INF
	var worst_any := INF
	for w in range(1, walls + 2):
		var need_seq := GapWallPattern.travel_time(pattern.gap_center(w - 1), pattern.gap_rect(w), speeds, 0.25)
		worst_next = minf(worst_next, cfg.wall_interval_late - need_seq)
		var corner_need := 0.0
		for corner in [pattern.region.position, pattern.region.end, Vector2(pattern.region.position.x, pattern.region.end.y), Vector2(pattern.region.end.x, pattern.region.position.y)]:
			corner_need = maxf(corner_need, GapWallPattern.travel_time(corner, pattern.gap_rect(w), speeds, 0.25))
		worst_any = minf(worst_any, cfg.wall_interval_late - corner_need)
	check(worst_next > 0.5, "A5 gap to next gap reachable at the late (fastest) rhythm", "worst margin %.2f s" % worst_next)
	check(worst_any > 0.0, "A5 next gap reachable even from the far corners at the late rhythm", "worst margin %.2f s" % worst_any)
	var field := BulletField3D.new()
	var crossing: float = (cfg.wall_form_z - field.kill_z) / cfg.wall_speed
	check(field.kill_z < cfg.arena.position.z - 10.0 and crossing < field.max_life, "A5 walls cross the whole depth: backing off only delays them", "%.1f s to kill depth" % crossing)
	field.free()
	var common := pattern.gap_rect(pattern.teaching_walls)
	for w in range(pattern.teaching_walls, walls): common = common.intersection(pattern.gap_rect(w))
	check(not common.has_area(), "A5 no single spot is inside every rotating gap")
	results["A5 wall facts"] = {"ok": true, "detail": "rounds/wall %d, region %s, clearance %.2f" % [pattern.build(0).size(), str(pattern.region), clear]}

func _nearest(points: PackedVector2Array, c: Vector2) -> float:
	var best := INF
	for p in points: best = minf(best, p.distance_to(c))
	return best

func _params(player: CombatPlayer3D, cfg) -> void:
	var gun := CombatGun3D.new()
	var camera := CombatCamera3D.new()
	var enemy := CombatEnemy3D.new()
	var field := BulletField3D.new()
	var table := {}
	for pair in [["scene", cfg], ["player", player], ["camera", camera], ["gun", gun], ["enemy", enemy], ["enemy_rounds", field]]:
		var values := {}
		for prop in pair[1].get_property_list():
			if prop.usage & PROPERTY_USAGE_SCRIPT_VARIABLE and prop.usage & PROPERTY_USAGE_STORAGE:
				values[prop.name] = var_to_str(pair[1].get(prop.name))
		table[pair[0]] = values
	table["hull"] = var_to_str(player.hull)
	results["parameters"] = {"ok": true, "detail": JSON.stringify(table)}
	for node in [gun, camera, enemy, field]: node.free()
