## On-screen text: an interaction prompt (bottom centre), short messages (top centre)
## and a trinket counter (top left). Built in code; player_interact.gd creates it.
extends CanvasLayer

var _prompt: Label
var _toast: Label
var _counter: Label
var _toast_time := 0.0


func _ready() -> void:
	_counter = _label(16, Color(0.95, 0.85, 0.55))
	_counter.autowrap_mode = TextServer.AUTOWRAP_OFF
	_counter.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	_counter.position = Vector2(16, 12)
	_prompt = _label(20, Color.WHITE)
	_prompt.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_prompt.offset_top = -90
	_prompt.offset_bottom = -50
	_prompt.offset_left = -500
	_prompt.offset_right = 500
	_toast = _label(20, Color(0.75, 1.0, 0.8))
	_toast.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_toast.offset_top = 40
	_toast.offset_bottom = 120
	_toast.offset_left = -500
	_toast.offset_right = 500
	BaseState.changed.connect(_update_counter)
	_update_counter()


func _label(size: int, color: Color) -> Label:
	var l := Label.new()
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	l.add_theme_constant_override("outline_size", 6)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(l)
	return l


func set_prompt(text: String) -> void:
	_prompt.text = text


func toast(text: String, seconds := 4.0) -> void:
	_toast.text = text
	_toast.modulate.a = 1.0
	_toast_time = seconds


func _process(delta: float) -> void:
	if _toast_time > 0.0:
		_toast_time -= delta
		_toast.modulate.a = clampf(_toast_time / 0.6, 0.0, 1.0)


func _update_counter() -> void:
	_counter.text = "Depot 07 - Level %d\nCarrying: %d    Shelf: %d / %d" % [
		BaseState.level, BaseState.carried.size(), BaseState.shelf.size(), BaseState.shelf_capacity()]
