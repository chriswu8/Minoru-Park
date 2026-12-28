extends Node3D
## Minoru Park: puts the park, you, the other visitors and the menus together.

const KEYS := {forward = [KEY_W, KEY_UP], back = [KEY_S, KEY_DOWN], left = [KEY_A, KEY_LEFT], right = [KEY_D, KEY_RIGHT], run = [KEY_SHIFT], jump = [KEY_SPACE], view = [KEY_V], map = [KEY_M], menu = [KEY_ESCAPE]}
const PAD := {forward = [JOY_AXIS_LEFT_Y, -1.0], back = [JOY_AXIS_LEFT_Y, 1.0], left = [JOY_AXIS_LEFT_X, -1.0], right = [JOY_AXIS_LEFT_X, 1.0], look_left = [JOY_AXIS_RIGHT_X, -1.0], look_right = [JOY_AXIS_RIGHT_X, 1.0], look_up = [JOY_AXIS_RIGHT_Y, -1.0], look_down = [JOY_AXIS_RIGHT_Y, 1.0], run = [JOY_AXIS_TRIGGER_RIGHT, 1.0]}
var park := Park.new()
var walker := ParkWalker.new()
var crowd := Crowd.new()
var flock := Flock.new()
var centre := Centre.new()
var hud := ParkHud.new()
var cam: Camera3D


func _ready() -> void:
	for a: String in KEYS.keys() + PAD.keys():
		if not InputMap.has_action(a):
			InputMap.add_action(a, 0.2)
	for a: String in KEYS:
		for k: int in KEYS[a]:
			var e := InputEventKey.new()
			e.physical_keycode = k
			InputMap.action_add_event(a, e)
	for a: String in PAD:
		var e := InputEventJoypadMotion.new()
		e.axis = PAD[a][0]
		e.axis_value = PAD[a][1]
		InputMap.action_add_event(a, e)
	add_child(park)
	park.build()
	walker.park = park
	add_child(walker)
	add_child(crowd)
	crowd.start(park)
	add_child(flock)
	flock.start(park, walker)
	add_child(centre)
	centre.start(park, walker)
	add_child(hud)
	hud.go.connect(travel)
	cam = walker.camera
	await get_tree().physics_frame
	await get_tree().physics_frame
	travel(ParkHud.PLACES[0])
	hud.pause()
	var a := OS.get_cmdline_user_args()
	if a.has("--test"):
		hud.hold_mouse = false
		get_window().unfocusable = true
		get_window().mouse_passthrough = true
		var t: Node = load("res://tests/bot.gd").new()
		t.main = self
		t.args = a.slice(a.find("--test") + 1)
		add_child(t)


func travel(p: Dictionary) -> void:
	var d := Vector2(p.look[0] - p.at[0], p.look[1] - p.at[1])
	walker.place(Park.at(p.at[0], p.at[1], 1.0), atan2(-d.x, d.y))


func _process(_dt: float) -> void:
	walker.set_process_unhandled_input(not hud.busy())
	hud.follow(walker.global_position, walker.yaw)
