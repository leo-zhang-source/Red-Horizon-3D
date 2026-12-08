# Red Horizon 3D

以机库登机、3D 飞行和独立空战测试场为核心的 Godot 项目。当前仍在开发中，两个战斗测试场尚未接入 F5 的机库流程。

公开仓库：**[leozhang8654/Red-Horizon-3D](https://github.com/leozhang8654/Red-Horizon-3D)**。包含运行工程、美术源文件与检查点、导出资源、开发脚本和文档；本机保留范围见 [仓库文件说明](docs/GITHUB_REPOSITORY.md)。

## 下载与打开

需要 **Godot 4.6** 和 **Git LFS**。在 Mac 终端执行：

```sh
git lfs install
git clone https://github.com/leozhang8654/Red-Horizon-3D.git
cd Red-Horizon-3D
git lfs pull
```

在 Godot 项目管理器中导入 `godot_project/project.godot`，等首次资源导入完成，再按 F5（Mac 可用 fn + F5）。模型、贴图、字体和声音通过 Git LFS 保存，推荐按上面方式克隆；只有 LFS 指针文件时无法正常运行。`current/` 是本机相对路径快捷入口，跨平台使用时直接打开上述正式工程。

此仓库目前交付源码和资源，未发布 macOS／Windows 可执行安装包。

## 实时工作进度

在 Mac 上打开 `current/progress_dashboard/打开进度网站.command`，即可启动本机进度网页。它每两秒读取现有工作记录，用中文显示母舰建模的整体进展、各分工最后做到哪里、阻塞和历史预览。它不会启动模型制作；记录的时间与网页连接时间分别显示。重启电脑后再次双击即可。详见 [进度网站使用说明](outputs/knowledge/blender_workflow/2026-10-10_1256_dashboard_readability_v02/reports/修改说明.md)。

## 当前玩法

游戏名称：**Red Horizon 3D**。打开 [Godot 工程](godot_project/project.godot)，F5 进入 v11 机库；上左侧楼梯，平视飞机按 E／点击，自动完成约6.8秒登机与准备。然后按住 W／RT 沿中央路线飞出机库，机库内松开减速；机尾与追尾镜头出门后自动开放自由飞行：W/S加减速、A/D转向、↑/↓俯仰、Q/E滚转，R重来。目前暂时取消水平飞行距离限制，保留高度保护。详见 [本轮交付](outputs/game/levels/red_horizon_hangar/intro/2026-09-13_1459_distance_limit_off_v12/reports/delivery.md) 和 [阶段进度](docs/HANGAR_INTRO_PROGRESS.md)。

本游戏与原“一号游戏”2D 弹幕项目完全分开。不要打开旧工程查看本游戏更新。详见 [项目边界约定](docs/PROJECT_BOUNDARIES.md)。

战斗试玩：在正式工程打开 [半圆弧空战测试场](godot_project/场景/正面弹幕测试/frontal_combat_test.tscn)，按 F6／fn + F6。当前 v03：四向弧线移动、平滑冲刺、敌机炮口连射与散射。见 [试玩说明](outputs/game/systems/frontal_combat/2026-09-15_1546_arc_dogfight_v03/reports/mac_run_guide.md)。

第二个战斗测试场：[正面弧线战斗](docs/CLASSIC_SHMUP_PROGRESS.md)。当前v06保留半圆弧移动与升降，优化起步、刹车、反向和镜头响应；鼠标直接瞄准，不限射界、不自动吸附，左键射击，空格冲刺。红色荒漠背景、原三波、血量、发射数值、声音与计分保留，默认测试无敌。打开 `场景/传统弹幕测试/classic_shmup_test.tscn` 后 F6。正式接口已准备，尚未连接机库流程。

## 当前使用

- [当前主场景](outputs/art/worlds/red_horizon_hangar/2026-09-09_1539_texture_tiling_fix_v11)：v11 贴图平铺与墙面细节修正。
- [当前机械臂交付](outputs/art/assets/robot_arm/2026-09-08_1735_robot_arm_animation_v09)：v09 骨架、四段动画和 GLB。
- [机械臂 Godot 集成](outputs/game/levels/red_horizon_hangar/robot_arm/2026-09-09_1648_robot_autoplay_sparks_v02)：已接回主机库，播完间隔 10 秒重播，接触飞机时喷发火花；独立演示场景也保留。
- [机械臂运行说明](godot_project/robot_arm/README.md)：自动播放行为、Mac 数字键和脚本调用接口。
- [当前 Godot 工程](godot_project)：可直接打开的运行工程。
- [动画制作经验](outputs/knowledge/animation_workflows/2026-09-09_1532_animation_workflow_lessons_v01/reports/animation_workflow_lessons.md)：可复用的流程、排错和交付清单。
- [火星无限地表](outputs/game/systems/mars_terrain/2026-09-13_1804_zion_restyle_v02)：v01 按种子分块生成的无限火星沙漠，已接入 F5 机库并替换门外旧沙地；调参见 [地表说明](godot_project/场景/火星地表/README.md)。

## 查找历史文件

- [项目总索引](docs/PROJECT_INDEX.md)：按世界场景、独立资产、游戏关卡、游戏系统和知识文档分组。
- [机器可读目录](docs/project_catalog.json)：可按批次 ID、版本、标签、状态和文件类型查询。
- [项目工作规范](AGENTS.md)：新批次、新关卡和新资产应该放到哪里。
- [建模流程](docs/BLENDER_MODELING_PLAN.md)：先出可评候选、早看图和试装、局部修正、分阶段交付；保留多B隔离制作和C独检。
- [建模角色与模块硬规则](docs/MODELING_GOVERNANCE.md)：角色边界、制作与工具研发总预算、阶段检查、D止损和节点报告；当前生产暂停，D尚未启用。
- [自动安全清理](docs/SAFE_CLEANUP.md)：缓存、临时文件和过期预览的保留期、隔离、恢复及废纸篓流程。

## 顶层目录

```text
godot_project/     当前在用的 Godot 工程
current/           当前版本快捷入口
outputs/art/       场景和独立美术资产的历史批次
outputs/game/      关卡集成和公用游戏系统的历史批次
outputs/knowledge/ 可复用流程、调研和经验文档
docs/              索引与元数据
config/            项目维护策略（包括自动清理规则）
tools/             项目管理工具
```
