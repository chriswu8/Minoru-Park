class_name Person
extends Node3D
## The figure you see: blends standing, walking and running to match the real speed over the ground.

const WALK_STRIDE := 1.42        # metres per full walk cycle
const RUN_STRIDE := 2.75
var anim: AnimationPlayer
var body: MeshInstance3D
var now := "idle"


func _init(colours := {}) -> void:
	var s: Node3D = load("res://assets/person.glb").instantiate()
	s.rotation.y = PI            # modelled facing north, which is -Z here
	s.rotation.y = 0.0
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
		if n in ["jacket", "jeans", "pack", "cap"]:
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


func show_speed(v: float) -> void:
	var want := "idle" if v < 0.25 else "walk" if v < 4.0 else "run"
	if want != now:
		now = want
		var p := fposmod(anim.current_animation_position / maxf(anim.current_animation_length, 0.01), 1.0)
		var keep := want != "idle" and anim.current_animation != "idle"
		anim.play(want, 0.22)
		if keep:
			anim.seek(p * anim.current_animation_length, false)
	if want == "walk":
		anim.speed_scale = v / (WALK_STRIDE * maxf(1.0, pow(v / 1.75, 0.55))) * anim.current_animation_length
	elif want == "run":
		anim.speed_scale = v / (RUN_STRIDE * maxf(1.0, pow(v / 5.2, 0.7))) * anim.current_animation_length
	else:
		anim.speed_scale = 1.0
