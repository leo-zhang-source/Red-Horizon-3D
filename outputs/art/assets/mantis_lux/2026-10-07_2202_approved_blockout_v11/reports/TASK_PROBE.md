# A-PROBE：源场景只读检查

依据：data/user_authorization.json。角色A，当前聊天01a1149d-1e3e-70b0-958c-31c56f941ff9。

输入：data/input.json指定v06静态基线及SHA-256。只打开读取，不保存或创建场景对象。允许写本批次data/source_snapshot.json、source_manifest.json、environment.json与执行日志。禁止写原模型、旧批次及游戏。

产物：实际对象几何／变换／父子／材料／可见性及相机灯光环境快照、包围盒、实际Blender环境。供整体粗模划定替换对象与非目标回归。读取本身不等于粗模验收。
