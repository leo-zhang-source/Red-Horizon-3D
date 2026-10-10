extends SceneTree
var checks: Array=[]
func check(label: String, ok: bool) -> void:checks.append({"label":label,"pass":ok});print("PASS " if ok else "FAIL ",label)
func frames(n: int) -> void:
	for i in range(n):await process_frame
func _initialize() -> void:call_deferred("run")
func run() -> void:
	var scene=load("res://场景/传统弹幕测试/classic_shmup_test.tscn").instantiate()
	scene.production_aircraft=false;scene.embedded=true;scene.sound_enabled=false
	root.add_child(scene);await frames(3)
	var victory=scene.game.get_node("Victory")
	var cf:=ConfigFile.new();cf.load("user://classic_shmup/records_frontal.cfg")
	var target:int=int(cf.get_value("record","best_score",0))+1234
	check("normal score writes isolated record",victory._update_record(target))
	cf.load("user://classic_shmup/records_frontal.cfg")
	check("stored normal score roundtrips",cf.get_value("record","best_score")==target)
	scene.session.diagnostic=true
	check("diagnostic cannot overwrite record",not victory._update_record(target+1))
	cf.load("user://classic_shmup/records_frontal.cfg")
	check("best remains unchanged after practice",cf.get_value("record","best_score")==target)
	scene.session.diagnostic=false;scene.session.save_records=false
	check("record writes can be disabled",not victory._update_record(target+2))
	scene.session.save_records=true
	var master_before:=AudioServer.get_bus_volume_db(0)
	var menu=scene.game.get_node("PauseMenu")
	menu._on_music_changed(0.37)
	cf.load("user://classic_shmup/audio.cfg")
	check("authored volume saving uses independent path",absf(cf.get_value("audio","music")-0.37)<0.001)
	check("volume affects local Music only",absf(AudioServer.get_bus_volume_db(AudioServer.get_bus_index(scene.session.audio_bus("Music")))-linear_to_db(0.37))<0.001 and AudioServer.get_bus_volume_db(0)==master_before)
	scene.begin_encounter({"mission_id":"storage_check","test_invincible":true})
	await frames(8)
	scene.set_encounter_paused(true)
	var sample_count:int=scene.frame_ms.size()
	await frames(8)
	check("pause excludes frame samples",scene.frame_ms.size()==sample_count)
	scene._save_perf(true)
	var path: String="user://classic_shmup/perf_"+scene.session_id+".json"
	var perf: Dictionary=JSON.parse_string(FileAccess.get_file_as_string(path))
	check("headless performance remains labelled diagnostic",perf.diagnostic and not perf.real_time_graphics and perf.version=="v05" and perf.combat_form=="frontal_arc")
	scene.set_encounter_paused(false)
	scene.queue_free();await frames(5);OS.delay_msec(250);await frames(3)
	perf=JSON.parse_string(FileAccess.get_file_as_string(path))
	check("closing active scene records aborted result",perf.result.get("outcome")=="aborted")
	var f=FileAccess.open("res://../storage_checks.json",FileAccess.WRITE);f.store_string(JSON.stringify(checks,"\t"));f.close()
	var fail=checks.filter(func(c):return not c.pass);print("CHECKS ",checks.size()," FAILED ",fail.size());quit(0 if fail.is_empty() else 1)
