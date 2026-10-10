# 验证与恢复

prepare_validation.py构建独立验证副本，使用v06验证用户数据目录；不运行旧2D工程。validate_handling.gd检验控制器响应、射击方向和冲刺输入，另外四份脚本回归上一版玩法与生命周期。

每条验证命令通过 tools/project_journal.py run 包装，并使用新的日志路径。日志02–06与data检查JSON共同作为证据；不以进程退出码代替检查结果。

apply_delivery.py可恢复backups/delivered_source中冻结的两份源码，仅接受开工或交付哈希，拒绝覆盖后续修改。程序检查通过不代表视觉/真人手感验收。
