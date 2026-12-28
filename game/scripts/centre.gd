class_name Centre
extends Node3D
## Life inside the Centre for Active Living: swimmers, people exercising, sitting and strolling, and the indoor light.

const FAR := 45.0                # nobody is drawn beyond this
const TONES := [Color(0.44, 0.26, 0.17), Color(0.60, 0.38, 0.27), Color(0.24, 0.13, 0.08), Color(0.52, 0.33, 0.22)]
const BRIGHT := [Color(0.05, 0.12, 0.36), Color(0.42, 0.04, 0.06), Color(0.03, 0.27, 0.27), Color(0.55, 0.22, 0.03), Color(0.30, 0.06, 0.26), Color(0.05, 0.05, 0.06), Color(0.52, 0.50, 0.46), Color(0.10, 0.28, 0.08)]
const HAIR := [Color(0.02, 0.015, 0.012), Color(0.09, 0.045, 0.02), Color(0.35, 0.33, 0.31), Color(0.22, 0.12, 0.04)]
var folk := []
var park: Park
var walker: ParkWalker
var lamps: Array[Light3D] = []
var open := false


## Colours for one person: "swim", "gym", "street" or "guard" (staff).
static func outfit(wear: String, r: RandomNumberGenerator, tone := Color(0, 0, 0, 0)) -> Dictionary:
	if tone.a == 0.0:
		tone = TONES[r.randi() % 4]
	var c := {skin = tone, face = tone, hair = HAIR[r.randi() % 4], top = BRIGHT[r.randi() % 8], shorts = BRIGHT[[0, 2, 5, 5][r.randi() % 4]], jeans = [Color(0.035, 0.055, 0.105), Color(0.05, 0.05, 0.055), Color(0.22, 0.18, 0.12)][r.randi() % 3]}
	if wear == "swim":
		c.shoes = tone
		c.soles = tone
		c.shorts = c.top
		if r.randf() < 0.6:
			c.hair = [Color(0.6, 0.6, 0.58), Color(0.05, 0.14, 0.45), Color(0.6, 0.35, 0.03), Color(0.5, 0.05, 0.08)][r.randi() % 4]      # a swimming cap
	elif wear == "guard":
		c.top = Color(0.55, 0.03, 0.03)
		c.shorts = Color(0.04, 0.05, 0.09)
	return c


func start(p: Park, w: ParkWalker) -> void:
	park = p
	walker = w
	var r := RandomNumberGenerator.new()
	r.seed = 31
	for f: Dictionary in park.data.folk:
		var n := Person.new(outfit(f.wear, r), "casual" if f.wear == "street" else "active")
		n.scale = Vector3.ONE * r.randf_range(0.94, 1.03)
		n.body.layers = Park.INSIDE
		n.body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		n.body.custom_aabb = AABB(Vector3(-1.4, -1.6, -1.6), Vector3(2.8, 3.9, 3.2))      # arms and swimmers reach beyond the standing pose
		if f.has("hold"):
			n.hold(f.hold)
		n.position = Park.at(f.x, f.y, f.z)
		n.rotation.y = f.face
		add_child(n)
		folk.append({n = n, f = f, at = f.get("at", 0.0), begun = false, rate = f.get("rate", r.randf_range(0.9, 1.1)), lead = f.get("step", r.randf())})
	for l: Array in park.data.lamps:
		var o := OmniLight3D.new()
		o.position = Park.at(l[0], l[1], l[2])
		o.omni_range = 17.0
		o.omni_attenuation = 1.1
		o.light_energy = 3.2
		o.light_color = Color(1.0, 0.95, 0.87)
		o.light_specular = 0.35
		o.light_cull_mask = Park.INSIDE
		add_child(o)
		lamps.append(o)
	# each part of the building reflects its own rooms instead of the open sky
	for q: Array in park.data.centre.rooms:
		var b := ReflectionProbe.new()
		b.size = Vector3(q[2] - q[0], 11.0, q[3] - q[1])
		b.position = Park.at((q[0] + q[2]) / 2.0, (q[1] + q[3]) / 2.0, 5.0)
		b.origin_offset = Vector3(0, -2.2, 0)
		b.interior = true
		b.box_projection = true
		b.ambient_mode = ReflectionProbe.AMBIENT_COLOR
		b.ambient_color = Color(0.93, 0.96, 1.0)
		b.ambient_color_energy = 1.25
		b.max_distance = 120.0
		b.blend_distance = 0.4
		add_child(b)
	_show(false)


func _show(on: bool) -> void:
	open = on
	for l in lamps:
		l.visible = on
	if not on:
		for q: Dictionary in folk:
			q.n.visible = false
			q.n.anim.active = false


func _process(dt: float) -> void:
	step(dt, walker.camera.global_position if walker.camera.is_inside_tree() else walker.global_position)


## One moment of everybody's day; only people near the viewer move.
func step(dt: float, eye: Vector3) -> void:
	var near := park.indoors(eye, 60.0)
	if near != open:
		_show(near)
	if not near:
		return
	for q: Dictionary in folk:
		var n: Person = q.n
		var f: Dictionary = q.f
		var roams: bool = f.has("x0")
		if roams:
			_lap(q, dt)
		var seen := n.position.distance_squared_to(eye) < FAR * FAR
		if n.visible != seen or not q.begun:
			n.visible = seen
			n.anim.active = seen
		if not seen:
			continue
		if f.act == "swim":
			n.show_swim(f.v)
		elif f.act == "walk":
			n.show_speed(f.v)
		elif f.act == "stand":
			n.act("idle", q.rate)
		else:
			n.act(f.act, q.rate)
		if not q.begun:              # nobody moves in step with their neighbour, unless in a class
			q.begun = true
			n.anim.seek(q.lead * n.anim.current_animation_length, true)


## There and back along x, keeping to one side each way.
func _lap(q: Dictionary, dt: float) -> void:
	var f: Dictionary = q.f
	var l: float = f.x1 - f.x0
	q.at = fposmod(q.at + f.v * dt, 2.0 * l)
	var out: bool = q.at < l
	var x: float = f.x0 + (q.at if out else 2.0 * l - q.at)
	var side := 0.5 if f.act == "swim" else 0.35
	var mid: float = f.y - (0.5 if f.act == "swim" else 0.0)
	var n: Person = q.n
	n.position = n.position.lerp(Park.at(x, mid + (-side if out else side), park.data.centre.water if f.act == "swim" else f.z), 1.0 - exp(-6.0 * dt) if q.begun else 1.0)
	n.rotation.y = lerp_angle(n.rotation.y, -PI / 2.0 if out else PI / 2.0, 1.0 - exp(-4.0 * dt))
