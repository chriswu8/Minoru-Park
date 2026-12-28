class_name Park
extends Node3D
## The park itself: ground and buildings, trees in three levels of detail, grass, water, sun and sky.

const INSIDE := 2                # drawing layer of everything indoors
const NEAR := 34.0
const MID := 105.0
const GROUND := ["grass", "path", "concrete", "pavers", "kerb", "asphalt", "turf", "blue", "clay", "court", "courtgreen", "rubber", "sand", "bed", "green"]

var data := {}
var info := {}
var site: Texture2D
var mats := {}
var sun := DirectionalLight3D.new()
var env := Environment.new()
var trees := []                 # [name, position, basis, tint]
var near_mm := {}
var mid_mm := {}
var shade_mm := {}
const SHADE := 62.0
var last_spot := Vector3(1e9, 0, 0)
var tufts: MultiMeshInstance3D


static func at(x: float, y: float, z := 0.0) -> Vector3:
	return Vector3(x, z, -y)


func build() -> void:
	data = JSON.parse_string(FileAccess.get_file_as_string("res://world/park.json"))
	info = JSON.parse_string(FileAccess.get_file_as_string("res://assets/trees.json"))
	site = load("res://world/site.exr")
	_sky()
	_model()
	_trees()
	_grass()
	_spray()


func water_level() -> float:
	return data.water


## Is this spot inside the lake?  Hollows and ditches elsewhere may be just as low, but they are dry.
var shore := PackedVector2Array()
func in_lake(p: Vector3) -> bool:
	if shore.is_empty():
		for q: Array in data.lake:
			shore.append(Vector2(q[0], q[1]))
	return Geometry2D.is_point_in_polygon(Vector2(p.x, -p.z), shore)


## Is this spot on the water of one of the swimming pools?
var tanks := []
func in_pool(p: Vector3) -> bool:
	if absf(p.y) > 0.5:
		return false
	if tanks.is_empty():
		for q: Array in data.pools:
			tanks.append(PackedVector2Array(q.map(func(v): return Vector2(v[0], v[1]))))
	return tanks.any(func(t): return Geometry2D.is_point_in_polygon(Vector2(p.x, -p.z), t))


## Is this spot inside the Centre for Active Living?
func indoors(p: Vector3, margin := 0.0) -> bool:
	return data.centre.rooms.any(func(r): return p.x > r[0] - margin and p.x < r[2] + margin and -p.z > r[1] - margin and -p.z < r[3] + margin)


## Height of the ground at a map position, for the strollers.
var pixels: Image
func height(g: Vector2) -> float:
	if pixels == null:
		pixels = site.get_image()
	var c := pixels.get_pixel(clampi(int((g.x + 400.0) / 0.4), 0, pixels.get_width() - 1), clampi(int((440.0 - g.y) / 0.4), 0, pixels.get_height() - 1))
	return c.r


func _tex(n: String) -> Texture2D:
	return load("res://assets/tex/%s.jpg" % n)


func material(n: String) -> Material:
	if mats.has(n):
		return mats[n]
	var d: Dictionary = data.materials[n]
	var m := ShaderMaterial.new()
	if d.get("water", 0):
		var pool: bool = d.water > 1             # chlorinated and clear, or the green of the lake
		m.shader = load("res://shaders/water.gdshader")
		m.set_shader_parameter("deep", Color(0.05, 0.42, 0.55) if pool else Color(0.10, 0.13, 0.085))
		m.set_shader_parameter("clear", 7.0 if pool else 1.1)
		m.set_shader_parameter("wave", 1.1 if pool else 0.55)
	elif d.get("clear", 0):
		m.shader = load("res://shaders/glass.gdshader")
	elif d.get("net", 0):
		m.shader = load("res://shaders/net.gdshader")
		m.set_shader_parameter("tint", Vector3(d.tint[0], d.tint[1], d.tint[2]))
	else:
		m.shader = load("res://shaders/ground.gdshader" if n in GROUND else "res://shaders/surface.gdshader")
		m.set_shader_parameter("site", site)
		m.set_shader_parameter("tint", Vector3(d.tint[0], d.tint[1], d.tint[2]))
		for q: String in ["sat", "rough", "metal"]:
			m.set_shader_parameter(q, d[q])
		m.set_shader_parameter("bumpy", d.bump)
		m.set_shader_parameter("glow", d.get("glow", 0.0))
		m.set_shader_parameter("mirror", d.get("mirror", 0.0))
		m.set_shader_parameter("ground", 1.0 if n in GROUND else 0.0)
		if d.tex:
			m.set_shader_parameter("tex_diff", _tex(d.tex + "_diff"))
			m.set_shader_parameter("has_diff", 1.0)
			for q: String in ["nor", "arm"]:
				if d[q]:
					m.set_shader_parameter("tex_" + q, _tex(d.tex + "_" + q))
					m.set_shader_parameter("has_" + q, 1.0)
		if n == "grass":
			m.set_shader_parameter("grass", 1.0)
			m.set_shader_parameter("tex_wood", _tex("forest_floor_diff"))
	mats[n] = m
	return m


func _model() -> void:
	var root: Node = load("res://world/park.glb").instantiate()
	for c: Node in root.get_children():
		if not c is MeshInstance3D:
			continue
		root.remove_child(c)
		c.owner = null
		for i in c.mesh.get_surface_count():
			c.set_surface_override_material(i, material(data.parts[String(c.name)][i]))
		if String(c.name).ends_with("_in"):
			c.layers = INSIDE            # the sun does not reach these
			c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if String(c.name).begins_with("s_"):
			c.create_trimesh_collision()
			# solid from both sides, or thin fences only half stop you
			(c.get_child(0).get_child(0) as CollisionShape3D).shape.backface_collision = true
		else:
			var far: float = c.get_aabb().size.length()
			c.visibility_range_end = 90.0 if String(c.name).ends_with("_in") else 0.0 if far > 400.0 or "water" in data.parts[String(c.name)] or "hill" in data.parts[String(c.name)] else 230.0
		add_child(c)
	root.queue_free()
	# railings and star-bed fences stop you without costing any drawing
	var body := StaticBody3D.new()
	add_child(body)
	for w: Array in data.get("walls", []):
		var a := at(w[0], w[1], w[4])
		var b := at(w[2], w[3], w[4])
		var cs := CollisionShape3D.new()
		cs.shape = BoxShape3D.new()
		cs.shape.size = Vector3(a.distance_to(b), w[5], 0.08)
		cs.position = (a + b) / 2.0 + Vector3.UP * w[5] / 2.0
		cs.rotation.y = -atan2(b.z - a.z, b.x - a.x)
		body.add_child(cs)


func _leaf(kind: String, a: float, b: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	var leaf := kind == "foliage"
	m.shader = load("res://shaders/leaf.gdshader" if leaf else "res://shaders/trunk.gdshader")
	m.set_shader_parameter("tex", load("res://assets/leaves.png") if leaf else _tex("japanese_cedar_bark_diff"))
	if not leaf:
		m.set_shader_parameter("wood", {"barkpale": Vector3(0.42, 0.40, 0.36), "leafcore": Vector3(0.018, 0.034, 0.010)}.get(kind, Vector3(1.9, 1.75, 1.6)))
		m.set_shader_parameter("plain", 0.0 if kind == "bark" else 1.0)
	m.set_shader_parameter("fade_in", a)
	m.set_shader_parameter("fade_out", b)
	return m


func _instances(mesh: Mesh, n: int, shadow := true) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = n
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.custom_aabb = AABB(Vector3(-900, -10, -900), Vector3(1800, 80, 1800))
	if not shadow:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mm


func _trees() -> void:
	var lib: Node = load("res://assets/trees.glb").instantiate()
	var small := {}
	var lots := {}
	for p: Array in data.plants:
		var t := [p[0], at(p[1], p[2], p[3]), Basis(Vector3.UP, p[4]).scaled(Vector3.ONE * p[5]), Color(p[6][0], p[6][1], p[6][2]), p[4], p[5]]
		if info.plants.has(p[0] + "_0"):
			trees.append(t)
			lots[p[0]] = lots.get(p[0], 0) + 1
		else:
			var k := "%s|%d|%d" % [p[0], floori(p[1] / 24.0), floori(p[2] / 24.0)]
			if not small.has(k):
				small[k] = []
			small[k].append(t)
	for n: String in lots:
		for q in 2:
			var mesh: Mesh = lib.find_child("%s_%d" % [n, q], true, false).mesh
			var names: Array = info.plants["%s_%d" % [n, q]].mats
			for i in names.size():
				mesh.surface_set_material(i, _leaf(names[i], -1.0 if q == 0 else NEAR, NEAR + 4.0 if q == 0 else MID + 4.0))
			var mm := _instances(mesh, lots[n], false)
			mm.visible_instance_count = 0
			(near_mm if q == 0 else mid_mm)[n] = mm
		# the simpler model casts the shadows for both
		var sh: Mesh = lib.find_child(n + "_1", true, false).mesh.duplicate()
		for i in sh.get_surface_count():
			var m := ShaderMaterial.new()
			m.shader = load("res://shaders/shade.gdshader")
			m.set_shader_parameter("tex", load("res://assets/leaves.png"))
			m.set_shader_parameter("leaf", 1.0 if info.plants[n + "_1"].mats[i] == "foliage" else 0.0)
			sh.surface_set_material(i, m)
		shade_mm[n] = _instances(sh, lots[n])
		shade_mm[n].visible_instance_count = 0
		get_child(-1).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	# far away every tree is a picture taken from the side you see
	var quad := QuadMesh.new()
	quad.center_offset = Vector3(0, 0.5, 0)
	var fm := ShaderMaterial.new()
	fm.shader = load("res://shaders/far.gdshader")
	fm.set_shader_parameter("tex", load("res://assets/far.png"))
	fm.set_shader_parameter("grid", Vector2(info.far.cols, info.far.rows))
	fm.set_shader_parameter("fade_in", MID)
	quad.material = fm
	var mm := _instances(quad, trees.size(), false)
	for i in trees.size():
		var c: Dictionary = info.far.cells[trees[i][0]]
		mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, trees[i][4]).scaled_local(Vector3(c.w * trees[i][5], c.h * trees[i][5], 1.0)), trees[i][1]))
		mm.set_instance_custom_data(i, Color(trees[i][3].r, trees[i][3].g, trees[i][3].b, c.first))
	for k: String in small:
		var n := k.get_slice("|", 0)
		var mesh: Mesh = lib.find_child(n, true, false).mesh
		for i in mesh.get_surface_count():
			mesh.surface_set_material(i, _leaf(info.plants[n].mats[i], -1.0, 9999.0))
		var sm := _instances(mesh, small[k].size())
		var box := AABB(small[k][0][1], Vector3.ZERO)
		for i in small[k].size():
			sm.set_instance_transform(i, Transform3D(small[k][i][2], small[k][i][1]))
			sm.set_instance_custom_data(i, small[k][i][3])
			box = box.expand(small[k][i][1])
		var mi: MultiMeshInstance3D = get_child(-1)
		mi.custom_aabb = box.grow(2.5)
		mi.visibility_range_end = 45.0 if info.plants[n].h < 0.6 else 130.0
	lib.free()


## Sorts the trees into near and middle distance whenever the walker has moved a few steps.
func refresh(p: Vector3, force := false) -> void:
	if not force and Vector2(p.x - last_spot.x, p.z - last_spot.z).length() < 2.0:
		return
	last_spot = p
	var a := {}
	var b := {}
	var s := {}
	for t: Array in trees:
		var d := Vector2(t[1].x - p.x, t[1].z - p.z).length()
		if d < NEAR + 6.5:
			_put(near_mm, a, t)
		if d < SHADE:
			_put(shade_mm, s, t)
		if d > NEAR - 7.5 and d < MID + 6.5:
			_put(mid_mm, b, t)
	for n: String in near_mm:
		near_mm[n].visible_instance_count = a.get(n, 0)
		mid_mm[n].visible_instance_count = b.get(n, 0)
		shade_mm[n].visible_instance_count = s.get(n, 0)


func _put(set_: Dictionary, count: Dictionary, t: Array) -> void:
	var i: int = count.get(t[0], 0)
	var mm: MultiMesh = set_[t[0]]
	if i < mm.instance_count:
		mm.set_instance_transform(i, Transform3D(t[2], t[1]))
		mm.set_instance_custom_data(i, t[3])
		count[t[0]] = i + 1


func _grass() -> void:
	# every clump is a handful of real blades
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var q := RandomNumberGenerator.new()
	q.seed = 9
	for i in 14:
		var c := Vector3(q.randf_range(-0.09, 0.09), 0, q.randf_range(-0.09, 0.09))
		var a := q.randf() * TAU
		var side_ := Vector3(cos(a), 0, sin(a)) * 0.0045
		var lean := Vector3(q.randf_range(-0.035, 0.035), q.randf_range(0.045, 0.085), q.randf_range(-0.035, 0.035))
		for k: Array in [[c - side_, 0.0], [c + side_, 0.0], [c + lean, 1.0]]:
			st.set_uv(Vector2(c.x * 11.0, k[1]))
			st.set_normal(Vector3.UP)
			st.add_vertex(k[0])
	var mesh := st.commit()
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/tuft.gdshader")
	var d: Dictionary = data.materials.grass
	m.set_shader_parameter("tex_diff", _tex(d.tex + "_diff"))
	m.set_shader_parameter("base", Vector3(d.tint[0], d.tint[1], d.tint[2]))
	m.set_shader_parameter("sat", d.sat)
	m.set_shader_parameter("site", site)
	mesh.surface_set_material(0, m)
	var side := 165
	var mm := _instances(mesh, side * side, false)
	tufts = get_child(-1)
	var r := RandomNumberGenerator.new()
	r.seed = 4
	for i in side * side:
		mm.set_instance_transform(i, Transform3D(Basis(), Vector3((i % side + r.randf()) * 22.0 / side - 11.0, 0, (floorf(i / float(side)) + r.randf()) * 22.0 / side - 11.0)))


## Falling water: the plaza fountain and mist at the foot of the waterfall.
func _spray() -> void:
	for s: Array in data.get("spray", []):
		var falls := s.size() > 3
		var g := GPUParticles3D.new()
		var pm := ParticleProcessMaterial.new()
		pm.direction = Vector3.UP
		pm.spread = 40.0 if falls else 5.0
		pm.initial_velocity_min = 0.6 if falls else 5.0
		pm.initial_velocity_max = 1.4 if falls else 7.6
		pm.gravity = Vector3(0, -4.0 if falls else -9.8, 0)
		pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
		pm.emission_box_extents = Vector3(1.0, 0.05, 0.4) if falls else Vector3(0.12, 0.02, 0.12)
		pm.scale_min = 0.5
		pm.scale_max = 1.5
		g.process_material = pm
		g.amount = 220 if falls else 1100
		g.lifetime = 0.8 if falls else 1.45
		g.preprocess = 2.0
		var q := QuadMesh.new()
		q.size = Vector2(0.16, 0.16) if falls else Vector2(0.15, 0.24)
		var m := StandardMaterial3D.new()
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		m.albedo_color = Color(0.95, 0.98, 1.0, 0.75)
		m.roughness = 0.2
		var gr := GradientTexture2D.new()
		gr.fill = GradientTexture2D.FILL_RADIAL
		gr.fill_from = Vector2(0.5, 0.5)
		gr.fill_to = Vector2(1.0, 0.5)
		gr.gradient = Gradient.new()
		gr.gradient.set_color(0, Color.WHITE)
		gr.gradient.set_color(1, Color(1, 1, 1, 0))
		m.albedo_texture = gr
		q.material = m
		g.draw_pass_1 = q
		g.position = at(s[0], s[1], s[2])
		g.visibility_range_end = 120.0
		g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(g)


func _sky() -> void:
	var s: Array = JSON.parse_string(FileAccess.get_file_as_string("res://assets/skies/kloofendal_48d_partly_cloudy_puresky.json")).dir
	var d := at(s[0], s[1], s[2]).normalized()
	var sm := ShaderMaterial.new()
	sm.shader = load("res://shaders/sky.gdshader")
	sm.set_shader_parameter("photo", load("res://assets/skies/kloofendal_48d_partly_cloudy_puresky_nosun.exr"))
	sm.set_shader_parameter("sun_dir", d)
	sm.set_shader_parameter("sun_col", Vector3(60, 56, 48))
	var sky := Sky.new()
	sky.sky_material = sm
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_agx_contrast = 1.42
	env.adjustment_enabled = true
	env.ambient_light_energy = 0.85
	env.adjustment_saturation = 1.14
	env.glow_enabled = true
	env.glow_intensity = 0.4
	env.glow_hdr_threshold = 1.6
	env.ssao_enabled = true
	env.ssao_radius = 1.0
	env.ssao_intensity = 1.8
	env.ssr_enabled = true
	env.ssr_max_steps = 48
	env.ssr_depth_tolerance = 0.6
	env.fog_enabled = true
	env.fog_density = 0.0007
	env.fog_light_color = Color(0.72, 0.80, 0.90)
	env.fog_sun_scatter = 0.1
	env.fog_sky_affect = 0.0
	env.fog_aerial_perspective = 0.4
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	sun.light_color = Color(1.0, 0.95, 0.87)
	sun.light_energy = 2.1
	sun.light_angular_distance = 0.5
	sun.light_cull_mask = 0xFFFFF & ~INSIDE
	sun.shadow_enabled = true
	sun.shadow_bias = 0.05
	sun.shadow_normal_bias = 1.4
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_split_1 = 0.25
	sun.directional_shadow_max_distance = 64.0
	sun.directional_shadow_fade_start = 0.8
	sun.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	add_child(sun)
	sun.look_at_from_position(d * 10.0, Vector3.ZERO, Vector3.UP)
