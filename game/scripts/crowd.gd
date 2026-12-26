class_name Crowd
extends Node3D
## A few other visitors strolling up and down the park's real paths.

const COLOURS := [Color(0.35, 0.03, 0.04), Color(0.02, 0.05, 0.16), Color(0.45, 0.44, 0.40), Color(0.06, 0.16, 0.05), Color(0.50, 0.30, 0.03), Color(0.10, 0.10, 0.11), Color(0.28, 0.10, 0.22), Color(0.55, 0.52, 0.48)]
var folk := []
var park: Park


func start(p: Park, count := 16) -> void:
	park = p
	var r := RandomNumberGenerator.new()
	r.seed = 12
	var long := []
	for q: Array in park.data.paths:
		var l := 0.0
		for i in q.size() - 1:
			l += Vector2(q[i][0] - q[i + 1][0], q[i][1] - q[i + 1][1]).length()
		# the raised library entrance is not in the ground map, so nobody strolls there
		var steps := false
		for v: Array in q:
			steps = steps or Vector2(v[0] - 246.0, v[1] + 250.0).length() < 33.0
		if l > 38.0 and not steps:
			long.append(q)
	for i in count:
		var c := {jacket = COLOURS[r.randi() % 8], jeans = COLOURS[[1, 5, 5, 2][r.randi() % 4]], pack = COLOURS[r.randi() % 8], cap = COLOURS[r.randi() % 8], hair = [Color(0.02, 0.015, 0.012), Color(0.09, 0.045, 0.02), Color(0.35, 0.33, 0.31)][r.randi() % 3]}
		c.brim = c.cap
		var tone: Color = [Color(0.44, 0.26, 0.17), Color(0.60, 0.38, 0.27), Color(0.24, 0.13, 0.08), Color(0.52, 0.33, 0.22)][r.randi() % 4]
		c.skin = tone
		c.face = tone
		var n := Person.new(c)
		n.scale = Vector3.ONE * r.randf_range(0.90, 1.04)
		n.body.visibility_range_end = 120.0
		add_child(n)
		folk.append({n = n, path = long[(i * 7) % long.size()], at = r.randf() * 30.0, dir = 1.0 if r.randf() < 0.5 else -1.0, v = r.randf_range(1.15, 1.5), side = r.randf_range(0.35, 0.8)})


func _process(dt: float) -> void:
	for f: Dictionary in folk:
		f.at += f.v * f.dir * dt
		var a := maxf(f.at, 0.0)
		var ok := false
		for i in f.path.size() - 1:
			var p := Vector2(f.path[i][0], f.path[i][1])
			var q := Vector2(f.path[i + 1][0], f.path[i + 1][1])
			var l := p.distance_to(q)
			if a <= l and l > 0.01:
				var d := (q - p) / l * float(f.dir)
				var g := p.lerp(q, a / l) + Vector2(d.y, -d.x) * float(f.side)
				var n: Person = f.n
				n.position = Vector3(g.x, park.height(g) , -g.y)
				n.rotation.y = lerp_angle(n.rotation.y, atan2(-d.x, d.y), 1.0 - exp(-4.0 * dt))
				ok = true
				break
			a -= l
		if not ok or f.at < 0.0:
			f.at = clampf(f.at, 0.0, INF) if f.at < 0.0 else f.at - f.v * dt * 2.0
			f.dir = -f.dir
		f.n.show_speed(f.v)
