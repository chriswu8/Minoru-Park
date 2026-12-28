class_name ParkHud
extends CanvasLayer
## Welcome card, place names, a map to jump around with, and the pause menu.

signal go(place: Dictionary)
var hold_mouse := true          # tests leave the real mouse alone
const PLACES := [
	{name = "Minoru Lakes", at = [-36, 350.5], look = [-10, 300]}, {name = "Island boardwalk", at = [9, 313], look = [-20, 309]}, {name = "Zigzag bridge", at = [3, 263.3], look = [-30, 262]}, {name = "South lake boardwalk", at = [-29.5, 191], look = [-30, 215]},
	{name = "Minoru Chapel", at = [-113, 136.4], look = [-152, 113]}, {name = "Conifer woods", at = [-22, 135], look = [40, 142]}, {name = "Bowling greens", at = [24, 270], look = [50, 290]}, {name = "Latrace Field", at = [-79, 14], look = [-140, -30]},
	{name = "Cricket oval", at = [-30, -47], look = [0, 30]}, {name = "Clement Track", at = [-46, -190], look = [20, -250]}, {name = "Tennis courts", at = [-190.5, -92], look = [-205, -130]}, {name = "Ball diamond", at = [-72, -74], look = [-120, -120]},
	{name = "Playground", at = [16, -166], look = [31, -140]}, {name = "Centre for Active Living", at = [-66, -270.7], look = [-90, -270.7]}, {name = "Swimming pools", at = [-134.7, -253.2], look = [-150, -262]}, {name = "Fitness centre", at = [-93, -309], look = [-86, -330]}, {name = "Minoru Arenas", at = [92, -258], look = [92, -240]}, {name = "Library and Cultural Centre", at = [204, -277], look = [226, -262]}, {name = "Gateway Theatre", at = [-186, 97], look = [-212, 124]}]
const X0 := -300.0
const X1 := 300.0
const Y0 := -400.0
const Y1 := 420.0
var card := PanelContainer.new()
var place := Label.new()
var map := Control.new()
var pic := TextureRect.new()
var you := Polygon2D.new()
var note := Label.new()
var last := ""
var shade := ColorRect.new()


func _font(l: Label, s: int, c := Color.WHITE) -> Label:
	l.add_theme_font_size_override("font_size", s)
	l.add_theme_color_override("font_color", c)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.55))
	l.add_theme_constant_override("shadow_offset_y", 1)
	return l


func _panel() -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = Color(0.05, 0.09, 0.08, 0.86)
	s.set_corner_radius_all(10)
	s.set_content_margin_all(26)
	return s


func _ready() -> void:
	shade.color = Color(0, 0, 0, 0.35)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)
	_font(place, 30)
	place.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	place.offset_top = -120
	place.grow_horizontal = Control.GROW_DIRECTION_BOTH
	place.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	place.modulate.a = 0.0
	add_child(place)
	_font(note, 15, Color(1, 1, 1, 0.75))
	note.text = "WASD walk   Shift run   Mouse look   V view   M map   Esc menu"
	note.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	note.offset_left = 22
	note.offset_top = -40
	add_child(note)
	card.add_theme_stylebox_override("panel", _panel())
	card.set_anchors_preset(Control.PRESET_CENTER)
	card.grow_horizontal = Control.GROW_DIRECTION_BOTH
	card.grow_vertical = Control.GROW_DIRECTION_BOTH
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 14)
	card.add_child(v)
	v.add_child(_font(Label.new(), 40))
	v.get_child(0).text = "Minoru Park"
	var t := _font(Label.new(), 18, Color(0.86, 0.92, 0.88))
	t.text = "Richmond, British Columbia\n\nWalk   W A S D or arrow keys\nRun   hold Shift          Hop   Space\nLook   mouse          Zoom   mouse wheel\nSwitch between behind and through the eyes   V\nMap and quick travel   M"
	v.add_child(t)
	for b: Array in [["Walk", "resume"], ["Map", "open_map"], ["Leave", "leave"]]:
		var q := Button.new()
		q.name = b[0]
		q.text = b[0]
		q.custom_minimum_size = Vector2(320, 44)
		q.add_theme_font_size_override("font_size", 20)
		q.pressed.connect(Callable(self, b[1]))
		v.add_child(q)
	var c := _font(Label.new(), 12, Color(1, 1, 1, 0.55))
	c.text = "Map data © OpenStreetMap contributors.  Surfaces and sky: Poly Haven (CC0)."
	v.add_child(c)
	add_child(card)
	_map()


func _map() -> void:
	map.set_anchors_preset(Control.PRESET_FULL_RECT)
	map.visible = false
	add_child(map)
	var back := ColorRect.new()
	back.color = Color(0.05, 0.09, 0.08, 0.93)
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	map.add_child(back)
	pic.texture = load("res://assets/map.png")
	pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	pic.size = Vector2(622, 850)
	map.add_child(pic)
	var i := 0
	for p: Dictionary in PLACES:
		var dot := Panel.new()
		var s := StyleBoxFlat.new()
		s.bg_color = Color(0.93, 0.33, 0.13)
		s.set_corner_radius_all(12)
		dot.add_theme_stylebox_override("panel", s)
		dot.size = Vector2(24, 24)
		dot.position = _on_map(Vector2(p.at[0], p.at[1])) - Vector2(12, 12)
		dot.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var n := _font(Label.new(), 13)
		n.text = str(i + 1)
		n.set_anchors_preset(Control.PRESET_FULL_RECT)
		n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		n.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		dot.add_child(n)
		pic.add_child(dot)
		var b := Button.new()
		b.name = "P%d" % i
		b.text = "%d   %s" % [i + 1, p.name]
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.custom_minimum_size = Vector2(330, 36)
		b.add_theme_font_size_override("font_size", 17)
		b.position = Vector2(700, 70 + i * 42)
		b.pressed.connect(func(): go.emit(p); resume())
		map.add_child(b)
		i += 1
	var h := _font(Label.new(), 24)
	h.text = "Where to?"
	h.position = Vector2(700, 28)
	map.add_child(h)
	you.polygon = PackedVector2Array([Vector2(0, -13), Vector2(9, 10), Vector2(0, 5), Vector2(-9, 10)])
	you.color = Color(0.1, 0.35, 1.0)
	pic.add_child(you)


func _on_map(p: Vector2) -> Vector2:
	return Vector2((p.x - X0) / (X1 - X0) * pic.size.x, (Y1 - p.y) / (Y1 - Y0) * pic.size.y)


func busy() -> bool:
	return card.visible or map.visible


func resume() -> void:
	card.visible = false
	map.visible = false
	shade.visible = false
	if hold_mouse:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func pause() -> void:
	card.visible = true
	map.visible = false
	shade.visible = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func open_map() -> void:
	card.visible = false
	map.visible = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var s := get_viewport().get_visible_rect().size
	pic.position = Vector2(maxf(24.0, (700.0 - pic.size.x) / 2.0), (s.y - pic.size.y) / 2.0)


func leave() -> void:
	get_tree().quit()


func _unhandled_key_input(e: InputEvent) -> void:
	if e.is_action_pressed("menu"):
		if busy():
			resume()
		else:
			pause()
	elif e.is_action_pressed("map"):
		if map.visible:
			resume()
		else:
			open_map()


func follow(p: Vector3, yaw: float) -> void:
	you.position = _on_map(Vector2(p.x, -p.z))
	you.rotation = -yaw
	var best := ""
	var d := 38.0
	for q: Dictionary in PLACES:
		var l := Vector2(q.look[0] * 0.5 + q.at[0] * 0.5 - p.x, q.look[1] * 0.5 + q.at[1] * 0.5 + p.z).length()
		if l < d:
			d = l
			best = q.name
	if best != "" and best != last and not busy():
		last = best
		place.text = best
		var t := create_tween()
		t.tween_property(place, "modulate:a", 1.0, 0.8)
		t.tween_interval(2.6)
		t.tween_property(place, "modulate:a", 0.0, 1.4)
