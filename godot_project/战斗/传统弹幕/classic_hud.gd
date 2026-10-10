extends CanvasLayer
signal accept_requested
signal restart_requested
signal exit_requested
signal volume_changed(kind: String, value: float)
var root: Control
var stats: Label
var hint: Label
var overlay: CenterContainer
var heading: Label
var body: Label
var action: Button
var exit_button: Button
var music: HSlider
var sfx: HSlider

func _label(text_value: String, size_value: int) -> Label:
	var n := Label.new()
	n.text = text_value
	n.add_theme_font_size_override("font_size", size_value)
	return n

func _ready() -> void:
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	var theme := Theme.new()
	var font := SystemFont.new()
	font.font_names = PackedStringArray(["PingFang SC", "Noto Sans CJK SC", "Heiti SC"])
	theme.default_font = font
	theme.default_font_size = 18
	root.theme = theme
	stats = _label("", 21)
	stats.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	stats.offset_left = 22
	stats.offset_right = -22
	stats.offset_top = 15
	stats.offset_bottom = 95
	stats.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	root.add_child(stats)
	hint = _label("WASD / 方向键 移动    空格 翻滚    Esc 暂停", 17)
	hint.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	hint.offset_left = 22
	hint.offset_top = -40
	hint.offset_bottom = -12
	root.add_child(hint)
	overlay = CenterContainer.new()
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.add_child(overlay)
	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(520, 0)
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.04, 0.07, 0.10, 0.96)
	style.set_corner_radius_all(14)
	style.set_content_margin_all(26)
	style.border_color = Color("437f85")
	style.set_border_width_all(1)
	panel.add_theme_stylebox_override("panel", style)
	overlay.add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 14)
	panel.add_child(column)
	heading = _label("传统弹幕 · 3D 测试场", 28)
	heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(heading)
	body = _label("", 18)
	body.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(body)
	action = Button.new()
	action.custom_minimum_size.y = 46
	action.focus_mode = Control.FOCUS_NONE
	action.pressed.connect(func(): accept_requested.emit())
	column.add_child(action)
	var retry := Button.new()
	retry.text = "重新准备（R）"
	retry.focus_mode = Control.FOCUS_NONE
	retry.pressed.connect(func(): restart_requested.emit())
	column.add_child(retry)
	for kind in ["music", "sfx"]:
		var row := HBoxContainer.new()
		column.add_child(row)
		var label := _label("背景音量" if kind == "music" else "音效音量", 16)
		label.custom_minimum_size.x = 100
		row.add_child(label)
		var slider := HSlider.new()
		slider.min_value = 0
		slider.max_value = 1
		slider.step = 0.01
		slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		slider.focus_mode = Control.FOCUS_NONE
		slider.value_changed.connect(func(value): volume_changed.emit(kind, value))
		row.add_child(slider)
		if kind == "music": music = slider
		else: sfx = slider
	exit_button = Button.new()
	exit_button.text = "返回准备画面"
	exit_button.focus_mode = Control.FOCUS_NONE
	exit_button.pressed.connect(func(): exit_requested.emit())
	column.add_child(exit_button)
	root.resized.connect(func(): panel.custom_minimum_size.x = minf(520, maxf(260, root.size.x - 40)))

func sync(model, best: int, embedded: bool) -> void:
	var shields := maxi(0, model.hp - 1)
	var progress := "准备"
	if model.state == "fight":
		progress = "敌机接近中" if model.wave == 0 else "第 %d / 3 波" % model.wave
		if not model.boss.is_empty():
			match model.boss.phase:
				"entry": progress = "母舰进场 · 护盾保护"
				"turrets": progress = "母舰 · 击破四座炮台"
				"core": progress = "母舰 · 攻击发亮的核心"
				"body": progress = "母舰 · 船体已暴露"
	stats.text = "%s   |   护盾 %d/5%s   |   %06d   |   %.1f 秒\n翻滚 %s" % [progress, shields, " · 核心完好" if model.hp > 0 else "", model.score, model.elapsed, "就绪" if model.dodge_cd <= 0 else "%.1f 秒" % model.dodge_cd]
	if model.test_invincible:
		stats.text = "%s   |   无敌测试 ∞   |   %06d   |   %.1f 秒\n翻滚 %s" % [progress, model.score, model.elapsed, "就绪" if model.dodge_cd <= 0 else "%.1f 秒" % model.dodge_cd]
	elif model.diagnostic: stats.text += "   练习记录"
	overlay.visible = model.state != "fight" or model.paused
	if not overlay.visible: return
	exit_button.text = "返回主流程" if embedded else "返回准备画面"
	if model.paused:
		heading.text = "已暂停"
		body.text = "战斗和计时已暂停\n空格 / Esc 继续，R 重新准备"
		action.text = "继续（空格）"
	elif model.state == "ready":
		heading.text = "传统弹幕 · 3D 测试场"
		body.text = "斜俯视 · 自动开火\nWASD / 方向键移动，空格翻滚\n小兵 → 精英与电锯 → 母舰\n最高分 %d" % best
		if model.test_invincible: body.text += "\n无敌测试已开启 · 不计最高分"
		action.text = "开始（空格）"
	elif model.state == "victory":
		heading.text = "任务完成 · %s" % model.result.rank
		body.text = "击破 %d   时间分 %+d\n最终得分 %d   用时 %.1f 秒\n%s\n最高分 %d" % [model.score, model.result.time_bonus, model.result.score, model.elapsed, "无敌测试 · 不计最高分" if model.test_invincible else ("PERFECT · 全程无伤" if model.damage_taken == 0 else "再次出击，挑战更高分"), best]
		action.text = "再来一局（空格）"
	else:
		heading.text = "任务失败" if model.state == "defeat" else "本次战斗已结束"
		body.text = "到达第 %d 波   击破得分 %d\n用时 %.1f 秒" % [model.wave, model.score, model.elapsed]
		action.text = "再来一局（空格）"
