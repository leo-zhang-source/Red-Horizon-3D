# 复现与恢复

prepare_validation.py从上一批隔离缓存复制并覆盖当前工程，配置独立用户数据名称，不运行旧2D工程。validate_arc、validate_arc_edges、validate_storage、validate_live_fire.gd分别产出检查JSON。检查经项目journal run包装执行，日志必须使用新路径。

apply_delivery.py恢复冻结的12份v05源码，仅接受开工哈希或交付哈希，拒绝覆盖后续无关修改。backups保留已核对的原输入。adapt_legacy.py是第一次转换记录，不可在已转换工程上重复运行；恢复使用apply_delivery.py。

编译失败或帧数上限退出不能算通过，须检查JSON和日志。最终运行证据为12/14/16/20，交付检查21。视觉与真人验收尚待完成。
