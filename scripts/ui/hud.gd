## On-screen text: an interaction prompt (bottom centre), short messages (top centre),
## money (top right), the area being cleaned (top left) and the backpack gauge (bottom left). Built in code;
## player_interact.gd creates it.
extends CanvasLayer

const BAR_W := 220.0
const GREEN := Color(0.4, 1.0, 0.55)
const RED := Color(1.0, 0.3, 0.2)
const MONEY := Color(0.9, 1.0, 0.85)

var _prompt: Label
var _toast: Label
var _toast_time := 0.0
var _money: Label
var _money_shown := 0.0
var _money_flash := 0.0
var _pack_bar: ColorRect
var _pack_box: Control
var _pack_label: Label
var _zone: Label
var _zone_owner: Object


func _ready() -> void:
	add_to_group("hud")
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

	_money = _label(30, MONEY)
	_money.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	_money.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_money.offset_left = -300
	_money.offset_right = -30
	_money.offset_top = 20
	_money.offset_bottom = 70

	# Backpack gauge: a label above a bar, bottom left.
	var box := Control.new()
	box.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	box.offset_left = 30
	box.offset_top = -78
	box.offset_right = 30 + BAR_W
	box.offset_bottom = -30
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pack_box = box                  # shown once the bot has the vacuum
	add_child(box)
	_pack_label = _label(16, Color(0.85, 0.9, 0.85))
	_pack_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	_pack_label.reparent(box, false)
	_pack_label.position = Vector2.ZERO
	_pack_label.size = Vector2(BAR_W, 24)
	var back := ColorRect.new()
	back.color = Color(0, 0, 0, 0.55)
	back.position = Vector2(0, 28)
	back.size = Vector2(BAR_W, 14)
	back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(back)
	_pack_bar = ColorRect.new()
	_pack_bar.position = Vector2(2, 30)
	_pack_bar.size = Vector2(0, 10)
	_pack_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(_pack_bar)

	_zone = _label(18, Color(0.85, 0.95, 0.8))
	_zone.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	_zone.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT)
	_zone.offset_left = 30
	_zone.offset_top = 24
	_zone.offset_right = 600
	_zone.offset_bottom = 54

	_money_shown = Salvage.money
	Salvage.changed.connect(_refresh)
	Salvage.money_earned.connect(func(_a): _money_flash = 1.0)
	_refresh()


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


## The area the bot is in and how clean it is (store_zone.gd); "" hides it. Only the
## area that set the text can clear it.
func set_zone(source: Object, text: String) -> void:
	if text == "" and source != _zone_owner:
		return
	_zone_owner = source if text != "" else null
	_zone.text = text


func set_prompt(text: String) -> void:
	_prompt.text = text


func toast(text: String, seconds := 4.0) -> void:
	_toast.text = text
	_toast.modulate.a = 1.0
	_toast_time = seconds


func _refresh() -> void:
	var k := float(Salvage.pack) / Salvage.PACK_CAPACITY
	_pack_bar.size.x = (BAR_W - 4) * k
	_pack_bar.color = GREEN.lerp(RED, smoothstep(0.6, 1.0, k))
	_pack_label.text = "BACKPACK  %d / %d" % [Salvage.pack, Salvage.PACK_CAPACITY]
	_pack_box.visible = Salvage.has_vacuum


func _process(delta: float) -> void:
	if _toast_time > 0.0:
		_toast_time -= delta
		_toast.modulate.a = clampf(_toast_time / 0.6, 0.0, 1.0)
	# Money counts up to the new total, with a green flash when it is earned.
	var gap := absf(Salvage.money - _money_shown)
	_money_shown = move_toward(_money_shown, Salvage.money, maxf(gap * 4.0, 8.0) * delta)
	_money.text = "$ %d" % roundi(_money_shown)
	_money_flash = maxf(_money_flash - delta, 0.0)
	_money.add_theme_color_override("font_color", MONEY.lerp(Color(0.35, 1.0, 0.35), _money_flash))
