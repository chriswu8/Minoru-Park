class_name ParkWalker
extends CharacterBody3D
## You: walk, run, hop, climb steps.  The camera follows behind and can be swung around with the mouse.
## The surface of a swimming pool carries you, so stepping in turns walking into swimming and any side is a way out.

const WALK := 2.4
const SWIM := 1.4
const SPRINT := 2.4              # fast swimming
const RUN := 10.0
const STEP := 0.40
var park: Park
var person: Person
var swimmer: Person
var wet := false
var tall := 1.62                 # height of the eyes above the feet
var camera := Camera3D.new()
var yaw := 0.0
var pitch := -0.10
var zoom := 3.6
var first := false
var facing := 0.0
var smooth_y := 0.0
var cam_len := 3.6
var dry := Vector3.ZERO
var slow := 0.0
var returns := 0                 # how often you had to be put back on dry land
var auto_scale := true
var water := -0.38


func _ready() -> void:
	collision_layer = 2
	collision_mask = 1
	floor_max_angle = deg_to_rad(50)
	floor_snap_length = 0.35
	var cs := CollisionShape3D.new()
	cs.shape = CapsuleShape3D.new()
	cs.shape.radius = 0.25
	cs.shape.height = 1.74
	cs.position.y = 0.87
	add_child(cs)
	person = Person.new()
	person.top_level = true
	add_child(person)
	swimmer = Person.new(Centre.outfit("swim", RandomNumberGenerator.new(), Color(0.44, 0.255, 0.17)), "active")
	swimmer.top_level = true
	swimmer.visible = false
	add_child(swimmer)
	for p: Person in [person, swimmer]:
		p.body.layers = 1 | Park.INSIDE
	camera.top_level = true
	camera.fov = 60
	camera.near = 0.08
	camera.far = 3600
	add_child(camera)
	camera.make_current()


func place(p: Vector3, y: float) -> void:
	var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 3.0, p + Vector3.DOWN * 4.0, 1)
	var h := get_world_3d().direct_space_state.intersect_ray(q)
	global_position = (h.position if h else p) + Vector3.UP * 0.03
	velocity = Vector3.ZERO
	yaw = y
	facing = y
	pitch = -0.10
	dry = global_position
	smooth_y = global_position.y
	reset_physics_interpolation()


func look(d: Vector2) -> void:
	yaw = wrapf(yaw - d.x, -PI, PI)
	pitch = clampf(pitch - d.y, -1.2, 1.1 if first else 0.55)


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion:
		look(e.relative * 0.0022)
	elif e is InputEventMouseButton and e.pressed:
		if e.button_index == MOUSE_BUTTON_WHEEL_UP:
			zoom = maxf(1.6, zoom - 0.35)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			zoom = minf(9.0, zoom + 0.35)
	elif e.is_action_pressed("view"):
		first = not first


func _physics_process(dt: float) -> void:
	if not is_processing_unhandled_input():
		return
	var i := Input.get_vector("left", "right", "forward", "back")
	var v := Vector3(i.x, 0, i.y).rotated(Vector3.UP, yaw)
	var fast := Input.is_action_pressed("run")
	move(v * ((SPRINT if fast else SWIM) if wet else (RUN if fast else WALK)), Input.is_action_just_pressed("jump") and not wet, dt)


func move(want: Vector3, jump: bool, dt: float) -> void:
	var on := is_on_floor()
	var v := Vector3(velocity.x, 0, velocity.z).lerp(want, 1.0 - exp(-(9.0 if on else 2.0) * dt))
	velocity.x = v.x
	velocity.z = v.z
	if not on:
		velocity.y -= 10.5 * dt
	elif jump:
		velocity.y = 3.5
	# the lake is too deep to wade: follow the shore instead
	var before := global_position
	v = _keep_dry(v, dt)
	velocity.x = v.x
	velocity.z = v.z
	if on and not jump and v.length() > 0.2:
		_step_up(v * dt)
	move_and_slide()
	# a rock or kerb that you have walked into: undo the step and slide along it, instead of being shoved out
	for c in get_slide_collision_count():
		var hit := get_slide_collision(c)
		if hit.get_depth() > 0.15:
			global_position = before
			velocity = (velocity * Vector3(1, 0, 1)).slide(hit.get_normal())
			break
	# once in a long while the physics engine flings you metres aside on open ground: take the plain step instead
	var gone := Vector2(global_position.x - before.x, global_position.z - before.z).length()
	if gone > v.length() * dt * 1.5 + 0.6:
		global_position = before
		if not test_move(global_transform.translated(Vector3.UP * 0.05), v * dt):
			global_position += v * dt
		velocity = v
	if _deep(global_position):
		if _deep(before):
			returns += 1
			global_position = dry
			velocity = Vector3.ZERO
		else:                    # one step too far: undo just that step and keep going along the edge
			global_position.x = before.x
			global_position.z = before.z
			velocity.x *= 0.5
			velocity.z *= 0.5
	elif global_position.y < -8.0:
		returns += 1
		global_position = dry
		velocity = Vector3.ZERO
	elif is_on_floor():
		dry = global_position
	wet = is_on_floor() and park.in_pool(global_position)
	global_position.x = clampf(global_position.x, -392.0, 412.0)
	global_position.z = clampf(global_position.z, -432.0, 512.0)


## True over water that is too deep to stand in; bridges and dry hollows are fine.
func _deep(p: Vector3) -> bool:
	if not park.in_lake(p):
		return false
	var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 0.6, p + Vector3.DOWN * 4.0, 1)
	var h := get_world_3d().direct_space_state.intersect_ray(q)
	return not h or h.position.y < water - 0.22


func _keep_dry(v: Vector3, dt: float) -> Vector3:
	var ahead := func(u: Vector3) -> bool: return _deep(global_position + u * dt) or _deep(global_position + u * dt + u.normalized() * 0.12)
	if v.length() < 0.05 or not ahead.call(v):
		return v
	for a: float in [0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4]:
		for s: float in [a, -a]:
			var u := v.rotated(Vector3.UP, s) * cos(a)
			if not ahead.call(u):
				return u
	return Vector3.ZERO


func _step_up(motion: Vector3) -> void:
	if not test_move(global_transform, motion.normalized() * maxf(motion.length(), 0.07)):
		return
	var lift := Vector3.UP * STEP
	var up := KinematicCollision3D.new()
	if test_move(global_transform, lift, up):
		lift = up.get_travel()
	if lift.y < 0.03:
		return
	# reach a little further when a kerb is met at a shallow angle
	for reach: float in [0.07, 0.13, 0.20, 0.27]:
		var t := global_transform.translated(lift)
		var probe := motion.normalized() * reach
		if test_move(t, probe):
			return
		t.origin += probe
		var down := KinematicCollision3D.new()
		if test_move(t, -lift, down) and down.get_normal().y > 0.66:
			var rise := lift.y + down.get_travel().y
			if rise > 0.02:
				global_position += Vector3.UP * (rise + 0.005) + probe * 0.6
			return


func _process(dt: float) -> void:
	var p := get_global_transform_interpolated().origin
	smooth_y = lerpf(smooth_y, p.y, 1.0 - exp(-13.0 * dt)) if absf(smooth_y - p.y) < 0.8 else p.y
	var v := Vector2(velocity.x, velocity.z)
	if v.length() > 0.3:
		facing = lerp_angle(facing, atan2(-v.x, -v.y), 1.0 - exp(-9.0 * dt))
	person.visible = not first and not wet
	swimmer.visible = not first and wet
	var shown := swimmer if wet else person
	shown.global_position = Vector3(p.x, smooth_y, p.z)
	shown.rotation.y = facing
	if wet:
		shown.show_swim(v.length())
	else:
		shown.show_speed(v.length())
	tall = lerpf(tall, (0.35 if first else 0.7) if wet else 1.62, 1.0 - exp(-5.0 * dt))
	var stick := Input.get_vector("look_left", "look_right", "look_up", "look_down")
	look(stick * 2.2 * dt)
	var eye := Vector3(p.x, smooth_y + tall, p.z)
	var b := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch)
	if first:
		camera.global_transform = Transform3D(b, eye)
	else:
		# swing in close when a wall or trunk is in the way
		var pivot := eye + Basis(Vector3.UP, yaw) * Vector3(0.28, 0.02, 0)
		var to := b * Vector3(0, 0.12, zoom)
		var q := PhysicsRayQueryParameters3D.create(pivot, pivot + to * 1.06, 1)
		var h := get_world_3d().direct_space_state.intersect_ray(q)
		var l := zoom if not h else clampf(pivot.distance_to(h.position) - 0.22, 0.7, zoom)
		cam_len = minf(l, lerpf(cam_len, l, 1.0 - exp(-4.0 * dt)))
		camera.global_transform = Transform3D(b, pivot + to.normalized() * cam_len)
		camera.global_position.y = maxf(camera.global_position.y, water + 0.25)
	park.refresh(camera.global_position)
	# keep it smooth: draw at a slightly lower resolution if this computer struggles
	if auto_scale:
		slow = clampf(slow + (dt if dt > 1.0 / 40.0 else -dt * 0.5), 0.0, 4.0)
		if slow > 2.5 and get_viewport().scaling_3d_scale > 0.68:
			get_viewport().scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR
			get_viewport().scaling_3d_scale -= 0.11
			slow = 0.0
