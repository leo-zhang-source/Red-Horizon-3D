extends Area2D

# 敌人子弹向下飞的速度（像素/秒），由发射的敌机设置/可在 Inspector 调
@export var speed := 1000.0

func _ready():
	# 加入“敌人子弹”组，将来玩家靠这个识别它（和玩家子弹区分开）
	add_to_group("enemy_bullet")

func _physics_process(delta):
	if get_session().spatial != null: return # The bridge owns 3D flight and collisions.
	delta *= get_session().time_scale
	# 向下移动（朝屏幕下方的玩家）
	position.y += speed * delta
	# 飞出屏幕底部就消失，避免越积越多
	if position.y > get_viewport_rect().size.y + 100.0:
		queue_free()

# Port boundary: groups, pause, timers, audio and restart belong to this encounter.
func get_session():
	var n: Node = self
	while n != null:
		if n.has_meta("classic_session"): return n.get_meta("classic_session")
		n = n.get_parent()
	return null
