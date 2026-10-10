class_name EnemyFirePattern
extends RefCounted
## Conventional muzzle fire. Aim is sampled for each shot; released bullets never home.
## Telegraph belongs to the guns, not to a prebuilt wall floating in the arena.
var bullet_speed := 30.0
var bullet_radius := 0.42
var warning_time := 0.35
var initial_delay := 1.2
var timer := 1.2
var shot_timer := 0.0
var remaining := 0
var salvos := 0
var shots := 0
var mode := 0
var warning := false
var last_origins := PackedVector3Array()

func reset() -> void:
	timer = initial_delay
	shot_timer = 0.0
	remaining = 0
	salvos = 0
	shots = 0
	mode = 0
	warning = false
	last_origins.clear()

func label() -> String:
	return "定向连射" if mode == 0 else "小扇形散射"

func step(dt: float, enemy: CombatEnemy3D, player: CombatPlayer3D, field: BulletField3D) -> bool:
	if not enemy.alive(): return false
	var emitted := false
	if remaining > 0:
		shot_timer -= dt
		if shot_timer <= 0.0:
			_emit(enemy, player, field)
			remaining -= 1
			shot_timer += 0.12 if mode == 0 else 0.24
			emitted = true
			if remaining == 0: timer = 0.7 if enemy.hp < enemy.max_hp * 0.5 else 1.0
	else:
		timer -= dt
		warning = timer <= warning_time
		if timer <= 0.0:
			mode = salvos % 2
			salvos += 1
			remaining = 7 if mode == 0 else 3
			shot_timer = 0.0
			warning = false
	enemy.set_weapon_glow(1.0 if emitted else (0.65 if warning else 0.0))
	return emitted

func _emit(enemy: CombatEnemy3D, player: CombatPlayer3D, field: BulletField3D) -> void:
	last_origins = enemy.muzzle_positions()
	# Modest lead pressures continuous strafing but still leaves time to change direction.
	var target := player.core_position() + player.world_velocity * 0.12
	for muzzle in last_origins:
		var direction := (target - muzzle).normalized()
		var pellets := 1 if mode == 0 else 5
		for i in pellets:
			var spread := 0.0 if mode == 0 else deg_to_rad((i - 2) * 4.5)
			if field.spawn(muzzle, direction.rotated(Vector3.UP, spread) * bullet_speed, bullet_radius):
				shots += 1
