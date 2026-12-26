class_name Flock
extends Node3D
## The Canada geese: they graze, stroll, look about, preen and sleep on the lawns, and swim and feed on the lake.
## Each bird moves between safe spots worked out when the park was built, and gives way when you come close.

const STRIDE := 0.42             # metres covered in one full walk cycle
const NEXT := {false: [["graze", 0.50, 7.0, 18.0], ["stand", 0.16, 3.0, 8.0], ["preen", 0.16, 6.0, 13.0], ["sleep", 0.18, 25.0, 60.0]], true: [["swim", 0.55, 3.0, 9.0], ["dabble", 0.45, 4.0, 9.0]]}
var birds := []
var park: Park
var walker: Node3D
var r := RandomNumberGenerator.new()


func start(p: Park, w: Node3D) -> void:
	park = p
	walker = w
	r.seed = 21
	for f: Dictionary in park.data.geese:
		var taken := {}
		for i in int(f.n):
			var s: int = r.randi() % f.spots.size()
			while taken.has(s):
				s = (s + 1) % f.spots.size()
			var n: Node3D = load("res://assets/goose.glb").instantiate()
			n.scale = Vector3.ONE * r.randf_range(0.92, 1.08)
			add_child(n)
			var anim: AnimationPlayer = n.find_child("AnimationPlayer", true, false)
			for a in anim.get_animation_list():
				anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR
			var body: MeshInstance3D = n.find_child("Goose", true, false)
			var m := StandardMaterial3D.new()
			m.vertex_color_use_as_albedo = true
			m.roughness = 0.75
			m.metallic_specular = 0.25
			body.set_surface_override_material(0, m)
			body.visibility_range_end = 110.0
			body.custom_aabb = AABB(Vector3(-0.7, -0.6, -0.8), Vector3(1.4, 1.7, 1.6))
			var b := {n = n, anim = anim, flock = f, taken = taken, wet = f.water > 0, at = Vector2(f.spots[s][0], f.spots[s][1]), spot = s, last = s, face = r.randf() * TAU, t = 0.0, act = "", going = false, wait = 0.0, v = 0.0, hurry = false}
			taken[s] = true
			birds.append(b)
			_rest(b)
			b.t *= r.randf()
			anim.advance(r.randf() * 4.0)
			_place(b, 0.0)


func _play(b: Dictionary, a: String, speed := 1.0) -> void:
	if b.act != a:
		b.anim.play(a, 0.0 if b.act == "" else 1.1 if a == "sleep" or b.act == "sleep" else 0.6)
		b.act = a
	b.anim.speed_scale = speed


func _rest(b: Dictionary) -> void:
	b.going = false
	b.hurry = false
	var x := r.randf()
	for c: Array in NEXT[b.wet]:
		x -= c[1]
		if x <= 0.0 or c == NEXT[b.wet][-1]:
			_play(b, c[0], r.randf_range(0.9, 1.1))
			b.t = r.randf_range(c[2], c[3])
			return


## Would the way there cross another bird, or the way that bird is going?
func _crowded(b: Dictionary, q: Vector2) -> bool:
	for o: Dictionary in birds:
		if o.flock == b.flock and o.n != b.n:
			var to := Vector2(o.flock.spots[o.spot][0], o.flock.spots[o.spot][1])
			var c := Geometry2D.get_closest_points_between_segments(b.at, q, o.at, to + Vector2(0.001, 0))
			if c[0].distance_to(c[1]) < 0.75 and b.at.distance_to(o.at) > 0.75:
				return true
	return false


## Sets off for a free neighbouring spot; away from `scare` when there is one.
func _go(b: Dictionary, scare := Vector2.INF, squeeze := false) -> void:
	var best := -1
	var top := -1e9
	for k: int in b.flock.links[b.spot]:
		if b.taken.has(k):
			continue
		var q := Vector2(b.flock.spots[k][0], b.flock.spots[k][1])
		if not squeeze and _crowded(b, q):
			continue
		var want := r.randf() * 6.0 - q.distance_to(b.at) * 0.4
		if scare != Vector2.INF:
			want = q.distance_to(scare) + 2.0 * (q - b.at).normalized().dot((b.at - scare).normalized())
		if want > top:
			top = want
			best = k
	if best < 0 and scare != Vector2.INF and not squeeze:
		_go(b, scare, true)       # hemmed in: slip past the others
		return
	if best < 0:
		b.t = 2.0
		return
	b.taken.erase(b.spot)
	b.taken[best] = true
	b.last = b.spot
	b.spot = best
	b.going = true
	b.hurry = scare != Vector2.INF
	b.wait = 0.9 if b.act == "sleep" else 0.35 if b.act in ["graze", "preen", "dabble"] else 0.0
	_play(b, "swim" if b.wet else "walk")


func _process(dt: float) -> void:
	step(dt, Vector2(walker.global_position.x, -walker.global_position.z))


func step(dt: float, you: Vector2) -> void:
	for b: Dictionary in birds:
		var d: float = b.at.distance_to(you)
		if not b.going and d < (1.8 if b.act == "sleep" else 2.8):
			_go(b, you)
		elif not b.going:
			b.t -= dt
			if b.t < 0.0:
				if b.act == "sleep" or r.randf() < 0.8:
					_go(b)
				else:
					_rest(b)
		elif not b.hurry and d < 2.4:          # already strolling: hurry on, or turn back if that way leads to you
			b.hurry = true
			var q := Vector2(b.flock.spots[b.spot][0], b.flock.spots[b.spot][1])
			if q.distance_to(you) < d and not b.taken.has(b.last):
				b.taken.erase(b.spot)
				b.taken[b.last] = true
				var k: int = b.spot
				b.spot = b.last
				b.last = k
		if b.going:
			_move(b, dt)
		_place(b, dt)


func _move(b: Dictionary, dt: float) -> void:
	b.wait -= dt
	if b.wait > 0.0:
		return
	var q := Vector2(b.flock.spots[b.spot][0], b.flock.spots[b.spot][1])
	var to: Vector2 = q - b.at
	if to.length() < 0.05:
		b.v = 0.0
		_rest(b)
		return
	var turn := wrapf(atan2(-to.x, to.y) - b.face, -PI, PI)
	b.face += clampf(turn, -dt * (3.4 if b.hurry else 1.9), dt * (3.4 if b.hurry else 1.9))
	# turn on the spot first, then go straight along the clear line
	var want := 0.0 if absf(turn) > 0.35 else (0.62 if b.hurry else 0.30) if b.wet else (1.05 if b.hurry else 0.36)
	b.v = move_toward(b.v, minf(want, to.length() * 3.0 + 0.04), dt * 1.4)
	b.at += to.normalized() * minf(b.v * dt, to.length())
	b.anim.speed_scale = (1.0 + b.v * 2.0) if b.wet else maxf(b.v, 0.22) / STRIDE * b.anim.current_animation_length


func _place(b: Dictionary, _dt: float) -> void:
	var y: float = park.water_level() - 0.265 if b.wet else park.height(b.at)
	b.n.position = Vector3(b.at.x, y, -b.at.y)
	b.n.rotation.y = b.face
