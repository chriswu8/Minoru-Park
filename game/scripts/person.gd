class_name Person
extends Node3D
## The figure you see: stands, walks, jogs and runs to match the real speed over the ground, swims, and works out.

# name, metres per full cycle (as in make_person.py), used up to this speed
const GAITS := [["walk", 1.36, 1.8], ["brisk", 1.72, 2.9], ["jog", 2.35, 5.5], ["run", 4.3, INF]]
const STEPS := ["walk", "brisk", "jog", "run"]
var anim: AnimationPlayer
var body: MeshInstance3D
var now := "idle"


func _init(colours := {}, model := "person") -> void:
	var s: Node3D = load("res://assets/%s.glb" % model).instantiate()
	add_child(s)
	anim = s.find_child("AnimationPlayer", true, false)
	body = s.find_child("Body", true, false)
	for n in anim.get_animation_list():
		anim.get_animation(n).loop_mode = Animation.LOOP_LINEAR
	for i in body.mesh.get_surface_count():
		var m: StandardMaterial3D = body.mesh.surface_get_material(i).duplicate()
		var n := m.resource_name
		if colours.has(n):
			m.albedo_color = colours[n]
		m.metallic_specular = 0.25
		if n in ["jacket", "jeans", "pack", "cap", "top", "shorts"]:
			m.rim_enabled = true
			m.rim = 0.25
			m.rim_tint = 0.6
		if n == "glasses":
			m.metallic_specular = 0.9
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
		if n in ["cap", "brim", "hair"]:
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
		body.set_surface_override_material(i, m)
	anim.play("idle")


## Picks the way of moving that people use at this speed; the feet keep pace with the ground.
func show_speed(v: float) -> void:
	if v < 0.25:
		_play("idle", 1.0)
		return
	for g: Array in GAITS:
		if v < g[2]:
			_play(g[0], v / g[1])
			return


func show_swim(v: float) -> void:
	if v < 0.25:
		act("tread")
	else:
		_play("swim", v / 2.1)


## Something done on the spot, such as "bike" or "yoga"; rate 1 is the usual pace.
func act(n: String, rate := 1.0) -> void:
	_play(n, rate / anim.get_animation(n).length)


func _play(n: String, cycles: float) -> void:
	var l := anim.get_animation(n).length
	if n != now:
		# change step in mid-stride: the same foot stays forward
		var p := fposmod(anim.current_animation_position / maxf(anim.current_animation_length, 0.01), 1.0)
		var keep := now in STEPS and n in STEPS
		now = n
		anim.play(n, 0.22)
		if keep:
			anim.seek(p * l, false)
	anim.speed_scale = cycles * l


## Something held in both hands, or across the shoulders.
func hold(what: String) -> void:
	var sk: Skeleton3D = find_child("Skeleton3D", true, false)
	for b: String in ["chest"] if what == "bar" else ["handL", "handR"]:
		var at := BoneAttachment3D.new()
		sk.add_child(at)
		at.bone_name = b
		var rest := sk.get_bone_global_rest(sk.find_bone(b)).affine_inverse()
		var grip := Node3D.new()
		at.add_child(grip)
		# laid across the shoulders, or front to back in the palm
		var spot := Vector3(0, 1.475, 0.135) if what == "bar" else sk.get_bone_global_rest(sk.find_bone(b)) * Vector3(0, 0.085, 0)
		grip.transform = rest * Transform3D(Basis(Vector3.BACK, PI / 2) if what == "bar" else Basis(Vector3.RIGHT, PI / 2), spot)
		var long := 1.9 if what == "bar" else 0.13
		_rod(grip, 0.014, long, 0.0, Color(0.6, 0.6, 0.62))
		for s: float in [-1.0, 1.0]:
			_rod(grip, 0.21 if what == "bar" else 0.05, 0.05 if what == "bar" else 0.07, s * (long / 2.0 - 0.05 if what == "bar" else 0.09), Color(0.05, 0.05, 0.055))


func _rod(to: Node3D, r: float, l: float, y: float, c: Color) -> void:
	var m := MeshInstance3D.new()
	var g := CylinderMesh.new()
	g.top_radius = r
	g.bottom_radius = r
	g.height = l
	g.radial_segments = 14
	g.rings = 1
	var s := StandardMaterial3D.new()
	s.albedo_color = c
	s.roughness = 0.5
	g.material = s
	m.mesh = g
	m.position.y = y
	m.layers = body.layers
	m.visibility_range_end = 40.0
	to.add_child(m)
