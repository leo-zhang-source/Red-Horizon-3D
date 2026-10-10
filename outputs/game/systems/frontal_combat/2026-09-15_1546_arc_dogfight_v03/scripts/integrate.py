from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
p=ROOT/'godot_project/场景/正面弹幕测试/frontal_combat_test.gd';s=p.read_text()
s=s.replace('gunship motion, wall rhythm','gunship motion, muzzle bursts')
a=s.index('@export_group("Arena")');b=s.index('@onready var dressing',a)
s=s[:a]+'''@export_group("Arena")
@export var arena := AABB(Vector3(-90, 4, -15), Vector3(180, 40, 100)) ## Vertical limits; X/Z use the front arc.
@export var spawn := Vector3(0, 17, -2)
@export var arc_radius := 72.0
@export_group("Gunship")
@export var enemy_home := Vector3(0, 21, 70)

'''+s[b:]
s=s.replace('var pattern := GapWallPattern.new()','var pattern := EnemyFirePattern.new()')
s=s.replace('var wall_timer := 0.0\nvar wall_index := 0\nvar last_gap := Rect2()\n','')
s=s.replace('\tspace.blockers.append(ridge)\n\tspace.blockers.append_array(pillars)\n\tdressing.configure(space)\n\tplayer.configure(space, Ares07Visual.build())','\tplayer.orbit_center = enemy_home\n\tplayer.orbit_radius = arc_radius\n\tdressing.configure(space, enemy_home, arc_radius)\n\tplayer.configure(space, Ares07Visual.build())')
a=s.index('\tpattern.region =');b=s.index('\trounds.configure(space)',a)
s=s[:a]+s[b:]
s=s.replace('\trounds.configure(space)','\trounds.arena_center = enemy_home\n\trounds.arena_radius = arc_radius\n\trounds.configure(space)',1)
s=s.replace('gun.aim_depth_z = enemy_home.z','gun.aim_plane_point = enemy_home')
s=s.replace('\twall_timer = first_wall_delay\n\twall_index = 0\n\tlast_gap = Rect2()','\tpattern.reset()')
s=s.replace('enemy.step(h, player.core_position().y)\n\t\twall_timer -= h\n\t\tif wall_timer <= 0.0:\n\t\t\t_launch_wall()\n\t\t\twall_timer += wall_interval_late if enemy.hp < enemy.max_hp * 0.5 else wall_interval','enemy.step(h, player.core_position())\n\t\tvar prior_salvos := pattern.salvos\n\t\tpattern.step(h, enemy, player, rounds)\n\t\tif pattern.salvos > prior_salvos: _note_event("salvo")')
a=s.index('func _launch_wall()');b=s.index('func _on_round_hit',a);s=s[:a]+s[b:]
s=s.replace('"%.1f 秒 · 第 %d 道弹墙" % [fight_time, wall_index]','"%.1f 秒 · %s · 第 %d 轮" % [fight_time, pattern.label(), pattern.salvos]')
s=s.replace('A / D 左右　W / S 上下　Q / E 后退 / 前进','A / D 沿弧线左右　W / S 上下')
s=s.replace('方向键 + 空格 冲刺（必须带方向，1 格充能）','WASD + 空格 冲刺（1 格充能）')
s=s.replace('正面弹幕测试 · ARES-07','半圆弧空战测试 · ARES-07').replace('从弹墙的缺口穿过，边躲边打，击毁前方靶舰。','观察敌机炮口，横移避开连射，上下穿过散射弹流。')
s=s.replace('"walls": wall_index','"salvos": pattern.salvos').replace('"wall_index": wall_index, "wall_timer": wall_timer','"salvos": pattern.salvos, "attack_timer": pattern.timer')
s=s.replace('"wall_speed": wall_speed, "wall_interval": wall_interval, "wall_interval_late": wall_interval_late,','"combat_revision": "arc_dogfight_v03", "bullet_speed": pattern.bullet_speed, "bullet_radius": pattern.bullet_radius,\n\t\t\t"arc_radius": arc_radius, "arc_half_angle": player.angle_limit,')
s=s.replace('the last wall peak','the last bullet peak')
s=s.replace('\tenemy.reset()','\tenemy.reset()\n\tenemy.set_weapon_glow(0.0)')
p.write_text(s)
p=ROOT/'godot_project/场景/正面弹幕测试/arena_dressing.gd';s=p.read_text()
s=s.replace('func configure(combat_space: CombatSpace3D) -> void:','var arc_center := Vector3.ZERO\nvar arc_radius := 72.0\n\nfunc configure(combat_space: CombatSpace3D, center: Vector3, radius: float) -> void:')
s=s.replace('\tspace = combat_space','\tspace = combat_space\n\tarc_center = center\n\tarc_radius = radius',1).replace('\t_build_faces()\n','')
a=s.index('## Arena footprint');b=s.index('func _build_faces()',a)
s=s[:a]+'''## Thin semicircular rails and endpoint posts: no screen-covering cage in the firing lane.
func _arc_point(angle: float, y: float) -> Vector3:
	return Vector3(arc_center.x + sin(angle) * arc_radius, y, arc_center.z - cos(angle) * arc_radius)

func _build_frame() -> void:
	var mesh := ImmediateMesh.new()
	mesh.surface_begin(Mesh.PRIMITIVE_LINES)
	for y in [space.ground_y + 0.06, space.arena.position.y, space.arena.end.y]:
		for i in 96:
			mesh.surface_add_vertex(_arc_point(-PI * 0.5 + PI * i / 96.0, y))
			mesh.surface_add_vertex(_arc_point(-PI * 0.5 + PI * (i + 1) / 96.0, y))
	for angle in [-PI * 0.5, PI * 0.5]:
		mesh.surface_add_vertex(_arc_point(angle, space.ground_y))
		mesh.surface_add_vertex(_arc_point(angle, space.arena.end.y))
	mesh.surface_end()
	var frame := MeshInstance3D.new()
	frame.name = "SemicircleBoundary"
	frame.mesh = mesh
	frame.material_override = _unshaded(Color(1.0, 0.72, 0.35, 0.35))
	frame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(frame)

'''+s[b:]
# Remove unused box face setup; HUD provides only the four active boundary warnings.
a=s.index('func _build_faces()');b=s.index('func _build_blockers()',a)
s=s[:a]+'''func update_edges(_margins: PackedFloat32Array) -> void:
	pass # Four active limits are shown next to the player's core by CombatHud.

'''+s[b:]
p.write_text(s)
