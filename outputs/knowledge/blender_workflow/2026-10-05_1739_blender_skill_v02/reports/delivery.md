# Blender 工作流本地技能

已创建用户级技能 `blender-modular-workflow`，安装位置为 `~/.codex/skills/blender-modular-workflow/`。

- `SKILL.md`：触发范围、环境与困难样件、阶段流程、单轮闭环、失败边界、装配与交付、Red Horizon 3D 项目衔接。
- `references/project-records.md`：按需读取的目录映射、持久状态字段、任务单及恢复步骤。
- `agents/openai.yaml`：中文显示名称与默认调用提示，保持默认自动选择能力。

使用示例：使用 $blender-modular-workflow，按当前项目规格与状态推进 Blender 建模。

本技能不固定 Blender 版本、不自动安装 MCP、不授权并行代理或新建模任务。原 AGENTS.md 保留，项目已有授权、工程隔离和留档规则仍适用。归档副本在 exports/blender-modular-workflow/，实际使用用户级安装目录。

验证：skill-creator 自带 quick_validate.py 通过；引用路径、界面元数据和安装／归档副本哈希通过；修改前后 AGENTS.md 和 project.godot 哈希一致。证据在 logs/01_skill_validate.log、logs/02_package_check.log、data/skill_check.json。

限制：本轮只验证技能文件格式、引用和完整性，未运行 Blender 或评估技能驱动的真实建模效果；尚未观察应用刷新后的技能列表。
