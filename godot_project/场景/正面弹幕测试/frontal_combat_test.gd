extends Node3D
## Stage 6 frontal bullet-hell test range (open this scene and press F6). Organises one match:
## gunship motion, muzzle bursts, HUD, pause and restart. Reusable movement / camera / cannon /
## enemy-round code lives in res://战斗/. Not connected to the hangar or cruise flow; F5 still
## opens the hangar.

enum State { READY, FIGHT, WON, LOST }
const STATE_NAMES := ["准备", "战斗", "胜利", "失败"]
const MOTION_NAMES := ["自动（先静止后横移）", "静止", "横移"]

@export_group("Arena")
@export var arena := AABB(Vector3(-90, 4, -15), Vector3(180, 40, 100)) ## Vertical limits; X/Z use the front arc.
@export var spawn := Vector3(0, 17, -2)
@export var arc_radius := 72.0
@export_group("Gunship")
@export var enemy_home := Vector3(0, 21, 70)

@onready var dressing: CombatArenaDressing = $Dressing
@onready var player: CombatPlayer3D = $Player
@onready var camera: CombatCamera3D = $CombatCamera
@onready var gun: CombatGun3D = $Gun
@onready var rounds: BulletField3D = $EnemyRounds
@onready var enemy: CombatEnemy3D = $Enemy
@onready var fx: Node3D = $FX
@onready var hud: CombatHud = $HUD

var space: CombatSpace3D
var pattern := EnemyFirePattern.new()
var state := State.READY
var paused := false
var fight_time := 0.0
var result_count := 0 ## Results declared in the current match (must stay 0 or 1).
var results_total := 0
var restarts := 0
var trigger_latched := true ## Fire is ignored until the button is released (after start/resume).
var hurt := 0.0
var show_perf := false
var drive_externally := false ## Validation drives simulate() itself.
var bot := Callable() ## Optional scripted input for validation: func(delta) -> Dictionary.
var frame_ms := PackedFloat32Array()
var peak_rounds := 0
var last_summary := {}
var result_frame_ms := PackedFloat32Array()
var frame_samples_total := 0
var frame_samples_dropped := 0
var diagnostic_used := false
var sample_events: Array[Dictionary] = []
var sample_event_overflow := 0
var _last_frame_usec := 0
var _previous_frame_phase := -1
var _result_capture := false
var _result_capture_age := 0.0
var _save_sequence := 0
var _session_id := "%s_%d_%d" % [Time.get_datetime_string_from_system().replace(":", ""), OS.get_process_id(), Time.get_ticks_usec()]
var last_perf_path := ""
const FRAME_LIMIT := 72000

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for child in get_children():
		if child != hud: child.process_mode = Node.PROCESS_MODE_PAUSABLE
	CombatInput.register()
	space = CombatSpace3D.new(arena, 0.0)
	player.orbit_center = enemy_home
	player.orbit_radius = arc_radius
	dressing.configure(space, enemy_home, arc_radius)
	player.configure(space, Ares07Visual.build())
	var limits := space.origin_limits(player.hull)
	rounds.arena_center = enemy_home
	rounds.arena_radius = arc_radius
	rounds.configure(space)
	enemy.home = enemy_home
	gun.configure(camera, player, space)
	gun.targets = [enemy]
	gun.aim_plane_point = enemy_home
	gun.round_hit.connect(_on_round_hit)
	gun.round_blocked.connect(func(point: Vector3): _flash(point, Color(1.0, 0.6, 0.3), 0.5, 0.15))
	enemy.destroyed_now.connect(_on_enemy_destroyed)
	player.damaged.connect(_on_player_damaged)
	hud.resume_button().pressed.connect(_toggle_pause)
	var core_center := limits.get_center() + player.core_offset
	player.reset(spawn)
	camera.configure(player, core_center)
	camera.make_current()
	reset_match()
	rounds.warm_up()
	_flash(Vector3(0, -50, 60), Color(1, 1, 1, 0), 0.1, 0.3) # Compile the flash material early too.

func _exit_tree() -> void:
	if not drive_externally and (state == State.FIGHT or _result_capture): save_perf("scene_exit")
	CombatInput.unregister()
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func reset_match() -> void:
	# Keep an interrupted attempt before wiping it. Never mix attempts or READY/paused time.
	if not drive_externally and (state == State.FIGHT or _result_capture): save_perf("restart")
	state = State.READY
	paused = false
	get_tree().paused = false
	fight_time = 0.0
	pattern.reset()
	result_count = 0
	hurt = 0.0
	trigger_latched = true
	frame_ms.clear()
	result_frame_ms.clear()
	frame_samples_total = 0
	frame_samples_dropped = 0
	peak_rounds = 0
	last_summary = {}
	diagnostic_used = false
	sample_events.clear()
	sample_event_overflow = 0
	_result_capture = false
	_result_capture_age = 0.0
	_reset_frame_clock()
	player.reset(spawn)
	enemy.reset()
	enemy.set_weapon_glow(0.0)
	rounds.clear()
	rounds.reset_stats()
	gun.reset()
	camera.snap()
	for flash in fx.get_children(): flash.queue_free()
	restarts += 1
	_apply_mouse_mode()
	_refresh_hud()

func start_fight() -> void:
	if state != State.READY: return
	state = State.FIGHT
	trigger_latched = true
	_reset_frame_clock()
	diagnostic_used = player.invincible or enemy.motion_mode != CombatEnemy3D.Motion.AUTO or bot.is_valid() or drive_externally
	_note_event("start")

func _apply_mouse_mode() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if paused else Input.MOUSE_MODE_CONFINED_HIDDEN

func _toggle_pause() -> void:
	paused = not paused
	get_tree().paused = paused
	trigger_latched = true # Resuming never fires until the button is released.
	_reset_frame_clock()
	if state == State.FIGHT: _note_event("pause" if paused else "resume")
	_apply_mouse_mode()
	_refresh_hud()

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("combat_pause"):
		_toggle_pause()
	elif event.is_action_pressed("combat_restart"):
		reset_match()
	elif paused:
		return
	elif state == State.READY and (event.is_action_pressed("combat_start") or event.is_action_pressed("combat_fire")):
		start_fight()
	elif event is InputEventKey and event.pressed and not event.echo:
		# Number keys, not F-keys: on a Mac F3/F4 are Mission Control/Launchpad without fn, and
		# F-keys overlap Godot's run/stop shortcuts.
		match event.physical_keycode:
			KEY_1:
				player.invincible = not player.invincible
				if state == State.FIGHT and player.invincible: diagnostic_used = true
			KEY_2:
				enemy.motion_mode = (enemy.motion_mode + 1) % 3 as CombatEnemy3D.Motion
				if state == State.FIGHT: diagnostic_used = true
			KEY_3: show_perf = not show_perf
			KEY_4: save_perf("manual")

func _process(delta: float) -> void:
	if drive_externally: return
	_sample_frame_clock()
	if paused:
		_refresh_hud()
		return
	var input := {}
	if bot.is_valid(): input = bot.call(delta)
	else:
		input = {
			"move": CombatInput.move_intent(),
			"fire": Input.is_action_pressed("combat_fire"),
			"dash": Input.is_action_just_pressed("combat_dash"),
			"cursor": get_viewport().get_mouse_position(),
		}
	simulate(delta, input)
	# Include the destruction effect in a separate one-second window before saving. Ending
	# the match inside _tick must not erase the last bullet peak or omit the final expensive frame.
	if _result_capture and state in [State.WON, State.LOST]:
		_result_capture_age += delta
		if _result_capture_age >= 1.0:
			save_perf("match_end")
			_result_capture = false

## One frame of the match. Long frames are split into <= 1/60 s ticks (bounded at 0.1 s).
func simulate(delta: float, input: Dictionary) -> void:
	if paused: return
	var dt := minf(delta, 0.1)
	var count := maxi(1, ceili(dt / (1.0 / 60.0)))
	for i in count: _tick(dt / count, input, i == 0)
	camera.step(dt)
	gun.update_aim(input.get("cursor", Vector2.ZERO))
	dressing.update_edges(player.edge_margins())
	hurt = maxf(0.0, hurt - dt * 2.5)
	peak_rounds = maxi(peak_rounds, rounds.count)
	_refresh_hud()

func _tick(h: float, input: Dictionary, first: bool) -> void:
	var fighting := state == State.FIGHT
	var move: Vector3 = input.get("move", Vector3.ZERO)
	var dash: bool = input.get("dash", false) and first
	if state == State.LOST:
		move = Vector3.ZERO
		dash = false
	var dash_uses_before := player.dash.uses
	player.step(h, move, dash)
	if fighting:
		diagnostic_used = diagnostic_used or player.invincible or enemy.motion_mode != CombatEnemy3D.Motion.AUTO or bot.is_valid() or drive_externally
		if player.dash.uses > dash_uses_before:
			_note_event("dash")
		fight_time += h
		enemy.step(h, player.core_position())
		var prior_salvos := pattern.salvos
		pattern.step(h, enemy, player, rounds)
		if pattern.salvos > prior_salvos: _note_event("salvo")
		peak_rounds = maxi(peak_rounds, rounds.count)
		rounds.step(h, player.core_before, player.core_position(), player.core_radius, player.take_hit)
	gun.update_aim(input.get("cursor", Vector2.ZERO))
	var fire: bool = input.get("fire", false)
	if not fire: trigger_latched = false
	gun.step(h, fire and fighting and not trigger_latched)
	_resolve()

## The player must be alive to win: if both go down in the same tick, it is a loss.
func _resolve() -> void:
	if state != State.FIGHT: return
	if player.hp <= 0: _finish(State.LOST)
	elif not enemy.alive(): _finish(State.WON)

func _finish(result: State) -> void:
	state = result
	result_count += 1
	results_total += 1
	rounds.clear() # No new attacks or damage after the result.
	gun.count = 0
	last_summary = _match_summary()
	_note_event("result")
	_result_capture = true
	_result_capture_age = 0.0

func _on_round_hit(point: Vector3, killed: bool) -> void:
	if not killed: _flash(point, Color(1.0, 0.8, 0.4), 0.8, 0.12)

func _on_enemy_destroyed(point: Vector3) -> void:
	var centre := enemy.position
	_flash(centre, Color(1.0, 0.75, 0.4), 16.0, 0.9)
	_flash(centre + Vector3(-6, 1, 0), Color(1.0, 0.5, 0.2), 9.0, 0.7)
	_flash(centre + Vector3(6, -1, 0), Color(1.0, 0.5, 0.2), 9.0, 0.8)
	_flash(point, Color(1, 1, 1), 5.0, 0.3)

func _on_player_damaged(_hp: int) -> void:
	if state == State.FIGHT: _note_event("hit")
	hurt = 1.0
	_flash(player.core_position(), Color(1.0, 0.25, 0.2), 2.5, 0.25)

## Short additive flash: grows and fades, no light, no shadow.
func _flash(point: Vector3, color: Color, size: float, duration: float) -> void:
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.albedo_color = color
	var sphere := SphereMesh.new()
	sphere.radius = 0.5
	sphere.height = 1.0
	sphere.radial_segments = 12
	sphere.rings = 6
	var node := MeshInstance3D.new()
	node.mesh = sphere
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.position = point
	node.scale = Vector3.ONE * size * 0.3
	fx.add_child(node)
	var tween := node.create_tween().set_parallel()
	tween.tween_property(node, "scale", Vector3.ONE * size, duration)
	tween.tween_property(material, "albedo_color:a", 0.0, duration)
	tween.chain().tween_callback(node.queue_free)

func _refresh_hud() -> void:
	if not is_node_ready(): return
	var data := {
		"cursor": gun.cursor, "aim_state": gun.state, "show_cursor": not paused,
		"hp": player.hp, "max_hp": player.max_hp,
		"enemy_fraction": float(enemy.hp) / float(enemy.max_hp),
		"dash_fraction": player.dash.charge_fraction(), "dash_active": player.dash.active(),
		"edges": player.edge_margins(), "hurt": hurt, "paused": paused,
		"show_bracket": gun.selected != null and enemy.alive(),
		"bracket": enemy.bracket_rect(camera) if enemy.alive() else Rect2(),
	}
	if not camera.is_position_behind(player.core_position()):
		data["core_screen"] = camera.unproject_position(player.core_position())
	if gun.state >= CombatGun3D.AimState.OUT_OF_ARC and not camera.is_position_behind(gun.gun_point):
		data["gun_screen"] = camera.unproject_position(gun.gun_point)
	data["status"] = _status_text()
	data["panel"] = _panel_text()
	data["diag"] = _diag_text()
	hud.refresh(data)

func _status_text() -> String:
	match state:
		State.READY: return "准备 · 可先试移动和冲刺，敌机不会开火"
		State.FIGHT: return "%.1f 秒 · %s · 第 %d 轮" % [fight_time, pattern.label(), pattern.salvos]
	return STATE_NAMES[state]

func _panel_text() -> String:
	if paused: return "暂停\n战斗计时已停止\nR 重开 · Esc 继续"
	match state:
		State.READY:
			return "半圆弧空战测试 · ARES-07\n\nA / D 沿弧线左右　W / S 上下\n鼠标 瞄准　按住左键 射击\nWASD + 空格 冲刺（1 格充能）\nR 重开　Esc 暂停\n\n只有机身中央的青色核心会被敌弹击中，机翼擦弹不算。\n观察敌机炮口，横移避开连射，上下穿过散射弹流。\n\n点击左键或按 Enter 开始"
		State.WON:
			return "胜利 · 靶舰已击毁\n用时 %.1f 秒 · 受击 %d 次 · 冲刺 %d 次\n\nR 重开" % [fight_time, player.hits_taken, player.dash.uses]
		State.LOST:
			return "失败 · ARES-07 被击毁\n靶舰剩余 %d%% · 坚持 %.1f 秒\n\nR 重开" % [roundi(100.0 * enemy.hp / enemy.max_hp), fight_time]
	return ""

func _diag_text() -> String:
	var lines := PackedStringArray()
	if player.invincible: lines.append("诊断：无敌已开启（数字键 1），本局不可用于验收")
	elif diagnostic_used: lines.append("本局使用过诊断设置，记录将保留此标记")
	if state == State.READY or enemy.motion_mode != CombatEnemy3D.Motion.AUTO:
		lines.append("敌机移动：%s（数字键 2 切换）" % MOTION_NAMES[enemy.motion_mode])
	if show_perf:
		var stats := frame_stats(600)
		lines.append("%.0f FPS · 平均 %.1f ms · p95 %.1f · p99 %.1f · 敌弹 %d · 己弹 %d" % [
			Engine.get_frames_per_second(), stats.avg, stats.p95, stats.p99, rounds.count, gun.count])
	if state == State.READY: lines.append("数字键：1 无敌诊断 · 2 敌机移动 · 3 性能显示 · 4 保存性能记录")
	return "\n".join(lines)

func _reset_frame_clock() -> void:
	_last_frame_usec = 0
	_previous_frame_phase = -1

## Wall-clock frame intervals, rather than bounded simulation delta. The previous frame's
## phase owns the interval, including its work. Pausing/restarting resets the clock, so a pause
## gap cannot become a slow combat frame. Script-driven tests never claim real frame timing.
func _sample_frame_clock(now_usec: int = -1) -> void:
	if now_usec < 0: now_usec = Time.get_ticks_usec()
	if _last_frame_usec > 0 and now_usec >= _last_frame_usec:
		_accept_frame_sample(float(now_usec - _last_frame_usec) / 1000.0, _previous_frame_phase)
	_last_frame_usec = now_usec
	_previous_frame_phase = -1 if paused else int(state)

func _accept_frame_sample(ms: float, phase: int) -> void:
	if phase == State.FIGHT:
		frame_samples_total += 1
		if frame_ms.size() >= FRAME_LIMIT:
			# Keep a recent window without freezing forever at the first 72000 samples.
			frame_ms = frame_ms.slice(600)
			frame_samples_dropped += 600
		frame_ms.append(ms)
	elif phase in [State.WON, State.LOST] and _result_capture:
		if result_frame_ms.size() < FRAME_LIMIT: result_frame_ms.append(ms)

func _note_event(kind: String) -> void:
	if sample_events.size() >= 2048:
		sample_event_overflow += 1
		return
	sample_events.append({"kind": kind, "fight_seconds": fight_time, "frame_sample": frame_samples_total,
		"player": [player.position.x, player.position.y, player.position.z], "hp": player.hp,
		"enemy_rounds": rounds.count})

func _match_summary() -> Dictionary:
	return {"result": STATE_NAMES[state], "time": fight_time, "hits_taken": player.hits_taken,
		"enemy_hp": enemy.hp, "salvos": pattern.salvos, "shots": gun.shots_fired, "shots_hit": gun.shots_hit,
		"dashes": player.dash.uses, "invincible_diag": player.invincible,
		"diagnostic_used": diagnostic_used, "enemy_motion_mode": enemy.motion_mode,
		"scripted": drive_externally or bot.is_valid()}

## Fight-only recent sample summary (all retained fight samples when window <= 0).
func frame_stats(window: int) -> Dictionary:
	var start := 0 if window <= 0 else maxi(0, frame_ms.size() - window)
	return _summarize_frames(frame_ms.slice(start))

func _summarize_frames(samples: PackedFloat32Array) -> Dictionary:
	if samples.is_empty(): return {"count": 0, "avg": 0.0, "p50": 0.0, "p95": 0.0, "p99": 0.0, "max": 0.0, "over_16_7ms": 0, "over_33ms": 0}
	var sorted := samples.duplicate()
	sorted.sort()
	var total := 0.0
	var over := 0
	var over_budget := 0
	for v in samples:
		total += v
		if v > 33.4: over += 1
		if v > 1000.0 / 60.0: over_budget += 1
	var pick := func(q: float) -> float: return sorted[clampi(ceili(q * sorted.size()) - 1, 0, sorted.size() - 1)]
	return {"count": samples.size(), "avg": total / samples.size(), "p50": pick.call(0.5), "p95": pick.call(0.95),
		"p99": pick.call(0.99), "max": sorted[sorted.size() - 1], "over_33ms": over, "over_16_7ms": over_budget}

## Real-run performance record in user://combat_perf/ (the user's own Godot run).
func save_perf(reason: String) -> void:
	if DisplayServer.get_name() == "headless": return
	last_perf_path = write_perf_record(perf_record(reason), "user://combat_perf")

func perf_record(reason: String) -> Dictionary:
	return {
		"schema_version": 2, "session_id": _session_id, "attempt": restarts,
		"reason": reason, "time": Time.get_datetime_string_from_system(), "godot": Engine.get_version_info().string,
		"model": OS.get_model_name(), "cpu": OS.get_processor_name(), "gpu": RenderingServer.get_video_adapter_name(),
		"os": OS.get_name(), "display_backend": DisplayServer.get_name(),
		"window": str(get_viewport().get_visible_rect().size), "physical_window": str(DisplayServer.window_get_size()),
		"window_mode": DisplayServer.window_get_mode(), "vsync": DisplayServer.window_get_vsync_mode(),
		"frames": frame_stats(0), "frame_clock": "monotonic_wall_clock_usec", "sample_scope": "recent_fight_frames_only",
		"frame_samples_total": frame_samples_total, "frame_samples_dropped": frame_samples_dropped,
		"result_frames": _summarize_frames(result_frame_ms), "result_capture_seconds": _result_capture_age,
		"peak_enemy_rounds": peak_rounds, "match": _match_summary(),
		"events": sample_events.duplicate(true), "event_overflow": sample_event_overflow,
		"settings": {"combat_revision": "arc_dogfight_v03", "bullet_speed": pattern.bullet_speed, "bullet_radius": pattern.bullet_radius,
			"arc_radius": arc_radius, "arc_half_angle": player.angle_limit,
			"core_radius": player.core_radius, "dash_distance": player.dash.distance, "dash_duration": player.dash.duration,
			"enemy_max_hp": enemy.max_hp, "camera_fov": camera.fov},
	}

## Separate writing from capture so persistence can be tested headless using synthetic data.
func write_perf_record(record: Dictionary, directory: String) -> String:
	var error := DirAccess.make_dir_recursive_absolute(directory)
	if error != OK:
		push_error("Cannot create combat performance directory: %s" % error_string(error))
		return ""
	var path := ""
	while path.is_empty() or FileAccess.file_exists(path):
		_save_sequence += 1
		path = directory.path_join("perf_%s_%06d.json" % [_session_id, _save_sequence])
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		push_error("Cannot save combat performance record: %s" % error_string(FileAccess.get_open_error()))
		return ""
	file.store_string(JSON.stringify(record, " "))
	file.close()
	return path

func snapshot() -> Dictionary:
	return {"state": state, "paused": paused, "tree_paused": get_tree().paused, "fight_time": fight_time,
		"salvos": pattern.salvos, "attack_timer": pattern.timer, "player_pos": player.position, "player_vel": player.velocity,
		"hp": player.hp, "protection": player.protection, "dash_charges": player.dash.charges,
		"dash_elapsed": player.dash.elapsed, "dash_recharge": player.dash.recharge, "enemy_hp": enemy.hp,
		"enemy_pos": enemy.position, "enemy_time": enemy.time, "enemy_rounds": rounds.count, "player_rounds": gun.count,
		"gun_cooldown": gun.cooldown, "selected": gun.selected != null, "result_count": result_count,
		"latched": trigger_latched, "hurt": hurt, "fx": fx.get_child_count()}
