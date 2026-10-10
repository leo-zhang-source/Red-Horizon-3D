extends RefCounted
## Engine-independent combat state. Vector2.y is screen-up (rendered as world -Z).
## All damage uses this plane. Presentation never controls hitboxes or timers.
const Config = preload("res://战斗/传统弹幕/classic_config.gd")
var config = Config.new()
var state := "ready"
var paused := false
var wave := 0
var elapsed := 0.0
var transition := 0.0
var player := Vector2.ZERO
var player_previous := Vector2.ZERO
var movement := Vector2.ZERO
var hp := 6
var damage_taken := 0
var invincible := 0.0
var dodge_cd := 0.0
var roll_left := 0.0
var shield_direction := Vector2.DOWN
var shield_left := 0.0
var score := 0
var enemies: Array[Dictionary] = []
var bullets: Array[Dictionary] = []
var beams: Array[Dictionary] = []
var events: Array[Dictionary] = []
var boss: Dictionary = {}
var saw: Dictionary = {}
var result: Dictionary = {}
var context: Dictionary = {}
var diagnostic := false
var test_invincible := false
var rng := RandomNumberGenerator.new()
var next_id := 0
var main_cd := 0.0
var side_cd := 0.0
var dive_cd := 0.0
var reaper_spawn_cd := 0.0
var reapers_spawned := 0
var max_wave := 3
var peak_bullets := 0
var dropped_bullets := 0
var hostile_spawned := 0

func reset(options: Dictionary = {}) -> void:
	context = options.duplicate(true)
	rng.seed = int(options.get("seed", 713))
	max_wave = clampi(int(options.get("last_wave", 3)), 1, 3)
	test_invincible = bool(options.get("test_invincible", false))
	diagnostic = bool(options.get("diagnostic", false)) or max_wave != 3 or test_invincible
	state = "ready"
	paused = false
	wave = 0
	elapsed = 0.0
	transition = 0.0
	player = Vector2(0, -config.field_size.y * 0.28)
	player_previous = player
	movement = Vector2.ZERO
	hp = config.shields + 1
	damage_taken = 0
	invincible = 0.0
	dodge_cd = 0.0
	roll_left = 0.0
	shield_left = 0.0
	score = 0
	enemies.clear()
	bullets.clear()
	beams.clear()
	events.clear()
	boss.clear()
	saw.clear()
	result.clear()
	next_id = 0
	main_cd = 0.0
	side_cd = 0.0
	peak_bullets = 0
	dropped_bullets = 0
	hostile_spawned = 0

func start() -> bool:
	if state != "ready": return false
	state = "fight"
	transition = 5.0
	events.append({"type": "start"})
	return true

func dodge() -> bool:
	if state != "fight" or paused or dodge_cd > 0: return false
	dodge_cd = config.dodge_cooldown
	roll_left = config.dodge_invincible
	invincible = maxf(invincible, config.dodge_invincible)
	events.append({"type": "dodge"})
	return true

func damage(origin: Vector2) -> bool:
	if state != "fight" or invincible > 0: return false
	if test_invincible:
		shield_left = 0.2
		shield_direction = (origin - player).normalized()
		return true # Consume contacting rounds without health loss or fake damage.
	hp -= 1
	damage_taken += 1
	invincible = config.hit_invincible
	shield_left = config.hit_invincible
	shield_direction = (origin - player).normalized()
	events.append({"type": "hit", "at": player})
	if hp <= 0: finish("defeat")
	return true

func finish(outcome: String) -> void:
	if state != "fight": return
	state = outcome
	paused = false
	var bonus := int(round((config.time_par - elapsed) * config.time_points_per_second)) if outcome == "victory" else 0
	var total := score + bonus
	var rank := "C"
	if total >= config.rank_s: rank = "S"
	elif total >= config.rank_a: rank = "A"
	elif total >= config.rank_b: rank = "B"
	result = {"schema_version": 1, "mode": "classic_shmup", "version": "v03", "mission_id": str(context.get("mission_id", "standalone")), "outcome": outcome, "wave": wave, "kill_score": score, "time_bonus": bonus, "score": total, "elapsed_seconds": elapsed, "rank": rank, "perfect": damage_taken == 0, "remaining_health": hp, "diagnostic": diagnostic, "test_invincible": test_invincible, "seed": rng.seed}
	bullets.clear()
	beams.clear()
	events.append({"type": "finished", "result": result.duplicate(true)})

func mark_diagnostic() -> void:
	diagnostic = true

func step(dt: float, intent: Vector2) -> void:
	if state != "fight" or paused or dt <= 0: return
	elapsed += dt
	player_previous = player
	movement = intent.limit_length()
	invincible = maxf(0, invincible - dt)
	dodge_cd = maxf(0, dodge_cd - dt)
	roll_left = maxf(0, roll_left - dt)
	shield_left = maxf(0, shield_left - dt)
	player += movement * config.player_speed * dt
	var limit: Vector2 = config.field_size * 0.5 - config.player_margin
	player = player.clamp(-limit, limit)
	_block_boss()
	main_cd -= dt
	side_cd -= dt
	if main_cd <= 0:
		main_cd += config.main_interval
		spawn_bullet(player + Vector2(0, 3.4), Vector2(0, config.shot_speed), false, 0.22)
		events.append({"type": "shot"})
	if side_cd <= 0:
		side_cd += config.side_interval
		for x in [-1.1, 1.1]: spawn_bullet(player + Vector2(x, 2.0), Vector2(0, config.shot_speed), false, 0.2)
	beams.clear()
	if transition > 0:
		transition -= dt
		if transition <= 0: spawn_wave(wave + 1)
	_update_enemies(dt)
	_update_saw(dt)
	_update_boss(dt)
	_update_bullets(dt)
	if state != "fight": return
	for beam in beams:
		if beam.active and segment_distance(player, beam.a, beam.b) <= beam.width + config.hurt_half.x:
			damage(beam.a)
			if state != "fight": return
	if transition <= 0 and wave > 0 and boss.is_empty() and enemies.is_empty() and (wave != 2 or reapers_spawned == 3):
		if wave >= max_wave: finish("victory")
		else:
			transition = 5.0 if wave == 1 else 2.5
			saw.clear()

func spawn_wave(number: int) -> void:
	wave = number
	transition = 0.0
	events.append({"type": "wave", "wave": wave})
	if wave == 1:
		for i in range(5):
			var home := Vector2((i - 2) * 10.0, 7.6 + absf(i - 2) * 4.6)
			_add_enemy("skimmer", home + Vector2(0, 10), home, i * 1.2)
		dive_cd = config.dive_interval
	elif wave == 2:
		reapers_spawned = 0
		reaper_spawn_cd = 0.0
		_begin_saw()
	elif wave == 3:
		boss = {"p": Vector2(0, config.field_size.y * 0.5 + 12), "previous": Vector2.ZERO, "phase": "entry", "hp": config.body_hp, "core_hp": config.core_hp, "turrets": [config.turret_hp, config.turret_hp, config.turret_hp, config.turret_hp], "time": 0.0, "ring_cd": 0.0, "ring_angle": 0.0, "gun_cd": 2.2, "gun_left": 6, "laser_phase": "idle", "laser_t": 0.0, "laser_dir": 1.0, "angle": 0.0, "flash": 0.0}

func _add_enemy(kind: String, p: Vector2, home: Vector2, phase: float) -> void:
	next_id += 1
	var e := {"id": next_id, "kind": kind, "p": p, "previous": p, "home": home, "phase_offset": phase, "hp": config.skimmer_hp if kind == "skimmer" else config.reaper_hp, "state": "entry" if kind == "skimmer" else "run", "t": 0.0, "cd": config.skimmer_interval, "dir": Vector2.DOWN, "target": Vector2.ZERO, "attack": "idle", "attack_t": 0.0, "flash": 0.0}
	if kind == "reaper": _reaper_run(e)
	enemies.append(e)

func _reaper_run(e: Dictionary) -> void:
	var side := -1.0 if rng.randf() < 0.5 else 1.0
	var half: Vector2 = config.field_size * 0.5
	e.p = Vector2(side * (half.x + 10), rng.randf_range(half.y * 0.15, half.y - 3))
	e.target = Vector2(-side * (half.x + 10), rng.randf_range(half.y * 0.15, half.y - 3))
	e.dir = (e.target - e.p).normalized()
	e.previous = e.p
	e.state = "run"
	e.attack = "idle"
	e.attack_t = 0.0

func _update_enemies(dt: float) -> void:
	if wave == 2 and reapers_spawned < 3:
		reaper_spawn_cd -= dt
		if reaper_spawn_cd <= 0:
			_add_enemy("reaper", Vector2.ZERO, Vector2.ZERO, 0)
			reapers_spawned += 1
			reaper_spawn_cd = 0.5
	if wave == 1:
		dive_cd -= dt
		if dive_cd <= 0:
			dive_cd += config.dive_interval
			var candidates := enemies.filter(func(e): return e.state == "hover")
			if not candidates.is_empty():
				var chosen: Dictionary = candidates[rng.randi_range(0, candidates.size() - 1)]
				chosen.state = "aim"
				chosen.t = 0.0
	for e in enemies:
		e.previous = e.p
		e.t += dt
		e.flash = maxf(0, e.flash - dt)
		if e.kind == "skimmer":
			match e.state:
				"entry":
					e.p = e.p.move_toward(e.home, 7.0 * dt)
					if e.p.is_equal_approx(e.home):
						e.state = "hover"
						e.t = 0.0
				"hover":
					e.p = e.home + Vector2(sin(e.t * 1.7 + e.phase_offset) * 3.6 * minf(e.t / 2, 1), sin(e.t) * 1.0)
					e.cd -= dt
					if e.cd <= 0:
						e.cd += config.skimmer_interval
						for x in [-1.0, 0.0, 1.0]: spawn_bullet(e.p + Vector2(x, -1.8), Vector2(0, -config.skimmer_bullet_speed), true, 0.32)
				"aim":
					e.dir = (player - e.p).normalized()
					if e.t >= 0.5:
						e.target = player + e.dir * 3.6
						e.state = "dive"
				"dive":
					e.p = e.p.move_toward(e.target, 40 * dt)
					if e.p.is_equal_approx(e.target): e.state = "return"
				"return":
					e.p = e.p.move_toward(e.home, 24 * dt)
					if e.p.is_equal_approx(e.home):
						e.state = "hover"
						e.t = 0.0
		else:
			if e.state == "wait":
				if e.t >= 3.0: _reaper_run(e)
			else:
				e.p += e.dir * config.reaper_speed * dt
				if (e.target - e.p).dot(e.dir) <= 0:
					e.state = "wait"
					e.t = 0.0
					e.attack = "idle"
				if absf(e.p.x) <= config.field_size.x * 0.5:
					_update_reaper_attack(e, dt)
		if swept_box(e.previous - player_previous, e.p - player, Vector2(1.8, 1.8) + config.hurt_half) >= 0:
			damage(e.p)
			if state != "fight": return

func _update_reaper_attack(e: Dictionary, dt: float) -> void:
	e.attack_t += dt
	match e.attack:
		"idle":
			e.attack = "aim"
			e.attack_t = 0.0
			e.locked = player
		"aim":
			e.locked = player
			if e.attack_t >= config.reaper_lock:
				e.attack = "warn"
				e.attack_t = 0.0
		"warn":
			if e.attack_t >= config.reaper_warn:
				e.attack = "fire"
				e.attack_t = 0.0
				events.append({"type": "laser"})
		"fire":
			if e.attack_t >= config.reaper_beam: e.attack = "done"
	if e.attack in ["aim", "warn", "fire"]:
		var direction: Vector2 = (e.locked - e.p).normalized()
		beams.append({"a": e.p, "b": e.p + direction * 110, "width": config.reaper_half_width, "active": e.attack == "fire"})

func _begin_saw() -> void:
	var side := -1.0 if rng.randf() < 0.5 else 1.0
	var z := clampf(player.y, -config.field_size.y * 0.5 + 6, config.field_size.y * 0.5 - 6)
	var rest := Vector2(side * (config.field_size.x * 0.5 + 6), z)
	saw = {"side": side, "p": rest, "previous": rest, "rest": rest, "target": Vector2(-side * config.field_size.x * 0.12, z), "phase": "warn", "t": 0.0, "cycle": 0.0}

func _update_saw(dt: float) -> void:
	if saw.is_empty(): return
	saw.previous = saw.p
	saw.t += dt
	saw.cycle += dt
	match saw.phase:
		"warn":
			if saw.t >= config.saw_warn:
				saw.phase = "thrust"
				saw.t = 0.0
		"thrust":
			saw.p = saw.p.move_toward(saw.target, 100 * dt)
			if saw.p.is_equal_approx(saw.target):
				saw.phase = "hold"
				saw.t = 0.0
		"hold":
			if saw.t >= 0.2: saw.phase = "retract"
		"retract":
			saw.p = saw.p.move_toward(saw.rest, 70 * dt)
			if saw.p.is_equal_approx(saw.rest): saw.phase = "wait"
		"wait":
			if saw.cycle >= config.saw_interval: _begin_saw()
	if saw.phase in ["thrust", "hold", "retract"]:
		if segment_distance(Vector2.ZERO, saw.previous - player_previous, saw.p - player) <= config.saw_radius + config.hurt_half.x:
			damage(saw.p)

func turret_position(index: int) -> Vector2:
	return boss.p + [Vector2(-9, -2), Vector2(-4.5, -4.5), Vector2(4.5, -4.5), Vector2(9, -2)][index]

func _update_boss(dt: float) -> void:
	if boss.is_empty() or state != "fight": return
	boss.previous = boss.p
	boss.flash = maxf(0, boss.flash - dt)
	if boss.phase == "entry":
		boss.p = boss.p.move_toward(Vector2(0, 10.6), 4.6 * dt)
		if boss.p.is_equal_approx(Vector2(0, 10.6)): boss.phase = "turrets"
		return
	boss.time += dt
	if boss.phase == "body":
		boss.p.x = move_toward(boss.p.x, 0, 7 * dt)
		return
	boss.p.x = sin(boss.time * 0.3) * minf(13, config.field_size.x * 0.5 - 14)
	boss.ring_cd -= dt
	if boss.ring_cd <= 0:
		boss.ring_cd += config.ring_interval
		for i in range(config.ring_count):
			var angle: float = boss.ring_angle + TAU * i / config.ring_count
			spawn_bullet(boss.p, Vector2(cos(angle), sin(angle)) * config.ring_speed, true, 0.3)
		boss.ring_angle += deg_to_rad(20)
	if boss.phase == "turrets":
		boss.gun_cd -= dt
		if boss.gun_cd <= 0:
			for i in range(4):
				if boss.turrets[i] <= 0: continue
				for offset in [-0.35, 0.35]:
					var origin := turret_position(i) + Vector2(offset, -1.0)
					var direction := (player - origin).normalized().rotated(deg_to_rad(rng.randf_range(-7, 7)))
					spawn_bullet(origin, direction * config.gun_speed, true, 0.23)
			boss.gun_left -= 1
			boss.gun_cd = 0.09 if boss.gun_left > 0 else 2.2
			if boss.gun_left <= 0: boss.gun_left = 6
	elif boss.phase == "core":
		boss.laser_t += dt
		match boss.laser_phase:
			"idle":
				boss.angle = lerpf(boss.angle, 0.0, minf(dt * 6.0, 1.0))
				if boss.laser_t >= config.laser_cooldown:
					boss.laser_phase = "warn"
					boss.laser_t = 0.0
					boss.laser_dir = -1.0 if rng.randf() < 0.5 else 1.0
			"warn":
				boss.angle = -boss.laser_dir * PI / 4
				if boss.laser_t >= config.laser_warn:
					boss.laser_phase = "sweep"
					boss.laser_t = 0.0
					events.append({"type": "laser"})
			"sweep":
				boss.angle = lerpf(-boss.laser_dir * PI / 4, boss.laser_dir * PI / 4, clampf(boss.laser_t / config.laser_sweep, 0, 1))
				if boss.laser_t >= config.laser_sweep:
					boss.laser_phase = "idle"
					boss.laser_t = 0.0
		if boss.laser_phase in ["warn", "sweep"]:
			beams.append({"a": boss.p, "b": boss.p + Vector2.DOWN.rotated(boss.angle) * 110, "width": config.laser_half_width, "active": boss.laser_phase == "sweep"})

func _block_boss() -> void:
	if boss.is_empty(): return
	var angle: float = boss.angle if boss.phase == "core" else 0.0
	var relative: Vector2 = (player - boss.p).rotated(-angle)
	var half: Vector2 = Vector2(12.5, 5.0) + config.player_margin * 0.65
	if absf(relative.x) < half.x and absf(relative.y) < half.y:
		if half.x - absf(relative.x) < half.y - absf(relative.y): relative.x = (1 if relative.x >= 0 else -1) * half.x
		else: relative.y = (1 if relative.y >= 0 else -1) * half.y
		player = boss.p + relative.rotated(angle)
		damage(boss.p)

func spawn_bullet(at: Vector2, velocity: Vector2, hostile: bool, radius: float) -> void:
	if bullets.size() >= config.bullet_capacity:
		dropped_bullets += 1
		return
	bullets.append({"p": at, "v": velocity, "hostile": hostile, "r": radius, "age": 0.0})
	if hostile: hostile_spawned += 1
	peak_bullets = maxi(peak_bullets, bullets.size())

func _update_bullets(dt: float) -> void:
	for index in range(bullets.size() - 1, -1, -1):
		if state != "fight": return
		var b: Dictionary = bullets[index]
		var p0: Vector2 = b.p
		var p1: Vector2 = p0 + b.v * dt
		b.p = p1
		b.age += dt
		var remove := false
		if b.hostile:
			if shield_left > 0 and (p1 - player).normalized().dot(shield_direction) >= 0.5 and segment_distance(player, p0, p1) < 4.0:
				remove = true
			elif swept_box(p0 - player_previous, p1 - player, config.hurt_half + Vector2.ONE * b.r) >= 0:
				remove = damage(p0)
		else:
			remove = _hit_enemy(p0, p1, b.r)
		if state != "fight": return
		if absf(p1.x) > config.field_size.x * 0.5 + 25 or absf(p1.y) > config.field_size.y * 0.5 + 25 or b.age > 12: remove = true
		if remove: bullets.remove_at(index)

func _hit_enemy(p0: Vector2, p1: Vector2, radius: float) -> bool:
	var nearest := 2.0
	var target := -1
	for i in range(enemies.size()):
		var e: Dictionary = enemies[i]
		var t := swept_box(p0 - e.previous, p1 - e.p, Vector2(2.0, 1.6) + Vector2.ONE * radius)
		if t >= 0 and t < nearest:
			nearest = t
			target = i
	if target >= 0:
		var e: Dictionary = enemies[target]
		e.hp -= 1
		e.flash = 0.1
		if e.hp <= 0:
			score += 200 if e.kind == "skimmer" else 500
			events.append({"type": "explosion", "at": e.p})
			enemies.remove_at(target)
		return true
	return hit_boss(p0, p1, radius)

func hit_boss(p0: Vector2, p1: Vector2, radius: float) -> bool:
	if boss.is_empty(): return false
	if boss.phase == "turrets":
		var nearest := 2.0
		var index := -1
		var corridor := false
		for i in range(4):
			if boss.turrets[i] <= 0: continue
			var at := turret_position(i)
			if absf(p1.x - at.x) <= 2.0 + radius: corridor = true
			var t := swept_box(p0 - (at + boss.previous - boss.p), p1 - at, Vector2(2, 1.6) + Vector2.ONE * radius)
			if t >= 0 and t < nearest:
				nearest = t
				index = i
		if index >= 0:
			boss.turrets[index] -= 1
			boss.flash = 0.08
			if boss.turrets[index] <= 0:
				score += 200 # .tscn override
				events.append({"type": "explosion", "at": turret_position(index)})
				if boss.turrets.all(func(value): return value <= 0): boss.phase = "core"
			return true
		if corridor: return false
	elif boss.phase == "core":
		if swept_box(p0 - boss.previous, p1 - boss.p, Vector2(2.2, 2.2) + Vector2.ONE * radius) >= 0:
			boss.core_hp -= 1
			boss.flash = 0.08
			if boss.core_hp <= 0:
				score += 1000
				boss.phase = "body"
				boss.laser_phase = "idle"
				beams.clear()
				events.append({"type": "explosion", "at": boss.p})
			return true
		if absf(p1.x - boss.p.x) <= 2.2 + radius: return false
	var angle: float = boss.angle if boss.phase == "core" else 0.0
	var contact := swept_box((p0 - boss.previous).rotated(-angle), (p1 - boss.p).rotated(-angle), Vector2(12.5, 5) + Vector2.ONE * radius) >= 0
	if contact:
		boss.flash = 0.08
		if boss.phase == "body":
			boss.hp -= 1
			if boss.hp <= 0:
				score += 10000
				events.append({"type": "explosion", "at": boss.p})
				finish("victory")
	return contact

static func segment_distance(point: Vector2, a: Vector2, b: Vector2) -> float:
	var v := b - a
	var t := clampf((point - a).dot(v) / maxf(v.length_squared(), 0.00001), 0, 1)
	return point.distance_to(a + v * t)

static func swept_box(a: Vector2, b: Vector2, half: Vector2) -> float:
	var low := 0.0
	var high := 1.0
	var d := b - a
	for axis in range(2):
		if absf(d[axis]) < 0.000001:
			if absf(a[axis]) > half[axis]: return -1.0
		else:
			var enter := (-half[axis] - a[axis]) / d[axis]
			var leave := (half[axis] - a[axis]) / d[axis]
			low = maxf(low, minf(enter, leave))
			high = minf(high, maxf(enter, leave))
			if low > high: return -1.0
	return low
