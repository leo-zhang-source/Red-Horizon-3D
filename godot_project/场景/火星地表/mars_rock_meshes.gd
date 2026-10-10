class_name MarsRockMeshes
extends RefCounted
## 4 种程序化低多边形岩石：细分一次的二十面体 + 噪声形变 + 压扁底部，平直着色，
## 与门口尖山的低多边形风格一致。形状只由种子决定。

const VARIANTS := 4


static func build(seed_value: int, material: Material) -> Array[ArrayMesh]:
	var meshes: Array[ArrayMesh] = []
	var tris := _icosphere_triangles()
	for v in VARIANTS:
		var noise := FastNoiseLite.new()
		noise.seed = seed_value + 7919 * (v + 1)
		noise.noise_type = FastNoiseLite.TYPE_SIMPLEX
		noise.frequency = 0.9 + 0.35 * v
		var squash := 0.75 + 0.1 * v
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		st.set_smooth_group(-1)
		for t in range(0, tris.size(), 3):
			for k in 3:
				var p: Vector3 = tris[t + k]
				var d := p * (1.0 + noise.get_noise_3dv(p * 1.7) * 0.38)
				d.y = maxf(d.y * squash, -0.3)
				st.add_vertex(d)
		st.generate_normals()
		st.set_material(material)
		meshes.append(st.commit())
	return meshes


static func _icosphere_triangles() -> PackedVector3Array:
	var t := (1.0 + sqrt(5.0)) / 2.0
	var v := [Vector3(-1, t, 0), Vector3(1, t, 0), Vector3(-1, -t, 0), Vector3(1, -t, 0),
		Vector3(0, -1, t), Vector3(0, 1, t), Vector3(0, -1, -t), Vector3(0, 1, -t),
		Vector3(t, 0, -1), Vector3(t, 0, 1), Vector3(-t, 0, -1), Vector3(-t, 0, 1)]
	var faces := [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4],
		[11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9],
		[4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
	var out := PackedVector3Array()
	for f in faces:
		var a: Vector3 = v[f[0]].normalized()
		var b: Vector3 = v[f[1]].normalized()
		var c: Vector3 = v[f[2]].normalized()
		var ab := ((a + b) * 0.5).normalized()
		var bc := ((b + c) * 0.5).normalized()
		var ca := ((c + a) * 0.5).normalized()
		for tri in [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]:
			var p0: Vector3 = tri[0]
			var p1: Vector3 = tri[1]
			var p2: Vector3 = tri[2]
			# Godot front faces are clockwise seen from outside: the right-hand normal points inward.
			if (p1 - p0).cross(p2 - p0).dot(p0 + p1 + p2) > 0.0:
				out.append_array(PackedVector3Array([p0, p2, p1]))
			else:
				out.append_array(PackedVector3Array([p0, p1, p2]))
	return out
