extends Node
## Locally synthesized placeholder sounds; no external licenses or shared bus edits.
var voices: Dictionary = {}
var music: AudioStreamPlayer
var music_volume := 0.3
var sfx_volume := 0.65
var owned_buses: Array[String] = []
var prefix := ""

func _ready() -> void:
	prefix = "Classic_%s_" % get_instance_id()
	for suffix in ["Music", "SFX"]:
		AudioServer.add_bus()
		var index := AudioServer.bus_count - 1
		AudioServer.set_bus_name(index, prefix + suffix)
		owned_buses.append(prefix + suffix)
	for kind in ["shot", "hit", "explosion", "laser", "dodge", "wave"]:
		var p := AudioStreamPlayer.new()
		p.bus = prefix + "SFX"
		p.max_polyphony = 3
		p.volume_db = -22 if kind == "shot" else -14
		var frequency := {"shot": 750.0, "hit": 120.0, "explosion": 60.0, "laser": 330.0, "dodge": 550.0, "wave": 440.0}
		p.stream = tone(frequency[kind], 0.055 if kind == "shot" else 0.32)
		add_child(p)
		voices[kind] = p
	music = AudioStreamPlayer.new()
	music.bus = prefix + "Music"
	music.volume_db = -23
	var stream := tone(110.0, 4.0, true)
	music.stream = stream
	add_child(music)
	music.play()
	set_volume("music", music_volume)
	set_volume("sfx", sfx_volume)

func tone(frequency: float, seconds: float, looped := false) -> AudioStreamWAV:
	var sample_rate := 22050
	var count := int(sample_rate * seconds)
	var data := PackedByteArray()
	data.resize(count * 2)
	for i in range(count):
		var t := float(i) / sample_rate
		var envelope := 1.0 if looped else pow(1.0 - float(i) / count, 2)
		var f := frequency if looped else frequency * (1.0 - 0.35 * float(i) / count)
		var value := sin(TAU * f * t) * 0.45 + sin(TAU * f * 1.5 * t) * 0.2
		var sample := int(value * envelope * 15000)
		data.encode_s16(i * 2, sample)
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = sample_rate
	wav.data = data
	if looped:
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		wav.loop_end = count
	return wav

func play(kind: String) -> void:
	if voices.has(kind): voices[kind].play()

func set_volume(kind: String, value: float) -> void:
	var bus_name := prefix + ("Music" if kind == "music" else "SFX")
	var index := AudioServer.get_bus_index(bus_name)
	if index < 0: return
	AudioServer.set_bus_volume_db(index, linear_to_db(maxf(value, 0.0001)))
	AudioServer.set_bus_mute(index, value <= 0)
	if kind == "music": music_volume = value
	else: sfx_volume = value

func reset_effects() -> void:
	for player in voices.values():
		player.stop()
		player.stream_paused = false

func set_paused(value: bool) -> void:
	for p in voices.values(): p.stream_paused = value

func _exit_tree() -> void:
	for player in voices.values():
		player.stop()
		player.stream = null
		player.bus = "Master"
	voices.clear()
	if is_instance_valid(music):
		music.stop()
		music.stream = null
		music.bus = "Master"
	for bus_name in owned_buses:
		var index := AudioServer.get_bus_index(bus_name)
		if index >= 0: AudioServer.remove_bus(index)
