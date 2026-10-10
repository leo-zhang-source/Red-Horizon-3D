extends Node
## Persist engine errors without changing game behavior or logging recursively.
class CaptureLogger extends Logger:
	var mutex := Mutex.new()
	var pending: Array[Dictionary] = []
	func _log_error(function: String, file: String, line: int, code: String, rationale: String, _editor_notify: bool, error_type: int, _backtraces: Array[ScriptBacktrace]) -> void:
		mutex.lock()
		if pending.size() < 1000:
			pending.append({"time":Time.get_datetime_string_from_system(true),"function":function,"file":file,"line":line,"code":code,"message":rationale,"type":error_type})
		mutex.unlock()
	func _log_message(_message: String, _error: bool) -> void:
		pass
	func drain() -> Array[Dictionary]:
		mutex.lock()
		var records := pending.duplicate()
		pending.clear()
		mutex.unlock()
		return records

var capture: CaptureLogger
var seen := {}
var json_path := "user://logs/runtime_errors.jsonl"
var md_path := "user://logs/runtime_errors.md"

func _init() -> void:
	DirAccess.make_dir_recursive_absolute("user://logs")
	capture = CaptureLogger.new()
	OS.add_logger(capture)

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS

func _process(_delta: float) -> void:
	_flush()

func _append(path: String, value: String) -> void:
	var handle := FileAccess.open(path,FileAccess.READ_WRITE if FileAccess.file_exists(path) else FileAccess.WRITE)
	if handle != null:
		handle.seek_end()
		handle.store_string(value)

func _flush() -> void:
	for record in capture.drain():
		var key := str(record.file)+":"+str(record.line)+":"+str(record.code)+":"+str(record.message)
		if seen.has(key): continue
		seen[key] = true
		record["project"] = "Red Horizon 3D"
		_append(json_path,JSON.stringify(record)+"\n")
		var message := str(record.message) if not str(record.message).is_empty() else str(record.code)
		_append(md_path,"\n## %s UTC · 引擎错误类型 %s\n\n- 位置：%s:%s\n- 函数：%s\n- 内容：%s\n- 状态：自动捕获，原因与修复待核实。\n" % [record.time,record.type,record.file,record.line,record.function,message.replace("\n"," ")])

func _exit_tree() -> void:
	OS.remove_logger(capture)
	_flush()
