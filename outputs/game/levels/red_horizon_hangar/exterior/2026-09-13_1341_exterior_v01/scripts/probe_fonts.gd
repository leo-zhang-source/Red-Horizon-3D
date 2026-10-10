extends SceneTree
## Which fonts triangulate cleanly in TextMesh for the exterior lettering (errors print between the markers).
const TEXTS := ["07", "RED HORIZON", "RED HORIZON  ·  ARES FLIGHT OPS", "REPAIR"]
const FONTS := ["DIN Condensed", "DIN Alternate", "Avenir Next Condensed", "Arial Narrow", "Helvetica Neue", "(default)"]

func _initialize() -> void:
	for fname in FONTS:
		var font: Font = null
		if fname != "(default)":
			var sf := SystemFont.new()
			sf.font_names = PackedStringArray([fname])
			sf.font_weight = 700
			font = sf
			print("RESOLVED|", fname, "|", sf.get_font_name(), "|", sf.get_font_style_name())
		for txt in TEXTS:
			print("PROBE_BEGIN|", fname, "|", txt)
			var tm := TextMesh.new()
			if font != null:
				tm.font = font
			tm.text = txt
			tm.font_size = 64
			tm.pixel_size = 0.05
			tm.depth = 0.05
			tm.curve_step = 0.25
			var arrays := tm.get_mesh_arrays()
			var n := 0
			if not arrays.is_empty() and arrays[Mesh.ARRAY_VERTEX] != null:
				var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
				n = verts.size()
			print("PROBE_END|", fname, "|", txt, "|verts=", n)
	quit(0)
