# B33数值取证输出失败，停止交P

P登记B33_TRACE_FAILED_NODE后，按原argv执行一次，log04退出1。原B30一致性断言已实际重现：B26.root.1、XY=(572.4270629882812,-155.94488525390625)、spread=0.07573994237563397m、原阈值0.0001m。

随后在捕获断言的write_failed_trace中，edge_record读取到line_metadata的pre_union为None，调用line.buffer时发生AttributeError。incident_trace.json尚未写出；完整cell、代表点、选择分支与图边来源没有形成可审计产物，不能宣称取证完成。

实际边界：前序原分区、代表点选择、dense环、earclip索引、node汇集及先前数值节点检查已经执行，直到原断言。没有执行构造生产网格的后半段，无compiled_mesh、无模型、无Blender、无替代算法。原脚本末尾“No node heights”提示未到达；若引用它，也不能表示前序数值节点未计算。

所有原输入与B30/B26/B27保持只读。登记后的诊断脚本不改，execution_started标记不删除，一次诊断额度已用完；不自动重跑或静默修复。取证故障不是原设计或0.0001m阈值错误的证据。

观察到的故障是某个line_metadata项的pre_union=None，尚没有该项的来源ID保存。因此不把它具体归到某源片，不根据缺失的incident数据推出确定的根因或替代生产算法。脚本静态可见pre_union记录domain.boundary、h.boundary或foot line；需P另行决定是否允许有限取证修复，不能从本次失败自行获得资格。

本合同要求的完整证据图、一种基于实际归属轨迹的替代方法及全域计划尚未交付：缺少可审计轨迹，不能以推测填充。draw_trace.py仅准备、未执行。将当前失败包交P，模型额度0，C只可审已保存代码/日志。后续资格由P/A决定。
