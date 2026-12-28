extends Node
## look <folder> [names]: pictures and frame times from set places
var main: Node3D
var args: PackedStringArray
const VIEWS := {
	# close views of pieces that might float; the sixth number is the height looked at
	f_pav = [66, 243, 1.7, 68.8, 254, 3.0], f_wash = [-68, -146, 1.7, -58, -136, 2.8], f_wash2 = [-70, -112, 1.7, -59, -121, 2.8], f_spire = [-141, 109, 1.7, -149, 116.5, 11.0], f_chback = [-166, 122, 9.0, -155, 116, 7.5], f_gate2 = [-201, 101, 1.7, -206, 109, 6.3], f_eave = [-318, -200, 1.7, -300, -190, 6.0], f_canopy = [380, 194, 1.7, 391, 198, 2.0], f_win = [-151, 122, 1.7, -157, 116.7, 2.4], f_steel = [-163, 106, 1.7, -155.7, 113.2, 6.5],
	f_play = [24, -147, 1.7, 31, -139.5, 2.5], f_orange = [-29, 203, 1.7, -30.2, 209, 0.7], f_seats = [-203, 104, 3.5, -207, 109, 6.8], f_rock = [22, 165.5, 1.7, 19.4, 168.8, 0.0], f_sign1 = [222, -278, 1.7, 228, -272.5, 4.5], f_sign2 = [92, -255, 1.7, 93, -244.5, 4.2], f_sign3 = [-67, -267, 1.7, -76.2, -267, 4.4],
	f_stand = [28, -243, 1.7, 46, -243, 6.0], f_edge = [380, 188, 1.7, 391, 198, 3.0], f_house = [-318, -200, 1.7, -335, -207, 6.0], f_house2 = [-318, -447, 1.7, -303, -427, 9.0],
	lake = [-52, 349, 1.7, 0, 300], plaza = [16, 270, 1.7, 5, 250], jolt = [234, -143, 2.2, 231.5, -140], jolt2 = [-58, -366, 1.8, -60.3, -370.2], table = [27, 180, 2, 24, 173], chairs = [-48, 299, 1.7, -52, 302], hoops = [-52, -318, 1.7, -58, -323], sign = [-196, 96, 3, -206, 109], bridge = [-34, 268, 1.7, 10, 258], boardwalk = [-27, 188, 1.7, -30, 215], island = [8, 316, 1.7, -20, 308],
	chapel = [-122, 121, 1.7, -152, 113], chapel2 = [-131, 116, 1.7, -150, 114], entrance = [222, -276, 1.7, 236, -262], shore = [-68, 300, 1.7, -40, 318], people = [16, 330, 2.2, 0, 300], garden = [-112, 137, 1.7, -128, 126], woods = [-30, 95, 1.7, 40, 120], library = [203, -290, 1.7, 226, -262], fountain = [178, -276, 1.7, 192, -266],
	# inside the Centre for Active Living
	i_door = [-68, -264, 1.7, -90, -270, 1.6], i_lobby = [-79, -266, 1.8, -98, -274, 1.5], i_bistro = [-84, -262.5, 1.8, -103, -254, 1.2], i_lounge = [-80, -281, 1.8, -90, -293, 1.0], i_lockers = [-99, -276, 1.7, -112, -276, 1.4], i_lap = [-134.6, -254, 2.2, -156, -266, 0.2], i_lap2 = [-163.5, -274.6, 2.2, -148, -262, 0.2], i_swim = [-147, -254.2, 1.3, -150, -259.5, 0.0], i_climb = [-151, -254, 1.8, -163, -264, 1.8], i_teach = [-134.8, -236.5, 2.2, -152, -246, 0.2], i_leisure = [-114.6, -236, 2.2, -127, -250, 0.4], i_hot = [-114.8, -266, 2.0, -126, -275, 0.0], i_sauna = [-119, -285, 1.8, -127, -290, 1.4], i_stand = [-141, -277.5, 2.0, -141, -290, 1.0],
	i_gym = [-92, -298, 1.8, -88, -330, 1.0], i_tread = [-81.4, -313.5, 1.8, -86.5, -323, 1.0], i_bikes = [-88, -312.6, 1.7, -91.5, -322, 0.9], i_rows = [-95.6, -297, 1.5, -99, -301, 0.7], i_weights = [-94, -324, 1.8, -103, -328, 1.0], i_yoga = [-106.5, -299, 2.0, -117, -318, 0.8], i_seniors = [-131, -228.5, 1.9, -148, -219, 1.0], i_seniors2 = [-110.5, -229.5, 1.9, -125, -219, 0.9], i_track = [-62, -322, 1.7, -85, -322, 1.5],
	centre = [-64, -240, 1.7, -100, -270], centre2 = [-64, -335, 1.7, -100, -300], track = [-46, -190, 1.7, 30, -250], stand = [20, -215, 1.7, 47, -245], diamond = [-70, -72, 1.7, -130, -130], soccer = [-80, 14, 1.7, -140, -30],
	tennis = [-192, -100, 1.7, -205, -150], bowls = [30, 262, 1.7, 55, 290], play = [18, -165, 1.7, 32, -138], cars = [0, -340, 1.7, 40, -300], arenas = [92, -262, 1.7, 90, -240], oval = [-45, 40, 1.7, 60, -40], theatre = [-190, 95, 1.7, -215, 125],
	deck1 = [6.6, 313.4, 2.4, -14, 311.4], deck2 = [1.5, 262.5, 2.4, -20, 255], deck3 = [-29, 217, 2.4, -22, 235], canal1 = [2, 134, 2.4, 2, 118], canal2 = [-90, 117, 2.4, -80, 103], round = [31.5, -151.5, 1.9, 35, -155], trunks = [-22, 135, 2.2, -10, 128], air = [60, 480, 110, -10, 150], air2 = [-250, -420, 120, 0, -200], falls = [-50, 341.5, 1.7, -52.5, 348], turf = [-70, 60, 1.6, -60, 63]}

func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	main.walker.auto_scale = false
	call(args[0])

func _free_camera() -> void:
	main.hud.visible = false
	main.walker.set_process(false)
	main.walker.person.visible = false
	main.cam.fov = 62

func look() -> void:
	_free_camera()
	var names := args.slice(2) if args.size() > 2 else PackedStringArray(VIEWS.keys())
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	for n in names:
		var v: Array = VIEWS[n]
		var g := main.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(Park.at(v[0], v[1], 60), Park.at(v[0], v[1], -5)))
		var y: float = g.position.y if g and v[2] < 20 else 0.0
		if n.begins_with("i_"): y = 0.03
		main.cam.position = Park.at(v[0], v[1], y + v[2])
		main.cam.look_at(Park.at(v[3], v[4], v[5] if v.size() > 5 else y + (v[2] if v[2] < 20 else 0.0)))
		main.park.refresh(main.cam.position, true)
		if n.begins_with("i_"): await get_tree().create_timer(0.5).timeout
		for i in 12:
			await get_tree().process_frame
		var t0 := Time.get_ticks_usec()
		var gpu := 0.0
		for i in 16:
			await get_tree().process_frame
			gpu += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()) / 16.0
		print("note %s: %.1f ms a frame, gpu %.1f, %.2f M triangles, %d draws" % [n, (Time.get_ticks_usec() - t0) / 16000.0, gpu, Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)])
		get_viewport().get_texture().get_image().save_png("%s/m_%s.png" % [args[1], n])
	print("RESULT look: PASS")
	get_tree().quit()

## cost <view>: how much time each feature takes
func cost() -> void:
	var v: Array = VIEWS[args[1]]
	var P: Park = main.park
	_free_camera()
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	main.cam.position = Park.at(v[0], v[1], v[2])
	main.cam.look_at(Park.at(v[3], v[4], v[2]))
	P.refresh(main.cam.position, true)
	var set_near := func(on: bool, d: Dictionary): for m: MultiMesh in d.values(): for c in P.get_children(): if c is MultiMeshInstance3D and c.multimesh == m: c.visible = on
	var flips := {
		all = func(_o): pass, ssr = func(o): P.env.ssr_enabled = o, ssao = func(o): P.env.ssao_enabled = o, glow = func(o): P.env.glow_enabled = o, shadow = func(o): P.sun.shadow_enabled = o,
		msaa = func(o): get_viewport().msaa_3d = 1 if o else 0, tufts = func(o): P.tufts.visible = o, near = func(o): set_near.call(o, P.near_mm), mid = func(o): set_near.call(o, P.mid_mm), half = func(o): get_viewport().scaling_3d_scale = 1.0 if o else 0.7}
	for n: String in flips:
		flips[n].call(false)
		for i in 25:
			await get_tree().process_frame
		var g := 0.0
		for i in 20:
			await get_tree().process_frame
			g += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()) / 20.0
		print("note without %s: %.1f ms" % [n, g])
		flips[n].call(true)
	print("RESULT cost: PASS")
	get_tree().quit()

## walk <share> <of>: follows every park path both ways with the real walking code
func walk() -> void:
	main.hud.resume()
	var w: ParkWalker = main.walker
	w.set_physics_process(false)
	w.set_process(false)
	main.crowd.set_process(false)
	var share := int(args[1]) if args.size() > 1 else 0
	var of := int(args[2]) if args.size() > 2 else 1
	var bad := 0
	var metres := 0.0
	var P: Array = main.park.data.paths
	await get_tree().physics_frame
	for k in P.size() * 2:
		if (k / 2) % of != share:
			continue
		var q: Array = P[k / 2].duplicate()
		if k % 2:
			q.reverse()
		w.place(Park.at(q[0][0], q[0][1], 0.6), 0.0)
		for j in range(1, q.size()):
			var goal := Park.at(q[j][0], q[j][1])
			var far := Vector2(goal.x - w.global_position.x, goal.z - w.global_position.z).length()
			metres += far
			var start := w.global_position
			var left := 0
			for side: float in [1.0, -1.0]:        # step round an obstacle on one side, then try the other
				w.global_position = start
				left = int(far / 3.5 * 60.0 * 2.5) + 1500
				var turn := 0
				var tries := 0
				var aside := Vector3.ZERO
				var best := 1e9
				var still := 0
				while left > 0:
					left -= 1
					var d := goal - w.global_position
					d.y = 0
					if d.length() < 1.1:
						break
					if d.length() < best - 0.02:
						best = d.length()
						still = 0
					else:
						still += 1
					if still > 20 and turn == 0:
						tries += 1
						turn = mini(30 + 12 * tries, 120)
						aside = d.normalized().rotated(Vector3.UP, 1.45 * side)
						still = 0
						best = 1e9
					var dir := d.normalized()
					if turn > 0:
						turn -= 1
						still = 0
						best = 1e9
						dir = aside
					w.move(dir * 3.5, false, 1.0 / 60.0)
				if left > 0:
					break
			if left <= 0:
				bad += 1
				var hit := w.get_last_slide_collision()
				print("FAIL path %d %s: stuck at (%.1f, %.1f) going to (%.1f, %.1f) against %s" % [k / 2, "back" if k % 2 else "there", w.global_position.x, -w.global_position.z, q[j][0], q[j][1], hit.get_collider().get_parent().name if hit else "nothing"])
				break
		await get_tree().physics_frame      # steps are only even on physics frames
	print("note share %d: %.1f km walked" % [share, metres / 1000.0])
	print("RESULT walk %d: " % share, "PASS" if bad == 0 else "FAIL %d" % bad)
	get_tree().quit()

## edges: the lakes, railings and map border must hold; every place on the map must be a good spot to stand
func edges() -> void:
	main.hud.resume()
	var w: ParkWalker = main.walker
	w.set_physics_process(false)
	var bad := 0
	for s in 48:
		var c := Vector2(-35, 322) if s < 24 else Vector2(8, 182)
		var a := TAU * s / 24.0
		w.place(Park.at(c.x + cos(a) * 62.0, c.y + sin(a) * 40.0, 1.0), 0.0)
		if w.global_position.y < -0.5:
			continue
		for i in 60 * 14:
			var d := Park.at(c.x, c.y) - w.global_position
			d.y = 0
			w.move(d.normalized() * 10.0, i % 50 == 0, 1.0 / 60.0)
			if i % 10 == 0:
				await get_tree().physics_frame
		if w.global_position.y < -0.75:
			bad += 1
			print("FAIL in the water at (%.1f, %.1f) %.2f" % [w.global_position.x, -w.global_position.z, w.global_position.y])
	for p: Dictionary in ParkHud.PLACES:
		main.travel(p)
		for i in 60:
			w.move(Vector3.ZERO, false, 1.0 / 60.0)
		var from := w.global_position
		var most := 0.0
		for k in 8:
			main.travel(p)
			for i in 60:
				w.move(Vector3(3, 0, 0).rotated(Vector3.UP, TAU * k / 8.0), false, 1.0 / 60.0)
			most += 1.0 if w.global_position.distance_to(from) > 1.5 else 0.0
			await get_tree().physics_frame
		if most < 4 or absf(from.y) > 1.2:
			bad += 1
			print("FAIL place %s: height %.2f, free ways %d" % [p.name, from.y, int(most)])
	print("RESULT edges: ", "PASS" if bad == 0 else "FAIL %d" % bad)
	get_tree().quit()

## centre: through the door, round every room, for a swim in each pool and out again; then pushes at every pool edge
func centre() -> void:
	main.hud.resume()
	var w: ParkWalker = main.walker
	w.set_physics_process(false)
	w.set_process(false)
	var P: Park = main.park
	var bad := []
	var swam := {}
	w.place(Park.at(-66, -270.7, 1), 0.0)
	# x, y, and what is expected there
	var route := [[-72, -270.7, "dry"], [-80, -270.7, "dry"], [-90, -262, "dry"], [-95, -260, "dry"], [-109.5, -259, "dry"], [-110.8, -249, "dry"], [-110.8, -229, "dry"], [-112, -224.2, "dry"], [-138, -223.2, "dry"], [-111, -223.6, "dry"], [-110.8, -240, "dry"], [-110.8, -249.7, "dry"], [-114.6, -249.7, "dry"], [-125, -249, "wet"], [-124, -243.5, "wet"], [-134.7, -249, "dry"], [-134.7, -253.2, "dry"], [-144, -253.4, "dry"], [-144, -246, "wet"], [-144, -236.4, "dry"], [-138, -236.4, "dry"], [-134.8, -238.5, "dry"], [-134.7, -253.4, "dry"], [-143, -253.4, "dry"], [-143, -264, "wet"], [-143, -274.7, "dry"], [-134.4, -275, "dry"], [-131.5, -281, "dry"], [-127, -281, "dry"], [-127, -273, "wet"], [-120.8, -273.6, "dry"], [-118.2, -271.4, "wet"], [-116.6, -276.5, "dry"], [-118.2, -282.3, "wet"], [-115.5, -278.5, "dry"], [-114, -276, "dry"], [-97, -276, "dry"], [-94.6, -280, "dry"], [-89, -285.5, "dry"], [-89, -297, "dry"], [-92.5, -310, "dry"], [-103, -310.6, "dry"], [-107, -310, "dry"], [-107, -300, "dry"], [-107, -310, "dry"], [-103, -310.4, "dry"], [-94, -309, "dry"], [-94, -338, "dry"], [-91.5, -309, "dry"], [-89, -297, "dry"], [-89, -285, "dry"], [-84, -275, "dry"], [-79, -270.7, "dry"], [-68, -270.7, "dry"]]
	for g: Array in route:
		var best := 1e9
		var still := 0
		while still < 90:
			var d := Park.at(g[0], g[1]) - w.global_position
			d.y = 0
			if d.length() < 0.35:
				break
			if d.length() < best - 0.01:
				best = d.length()
				still = 0
			else:
				still += 1
			w.move(d.normalized() * (ParkWalker.SWIM if w.wet else ParkWalker.WALK), false, 1.0 / 60.0)
		if still >= 90:
			var hit := w.get_last_slide_collision()
			bad.append("stuck at (%.1f, %.1f, %.2f) going to (%.1f, %.1f) against %s" % [w.global_position.x, -w.global_position.z, w.global_position.y, g[0], g[1], str(hit.get_position()) if hit else "nothing"])
			w.place(Park.at(g[0], g[1], 1), 0.0)
			w.move(Vector3.ZERO, false, 1.0 / 60.0)
		if w.wet != (g[2] == "wet"): bad.append("should be %s at (%.1f, %.1f), height %.2f" % [g[2], g[0], g[1], w.global_position.y])
		await get_tree().physics_frame
	# into each pool from its middle, then out over the edge in twelve directions
	for t: Array in P.data.pools:
		var c := Vector2.ZERO
		for v: Array in t: c += Vector2(v[0], v[1]) / t.size()
		for k in 12:
			var from := c if absf(c.x + 124.4) > 1.0 or absf(c.y + 250.0) > 3.0 else c + Vector2(0, 7)
			w.place(Park.at(from.x, from.y, 0.4), 0.0)
			for i in 30: w.move(Vector3.ZERO, false, 1.0 / 60.0)
			var low := w.global_position.y
			for i in 60 * 16:
				w.move(Vector3(ParkWalker.SPRINT, 0, 0).rotated(Vector3.UP, TAU * k / 12.0), false, 1.0 / 60.0)
				low = minf(low, w.global_position.y)
				if i > 10 and not w.wet: break
			swam[k] = swam.get(k, 0) + (0 if w.wet else 1)
			if low < -0.2: bad.append("sank to %.2f in the pool at (%.1f, %.1f)" % [low, c.x, c.y])
			await get_tree().physics_frame
	var least: int = swam.values().min()
	print("note ways out of the pools per direction ", swam)
	if least < P.data.pools.size() - 1: bad.append("cannot climb out")
	for b in bad: print("FAIL ", b)
	print("RESULT centre: ", "PASS" if bad.is_empty() else "FAIL %d" % bad.size())
	get_tree().quit()

## gait <folder>: your own character seen from the side while walking, jogging, running and swimming
func gait() -> void:
	main.hud.resume()
	main.hud.visible = false
	var w: ParkWalker = main.walker
	w.set_physics_process(false)
	var n := 0
	for r: Array in [[-46, -195, ParkWalker.WALK], [-46, -195, 4.0], [-46, -195, ParkWalker.RUN], [-139, -259.7, ParkWalker.SWIM]]:
		w.place(Park.at(r[0], r[1], 1), PI / 2.0)
		w.zoom = 3.0
		w.pitch = -0.15
		for i in 60:
			w.move(Vector3(-r[2], 0, 0), false, 1.0 / 60.0)
			w.facing = PI / 2.0
			w.yaw = 0.35
			await get_tree().physics_frame
		for k in 4:
			for i in 8:
				w.move(Vector3(-r[2], 0, 0), false, 1.0 / 60.0)
				await get_tree().physics_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/g_%d.png" % [args[1], n])
			n += 1
		print("note ", w.swimmer.now if w.wet else w.person.now)
	print("RESULT gait: PASS")
	get_tree().quit()

## play <folder>: a real session through the keyboard and mouse - menu, walking, running, first person, map travel
func play() -> void:
	var w: ParkWalker = main.walker
	var bad := []
	var key := func(k: int, down: bool):
		var e := InputEventKey.new()
		e.physical_keycode = k
		e.keycode = k
		e.pressed = down
		Input.parse_input_event(e)
	var wait := func(s: float): await get_tree().create_timer(s).timeout
	var shot := func(n: String): get_viewport().get_texture().get_image().save_png("%s/play_%s.png" % [args[1], n])
	get_window().focus_exited.connect(func(): print("note window lost the keyboard at %d ms" % Time.get_ticks_msec()))
	get_window().focus_entered.connect(func(): print("note window got the keyboard at %d ms" % Time.get_ticks_msec()))
	await wait.call(1.0)
	shot.call("menu")
	main.hud.card.find_child("Walk", true, false).pressed.emit()
	await wait.call(0.5)
	w.place(Park.at(-10, 0, 1), 0.0)
	await wait.call(0.3)
	var a := w.global_position
	key.call(KEY_W, true)
	await wait.call(3.0)
	shot.call("walk")
	var walked := w.global_position.distance_to(a)
	if walked < 3.5: bad.append("walked %.1f m" % walked)
	if not w.person.now in ["walk", "brisk"]: bad.append("no walk movement")
	key.call(KEY_SHIFT, true)
	a = w.global_position
	await wait.call(2.0)
	shot.call("run")
	if w.person.now != "run": bad.append("no run movement, forward %s, shift %s, focus %s, at %d ms" % [Input.is_action_pressed("forward"), Input.is_action_pressed("run"), get_window().has_focus(), Time.get_ticks_msec()])
	if w.global_position.distance_to(a) < 6.0: bad.append("ran %.1f m" % w.global_position.distance_to(a))
	key.call(KEY_SHIFT, false)
	key.call(KEY_W, false)
	await wait.call(0.8)
	if w.person.now != "idle": bad.append("does not stand still")
	var y := w.yaw
	var m := InputEventMouseMotion.new()
	m.relative = Vector2(300, 0)
	Input.parse_input_event(m)
	await wait.call(0.4)
	if absf(wrapf(w.yaw - y, -PI, PI)) < 0.4: bad.append("mouse does not turn")
	shot.call("turned")
	key.call(KEY_V, true)
	key.call(KEY_V, false)
	await wait.call(0.4)
	if not w.first or w.person.visible: bad.append("V does not switch view")
	key.call(KEY_V, true)
	key.call(KEY_V, false)
	key.call(KEY_M, true)
	key.call(KEY_M, false)
	await wait.call(0.5)
	if not main.hud.map.visible: bad.append("no map")
	shot.call("map")
	for i in [4, 15, 9, 13, 1, 2]:
		main.hud.open_map()
		await wait.call(0.1)
		main.hud.map.find_child("P%d" % i, true, false).pressed.emit()
		await wait.call(1.6)
		var g: Array = ParkHud.PLACES[i].at
		if Vector2(w.global_position.x - g[0], -w.global_position.z - g[1]).length() > 2.0: bad.append("map jump %d" % i)
		shot.call("place%d" % i)
	key.call(KEY_ESCAPE, true)
	key.call(KEY_ESCAPE, false)
	await wait.call(0.3)
	if not main.hud.card.visible: bad.append("no menu")
	for b in bad: print("FAIL ", b)
	print("RESULT play: ", "PASS" if bad.is_empty() else "FAIL")
	get_tree().quit()

## smooth: strolls round the lake with automatic resolution and reports the frame rate
func smooth() -> void:
	var w: ParkWalker = main.walker
	w.auto_scale = true
	main.hud.resume()
	w.set_physics_process(false)
	var route := [[-36, 350], [0, 338], [14, 318], [15, 285], [16, 266], [18, 235], [30, 205], [50, 190], [58, 172]]
	w.place(Park.at(-36, 350, 1), -PI / 2)
	var n := 0
	var t0 := Time.get_ticks_msec()
	var worst := 0.0
	var last := Time.get_ticks_usec()
	for g: Array in route:
		var give := 0
		while Vector2(g[0] - w.global_position.x, -g[1] - w.global_position.z).length() > 1.0 and give < 900:
			give += 1
			var d := Vector3(g[0] - w.global_position.x, 0, -g[1] - w.global_position.z).normalized()
			w.yaw = lerp_angle(w.yaw, atan2(-d.x, -d.z), 0.05)
			w.move(d * 5.2, false, 1.0 / 60.0)
			await get_tree().physics_frame
	n = Engine.get_frames_drawn()
	print("note %.0f s, %.0f fps now, drawing at %d%%" % [(Time.get_ticks_msec() - t0) / 1000.0, Engine.get_frames_per_second(), int(get_viewport().scaling_3d_scale * 100)])
	print("RESULT smooth: PASS")
	get_tree().quit()

## probe: height of the ground around spots given as x,y pairs
func probe() -> void:
	var sp := get_viewport().world_3d.direct_space_state
	for a in args.slice(1):
		var c := a.split_floats("/")
		print("note at ", a)
		for j in range(3, -4, -1):
			var row := ""
			for i in range(-3, 4):
				var p := Park.at(c[0] + i, c[1] + j)
				var h := sp.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3.UP * 2.6, p + Vector3.DOWN * 9.0))
				row += "%7.2f" % h.position.y if h else "   hole"
			print("note ", row)
	get_tree().quit()

## trace x0/y0 x1/y1: walks straight from one spot to another and says what is touched
func trace() -> void:
	var w: ParkWalker = main.walker
	main.hud.resume()
	w.set_physics_process(false)
	var a := args[1].split_floats("/")
	var b := args[2].split_floats("/")
	w.place(Park.at(a[0], a[1], 0.6), 0.0)
	for i in 160:
		var d := Park.at(b[0], b[1]) - w.global_position
		d.y = 0
		w.move(d.normalized() * 3.5, false, 1.0 / 60.0)
		if i % 16 == 0:
			var s := "note (%.2f, %.2f) h %.2f" % [w.global_position.x, -w.global_position.z, w.global_position.y]
			for k in w.get_slide_collision_count():
				var c := w.get_slide_collision(k)
				s += " | %s %s n%.2v at %.2v" % [c.get_collider().name, c.get_collider().get_parent().name, c.get_normal(), c.get_position()]
			print(s)
	get_tree().quit()

## stroll <folder>: walks a few routes as a player would and saves a picture every few metres
func stroll() -> void:
	var w: ParkWalker = main.walker
	main.hud.resume()
	main.hud.visible = false
	w.set_physics_process(false)
	var n := 0
	for r: Array in [[-36, 350.5, 1.3], [-10, 0, 0.0], [-64, -262, 3.0], [-22, 135, -1.6]]:
		w.place(Park.at(r[0], r[1], 1), r[2])
		for i in 8:
			for k in 45:
				w.move(Vector3(0, 0, -5.2).rotated(Vector3.UP, w.yaw), false, 1.0 / 60.0)
				await get_tree().physics_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/s_%02d.png" % [args[1], n])
			n += 1
	print("RESULT stroll: PASS")
	get_tree().quit()

## tint: looks at the same spots of ground from several distances; their colour should stay the same
func tint() -> void:
	_free_camera()
	main.crowd.visible = false
	var P: Park = main.park
	P.height(Vector2.ZERO)
	var r := RandomNumberGenerator.new()
	r.seed = 5
	var dist := [70.0, 50.0, 30.0, 18.0, 11.0, 7.0, 4.0]
	var got := {sun = {}, shade = {}}
	var sp := get_viewport().world_3d.direct_space_state
	var used := 0
	while used < 44:
		var g := Vector2(r.randf_range(-180, 100), r.randf_range(-60, 340))
		var c := P.pixels.get_pixel(int((g.x + 400.0) / 0.4), int((440.0 - g.y) / 0.4))
		if c.g < 0.99 or c.b > 0.05 or (c.a < 0.9 and used % 2 == 0) or (c.a > 0.45 and used % 2 == 1):
			continue
		var spot := Park.at(g.x, g.y, c.r)
		var row := []
		var dir := Vector3.FORWARD.rotated(Vector3.UP, r.randf() * TAU)
		for d: float in dist:
			var eye := spot + dir * d + Vector3.UP * (0.9 + d * 0.28)
			var h := sp.intersect_ray(PhysicsRayQueryParameters3D.create(eye, spot + Vector3.UP * 0.1))
			if h:
				break
			main.cam.global_position = eye
			main.cam.look_at(spot)
			P.refresh(eye, true)
			for k in 3:
				await RenderingServer.frame_post_draw
			var im := get_viewport().get_texture().get_image()
			var m := Vector3.ZERO
			var half := int(clampf(500.0 / d, 6, 60))
			for y in range(-half / 3, half / 3 + 1):
				for x in range(-half, half + 1):
					var q := im.get_pixel(im.get_width() / 2 + x, im.get_height() / 2 + y).srgb_to_linear()
					m += Vector3(q.r, q.g, q.b)
			row.append(m / ((half * 2 + 1) * (half / 3 * 2 + 1)))
		if row.size() < dist.size():
			continue
		used += 1
		var order := row.map(func(v): return v.y)
		order.sort()
		var mid: float = order[3]
		var yel := row.map(func(v): return v.x / maxf(v.y, 0.001))
		yel.sort()
		var k := "sun" if c.a >= 0.9 else "shade"
		for i in dist.size():
			if not got[k].has(i):
				got[k][i] = []
			got[k][i].append([row[i].y / maxf(mid, 0.001), (row[i].x / maxf(row[i].y, 0.001)) / maxf(yel[3], 0.001)])
	var worst := 0.0
	for k: String in got:
		for i in dist.size():
			var a := []
			var b := []
			for v: Array in got[k][i]:
				a.append(v[0])
				b.append(v[1])
			a.sort()
			b.sort()
			var n := a.size()
			print("note %s %2.0f m: brightness %.2f (%.2f to %.2f), yellowness %.2f" % [k, dist[i], a[n / 2], a[n / 10], a[n * 9 / 10], b[n / 2]])
			worst = maxf(worst, maxf(absf(a[n / 2] - 1.0), absf(b[n / 2] - 1.0)))
	print("RESULT tint: ", "PASS" if worst < 0.12 else "FAIL %.2f" % worst)
	get_tree().quit()

## roam <share> <of>: holds "forward" in many directions all over the park and lists every sudden stop, with what caused it
func roam() -> void:
	main.hud.resume()
	var w: ParkWalker = main.walker
	w.set_physics_process(false)
	w.set_process(false)
	main.crowd.set_process(false)
	var share := int(args[1]) if args.size() > 1 else 0
	var rng := RandomNumberGenerator.new()
	rng.seed = 100 + share
	var sp := main.get_world_3d().direct_space_state
	var spots := []
	for q: Array in main.park.data.paths:
		for p: Array in q:
			spots.append(p)
	var metres := 0.0
	var ghosts := 0
	var real := {}
	var backs := 0
	var hist := []
	var seen := 0
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < 45000:
		var s: Array = spots[rng.randi() % spots.size()]
		w.place(Park.at(s[0], s[1], 0.6), 0.0)
		var dir := Vector3.FORWARD.rotated(Vector3.UP, rng.randf() * TAU)
		var speed := ParkWalker.RUN if rng.randf() < 0.5 else ParkWalker.WALK
		var slow := 0
		for i in int(60.0 * 60.0 / speed):
			var a := w.global_position
			w.move(dir * speed, false, 1.0 / 60.0)
			var gone := Vector2(w.global_position.x - a.x, w.global_position.z - a.z).length()
			metres += gone
			var rec := "frame %d at (%.3f %.3f %.3f) moved %.3f" % [i, w.global_position.x, -w.global_position.z, w.global_position.y, gone]
			for c in w.get_slide_collision_count():
				var sc := w.get_slide_collision(c)
				rec += " | %s n%.2v depth %.3f" % [sc.get_collider().get_parent().name, sc.get_normal(), sc.get_depth()]
			hist.append(rec)
			if hist.size() > 8: hist.pop_front()
			if w.returns > seen or gone > speed / 60.0 * 3.0 + 0.3:
				seen = w.returns
				backs += 1
				for h in hist: print("note   " + h)
				print("note sent back at (%.2f, %.2f, %.2f) by %.2v after %d steps, in lake %s" % [a.x, -a.z, a.y, w.global_position - a, i, main.park.in_lake(a)])
				break
			# up to speed, then suddenly less than a third of it
			slow = slow + 1 if i > 30 and gone * 60.0 < speed * 0.33 else 0
			if slow == 20:
				var what := "nothing"
				for k in w.get_slide_collision_count():
					var c := w.get_slide_collision(k)
					if c.get_normal().y < 0.7: what = "%s n%.2v at %+.2f, (%.2f %.2f)" % [c.get_collider().get_parent().name, c.get_normal(), c.get_position().y - w.global_position.y, c.get_position().x, -c.get_position().z]
				# is there really something in front, at shin, waist or head height?
				var solid := w.get_slide_collision_count() > 0
				for h: float in [0.1, 0.25, 0.45, 0.7, 1.0, 1.5]:
					for o: float in [-0.22, 0.0, 0.22]:
						var f := w.global_position + Vector3.UP * h + dir.rotated(Vector3.UP, PI / 2) * o
						if sp.intersect_ray(PhysicsRayQueryParameters3D.create(f, f + dir * 0.6, 1)): solid = true
				if absf(w.global_position.z) > 430.0 or absf(w.global_position.x) > 390.0: what = "map edge"; solid = true
				if w._deep(w.global_position + dir * 0.5) or w._keep_dry(dir * speed, 1.0 / 60.0).length() < speed * 0.5: what = "water edge"; solid = true
				if solid:
					real[what.get_slice(" ", 0)] = real.get(what.get_slice(" ", 0), 0) + 1
				else:
					ghosts += 1
					print("note ghost %d at (%.2f, %.2f, %.2f) speed %.1f heading (%.2f, %.2f): %s" % [ghosts, w.global_position.x, -w.global_position.z, w.global_position.y, speed, dir.x, -dir.z, what])
				break
		await get_tree().physics_frame
	print("note share %d: %.1f km, stopped by real things %s, sent back %d" % [share, metres / 1000.0, real, backs])
	print("RESULT roam %d: " % share, "PASS" if ghosts + backs == 0 else "FAIL %d stops, %d sent back" % [ghosts, backs])
	get_tree().quit()

## geese <folder>: watches the flocks for ten minutes of their time; they must do everything, stay out of trouble and give way
func geese() -> void:
	main.hud.resume()
	main.hud.visible = false
	var w: ParkWalker = main.walker
	w.set_physics_process(false)
	var f: Flock = main.flock
	f.set_process(false)
	var bad := {}
	var seen := {}
	var moved := {}
	for i in 300 * 20:
		f.step(0.05, Vector2(200, 0))
		for k in f.birds.size():
			var b: Dictionary = f.birds[k]
			seen[b.act] = seen.get(b.act, 0) + 1
			moved[k] = moved.get(k, 0.0) + b.v * 0.05
			var p: Vector3 = b.n.position
			if i % 20 == 0:
				if main.park.in_lake(p) != b.wet: bad["%d %s" % [k, "ashore" if b.wet else "in the lake"]] = p
				for j in k:
					if f.birds[j].at.distance_to(b.at) < 0.35: bad["%d and %d overlap" % [k, j]] = p
		if i % 600 == 0:
			await get_tree().process_frame
	for k: int in moved:
		if moved[k] < 3.0: bad["bird %d hardly moves" % k] = moved[k]
	for a in ["graze", "stand", "preen", "sleep", "walk", "swim", "dabble"]:
		if not seen.has(a): bad["never " + a] = 0
	print("note share of time ", seen)
	# walk up to one and see it leave
	var b: Dictionary = f.birds[0]
	var you: Vector2 = b.at + Vector2(1.2, 0)
	for i in 80:
		f.step(0.05, you)
	if b.at.distance_to(you) < 2.0: bad["does not give way"] = b.at
	for x in bad: print("FAIL ", x, " ", bad[x])
	# pictures with everything running
	f.set_process(true)
	w.set_process(false)
	w.person.visible = false
	var shots := DisplayServer.get_name() != "headless" and args.size() > 1
	for v: Array in [["g1", 0, 4.2, 1.5], ["g2", 6, 4.5, 1.7], ["g3", 14, 4.2, 1.4], ["g4", 25, 4.5, 1.3], ["g5", 29, 4.0, 1.2]] if shots else []:
		var c: Dictionary = f.birds[v[1]]
		var q: Vector3 = c.n.position
		w.global_position = q + Vector3(0, 0, 30)
		main.cam.position = q + Vector3(v[2] * 0.75, v[3], v[2] * 0.65)
		main.cam.look_at(q + Vector3(0, 0.25, 0))
		main.park.refresh(main.cam.position, true)
		await get_tree().create_timer(1.2).timeout
		get_viewport().get_texture().get_image().save_png("%s/%s.png" % [args[1], v[0]])
	print("RESULT geese: ", "PASS" if bad.is_empty() else "FAIL %d" % bad.size())
	get_tree().quit()
