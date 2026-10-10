# 建模任务执行检查（外层项目流程的实现）

这不是第三套流程，也不是skill内的技术步骤。它把项目大流程派发的任务转成命令前检查，避免技术脚本凭旧`next_action`自行开工。当前仅对母舰Mantis启用；实际阶段读取控制记录，不从本文示例推断。

## 当前入口

- 外层规则：`docs/BLENDER_MODELING_PLAN.md`。
- 外层当前阶段、真实用户依据及派发任务：`config/blender_workflow_control.json`。
- 内层方法：已安装的`blender-modular-workflow`；技术状态引用外层任务，不另行批准。
- 执行：`python3 tools/project_journal.py run --log <新日志> --blender-task <已派任务ID> -- <Blender命令>`。

`--blender-task`只引用已有派工，不授予新权限。当`project_phase=proposal`、`authorization=null`、`tasks={}`时不能执行建模。2026-10-07用户已明确确认v09/v10并启动实施；采用真实确认及逐任务绑定，不得为运行虚构确认。

## 外层控制记录

`project_phase`为`proposal`、`blockout`、`production`或`assembly`，只表示当前可派发模型任务的项目阶段，不是整个游戏阶段。`scope_revision`标识当前设计范围；已有无关模块的任务可独立管理，当前记录只覆盖母舰外观这一任务。

进入实施时，协调者依据用户真实消息登记`authorization`：

- `id`、`kind`（`confirmed_design`或用户明确直接建模的`explicit_direct_modeling`）、`scope_revision`、`user_quote`和`source`。
- `evidence`：真实指示记录的项目相对`path`和`sha256`。
- 确认方案时还需`design`的`path`和`sha256`；直接建模指令不额外要求先确认设计文档。

`tasks`按任务ID记录：`operation`、`role`、真实`thread_id`、`scope_revision`、`authorization_id`、`task_evidence`、`inputs`及`commands_sha256`。证据和输入均用相对`path`与`sha256`。`inputs`必须包含命令涉及的脚本和blend输入；任务单列明写入目录、对象/材质范围与保护项。命令摘要使用`tools.blender_workflow_guard.command_hash(argv)`计算，包含每个原始参数和顺序。

允许操作：`blockout`、`module`、`assembly`、`export`全部归B；`check`、`render`归B/C；`inspect`可由A/P/B/C执行。P只做计划/派工或已登记的只读探测，不执行模型操作。C的render仅用于独立补检查视图，不能保存模型变化。A只作只读资料/场景核对，不执行构建、模型渲染或技术交付。多个隔离module及低细节assembly可以在blockout阶段执行，生产阶段也允许分批assembly；仍须任务阶段与P派工一致，不据此进入精建。export仅装配阶段开放。

`blockout/module/assembly`必须有`writes_model=true`及`write_scope`（`mother_scene`或`isolated_module`）；整体粗模与装配必须为`mother_scene`，且负责人等于控制记录的`mother_scene_writer`，该人必须是登记的B。检查、渲染、只读查看和导出必须明确`writes_model=false`，不在检查/导出时顺手保存模型修正。

模型写入及导出任务还须绑定：

- `design_contract`：A写的效果任务单及SHA，必须在控制记录的`approved_design_briefs`内；这里的approved表示A已派效果任务，不冒充新的用户确认。
- `visual_acceptance`：非空的具体效果验收项，不能只有数量/尺寸。
- 已确认方案任务的`design_references`：设计文件/概念图及SHA，必须匹配控制记录`approved_design_references`。当前母舰`require_concept_reference=true`，至少包含一张已确认概念图。

负责人必须在外层A/P/B/C真实聊天记录内。A提供设计效果；P制定模块计划/自检方案、冻结接口并实际分派多个B，同版依据发C。B在P所派范围内写具体技术实施任务、脚本和参数并登记自己的命令/输入哈希；不得改设计、外层授权或阶段。C自行登记只读检查。P管理B派工及计划版本，A核对设计落实，不代写模型实施。脚本或参数变化要核对范围和摘要，不重新索取同一设计确认。

## P计划绑定与立即切换

`planner_required=true`时，模型写入与导出必须有真实P派工。控制记录包含`P_thread`、`approved_planning_contracts`（发布计划文件path/SHA）和`planning_assignments`。A核对P计划忠实于已确认设计后，P发布计划并登记任务，不能只拟定方案就当已派工。

每项P派工记录`status=released`、`planner_thread_id`、`B_thread_id`、`project_phase`、`operations`列表、`write_scope`、`planning_contract`证据、原A的`design_contract`证据、非空`module_ids`及`output_root`。B技术命令任务用`planning_assignment_id`引用该项，并绑定同一个`planning_contract`；P、B、阶段、动作、写入范围和计划SHA均须相符。模块/对象/输出边界仍须真实回归，字符串字段不构成操作系统隔离。

用户要求立即切换时保留旧`tasks`和候选证据，设置上述必需项；旧模型命令没有P已发布任务便不能再次开跑。在途命令不被粗暴终止，由作者结束后固定交接；只读检查/保存既有报告不因此追溯失效。P盘点接续与适用成果，分配多个隔离B、指定唯一装配B，旧单B全舰任务不自动恢复。用户原设计确认不重置，角色切换不等于设计变更。

只读场景检查可用`inspect`任务，须记录`writes_model=false`、任务单、具体命令/脚本/输入哈希和负责人。它不需要新的设计认可，但不能用任意`--read-only`标签让未知脚本通过；协调者需实际检查脚本仅做读取。

## 覆盖范围与限制

`project_journal.py`识别直接Blender进程，命令参数或日志位于`outputs/art/assets/mantis_lux/`，或显式提供任务ID时检查。未通过会在启动子进程前返回3并保留日志。普通Python/Godot命令和其他资产不改变行为。

这不是操作系统隔离：不能识别任意间接Python启动、MCP、GUI或脚本中隐藏的跨模块写入，也不能机器判定用户原话、角色声明或效果标准是否被如实记录。不得绕过入口。哈希绑定只能防止悄悄换方案，不能判断模型是否好看或符合概念；C必须实际对照图像并把问题同步A/P，P派B返工，设计分歧由A决定。模型保护与写入范围仍需真实回归。

测试：`python3 tools/project_journal.py run --log <新日志> -- python3 -B tools/tests/test_blender_workflow_guard.py`。测试在隔离临时目录使用无建模能力的假Blender可执行文件，不打开或修改真实模型。
