class_name CombatHud
extends CanvasLayer
## Minimal combat HUD. Distinct shapes: the cyan ring/dot on the fuselage is the hit core (3D),
## the cross is the aim point, corner brackets mark the selected enemy, the small circle shows
## where the barrels really point when they cannot follow the cross. The dash charge sits beside
## the core; health and timers stay at the screen edge.

const AIM_COLORS := [Color(1, 1, 1, 0.95), Color(0.65, 1.0, 0.4), Color(0.6, 0.6, 0.6, 0.8), Color(1.0, 0.55, 0.15)]
const AIM_TEXT := ["", "", "超出射界", "枪口受阻"]
const EDGE_NAMES := ["右", "左", "下", "上", "后", "前"] ## Order of CombatSpace3D.edge_margins(); world -X is screen-right.

var view := {}
var _layer: Control
var _panel: PanelContainer
var _panel_label: Label
var _resume: Button
var _status: Label
var _diag: Label

class DrawLayer extends Control:
	var hud: CombatHud
	func _draw() -> void:
		hud.draw_overlay(self)

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 5
	_layer = DrawLayer.new()
	_layer.hud = self
	_layer.set_anchors_preset(Control.PRESET_FULL_RECT)
	_layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_layer)
	_status = _label(18, Control.PRESET_TOP_WIDE)
	_status.offset_top = 14
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_diag = _label(14, Control.PRESET_BOTTOM_RIGHT)
	_diag.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_diag.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_diag.offset_left = -560
	_diag.offset_top = -120
	_diag.offset_right = -16
	_diag.offset_bottom = -12
	_diag.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_diag.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	_panel = PanelContainer.new()
	_panel.set_anchors_preset(Control.PRESET_CENTER)
	_panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_panel.grow_vertical = Control.GROW_DIRECTION_BOTH
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.05, 0.04, 0.05, 0.78)
	style.set_content_margin_all(22)
	style.set_corner_radius_all(6)
	_panel.add_theme_stylebox_override("panel", style)
	add_child(_panel)
	var box := VBoxContainer.new()
	_panel.add_child(box)
	_panel_label = Label.new()
	_panel_label.add_theme_font_size_override("font_size", 20)
	_panel_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_panel_label)
	_resume = Button.new()
	_resume.text = "继续（Esc）"
	_resume.focus_mode = Control.FOCUS_NONE
	box.add_child(_resume)

func _label(size: int, preset: int) -> Label:
	var label := Label.new()
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.set_anchors_preset(preset)
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	label.add_theme_constant_override("outline_size", 5)
	add_child(label)
	return label

func resume_button() -> Button:
	return _resume

## Called by the scene every frame with the current view model.
func refresh(data: Dictionary) -> void:
	view = data
	_status.text = data.get("status", "")
	_diag.text = data.get("diag", "")
	var panel_text: String = data.get("panel", "")
	_panel.visible = panel_text != ""
	_panel_label.text = panel_text
	_resume.visible = data.get("paused", false)
	_layer.queue_redraw()

func draw_overlay(canvas: Control) -> void:
	if view.is_empty(): return
	var size := canvas.size
	var scale := size.y / 720.0
	var font := canvas.get_theme_default_font()
	_draw_hurt(canvas, size, view.get("hurt", 0.0))
	_draw_health(canvas, scale, font)
	if view.get("show_bracket", false): _draw_bracket(canvas, view.bracket, scale)
	_draw_dash(canvas, scale)
	_draw_edges(canvas, size, scale, font)
	if view.get("show_cursor", false): _draw_cursor(canvas, scale, font)

func _draw_hurt(canvas: Control, size: Vector2, hurt: float) -> void:
	if hurt <= 0.0: return
	var c := Color(1.0, 0.1, 0.05, 0.45 * hurt)
	var w := 60.0 * hurt
	canvas.draw_rect(Rect2(0, 0, size.x, w), c)
	canvas.draw_rect(Rect2(0, size.y - w, size.x, w), c)
	canvas.draw_rect(Rect2(0, 0, w, size.y), c)
	canvas.draw_rect(Rect2(size.x - w, 0, w, size.y), c)

func _draw_health(canvas: Control, scale: float, font: Font) -> void:
	var hp: int = view.get("hp", 0)
	var max_hp: int = view.get("max_hp", 1)
	var origin := Vector2(20, 20) * scale
	canvas.draw_string(font, origin + Vector2(0, 14 * scale), "ARES-07", HORIZONTAL_ALIGNMENT_LEFT, -1, int(15 * scale))
	for i in max_hp:
		var r := Rect2(origin + Vector2(i * 26.0, 24.0) * scale, Vector2(20, 12) * scale)
		canvas.draw_rect(r, Color(0.3, 1.0, 0.9) if i < hp else Color(0.25, 0.25, 0.25, 0.7))
	var enemy: float = view.get("enemy_fraction", 0.0)
	var bar := Rect2(canvas.size.x * 0.5 - 220 * scale, 52 * scale, 440 * scale, 10 * scale)
	canvas.draw_rect(bar, Color(0, 0, 0, 0.5))
	canvas.draw_rect(Rect2(bar.position, Vector2(bar.size.x * enemy, bar.size.y)), Color(1.0, 0.6, 0.2))
	canvas.draw_rect(bar, Color(1, 1, 1, 0.5), false, 1.0)

func _draw_bracket(canvas: Control, rect: Rect2, scale: float) -> void:
	if rect.size.x < 2.0: return
	var r := rect.grow(6 * scale)
	var arm := minf(18.0 * scale, r.size.x * 0.3)
	var c := Color(1.0, 0.7, 0.25)
	var corners := [r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]
	var dirs := [Vector2(1, 1), Vector2(-1, 1), Vector2(-1, -1), Vector2(1, -1)]
	for i in 4:
		var p: Vector2 = corners[i]
		var d: Vector2 = dirs[i]
		canvas.draw_line(p, p + Vector2(d.x * arm, 0), c, 2.0 * scale)
		canvas.draw_line(p, p + Vector2(0, d.y * arm), c, 2.0 * scale)

func _draw_dash(canvas: Control, scale: float) -> void:
	if not view.has("core_screen"): return
	var centre: Vector2 = view.core_screen + Vector2(34, 0) * scale
	var fraction: float = view.get("dash_fraction", 1.0)
	var radius := 9.0 * scale
	canvas.draw_arc(centre, radius, 0, TAU, 24, Color(0, 0, 0, 0.5), 3.0 * scale)
	var ready := fraction >= 1.0
	canvas.draw_arc(centre, radius, -PI * 0.5, -PI * 0.5 + TAU * fraction, 24, Color(0.8, 1.0, 1.0) if ready else Color(0.55, 0.6, 0.62), 3.0 * scale)
	if view.get("dash_active", false): canvas.draw_circle(centre, radius * 0.5, Color(0.85, 0.95, 1.0))

func _draw_edges(canvas: Control, size: Vector2, scale: float, font: Font) -> void:
	var margins: PackedFloat32Array = view.get("edges", PackedFloat32Array())
	if margins.size() < 6: return
	var names := []
	for i in 6:
		var near := clampf(1.0 - margins[i] / 2.5, 0.0, 1.0)
		if near <= 0.0: continue
		names.append(EDGE_NAMES[i])
		var c := Color(1.0, 0.7, 0.25, 0.45 * near)
		var w := 10.0 * scale
		match i:
			0: canvas.draw_rect(Rect2(size.x - w, 0, w, size.y), c)
			1: canvas.draw_rect(Rect2(0, 0, w, size.y), c)
			2: canvas.draw_rect(Rect2(0, size.y - w, size.x, w), c)
			3: canvas.draw_rect(Rect2(0, 0, size.x, w), c)
	if names.is_empty() or not view.has("core_screen"): return
	var text := "边界：" + "、".join(PackedStringArray(names))
	canvas.draw_string(font, view.core_screen + Vector2(-40, 44) * scale, text, HORIZONTAL_ALIGNMENT_LEFT, -1, int(14 * scale), Color(1.0, 0.75, 0.35))

func _draw_cursor(canvas: Control, scale: float, font: Font) -> void:
	var state: int = view.get("aim_state", 0)
	var c: Color = AIM_COLORS[state]
	var p: Vector2 = view.cursor
	var gap := 5.0 * scale
	var arm := 12.0 * scale
	for d in [Vector2.RIGHT, Vector2.LEFT, Vector2.UP, Vector2.DOWN]:
		canvas.draw_line(p + d * gap, p + d * (gap + arm), Color(0, 0, 0, 0.6), 4.0 * scale)
		canvas.draw_line(p + d * gap, p + d * (gap + arm), c, 2.0 * scale)
	if state >= 2:
		if view.has("gun_screen"):
			var g: Vector2 = view.gun_screen
			canvas.draw_arc(g, 7.0 * scale, 0, TAU, 16, c, 2.0 * scale)
			canvas.draw_dashed_line(g, p, Color(c, 0.4), 1.0, 6.0 * scale)
		canvas.draw_string(font, p + Vector2(16, -12) * scale, AIM_TEXT[state], HORIZONTAL_ALIGNMENT_LEFT, -1, int(14 * scale), c)
