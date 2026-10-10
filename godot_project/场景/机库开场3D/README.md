# 机库开场 · 阶段5自由飞行

打开 Red Horizon 3D 正式工程，F5／fn+F5。WASD走上左侧楼梯，平视飞机按 E／点击；自动准备约6.8秒后，按住 **W / RT** 推进。机库内松开推进会刹停，方向与姿态保持锁定。机尾和后上方镜头都出门后，携带出库速度自动开放自由飞行。

自由飞行：W/S加减速（12–45米/秒）、A/D转向、↑/↓俯仰、Q/E有限滚转；松开姿态输入自动回正。手柄左摇杆控制转向/俯仰，RT/LT加减速，实物手柄尚未验收。

R重新开始；Esc释放鼠标；登机前Space跳跃、Shift快走。原灯光/环境和地面玩家保持。起落架始终放下并锁定。

- 引导速度：`launch_assist_3d.gd` 的 `maximum_speed=10`、`acceleration=4`、`braking=6`、`lift_speed=0.35`、`trigger_deadzone=0.15`。
- 引导路线：`data/launch/route.json`。v11吊钩要求初始轻抬0.2米，越过吊钩后在前进4–10米之间升到1米，再越过门前旧桶。相机世界Y限高6.4米，门外平面30.55，移交位置42.05。
- 飞机碰撞：`data/launch/aircraft_body.scn`，当前343个网格逐件凸包；不要用飞机中心点替代机翼/起落架检查。自由飞行额外检查保守整机包围盒的转角、平移扫掠和起终点，防止持续顶住障碍时穿入。
- 自由操控与边界：`free_flight_3d.gd`；最低离地目标10米，世界高度100/140米、水平距离限制暂时关闭（`distance_boundary_enabled=false`；恢复为true后启用原600/800米返航与挡停）。地表高度直接读取已接入的MarsTerrain接口，原地形代码未改。
- 自由追尾：`flight_chase_3d.gd`，后11米、上4.2米、FOV66、30%滚转；从引导镜头平滑衔接，环境碰撞和逐帧扫掠持续有效。
- 登机运镜：`boarding_camera_3d.gd`；收线/收臂：`preflight_3d.gd`；原追尾/交互旋钮：`hangar_intro_3d.gd`。

停止游戏后修改默认参数，再重新运行。完整参数与证据见[交付说明](../../../current/hangar_intro/reports/delivery.md)、[测试报告](../../../current/hangar_intro/reports/test_report.md)、[阶段进度](../../../docs/HANGAR_INTRO_PROGRESS.md)。

流程：ON_FOOT → BOARDING → PREFLIGHT_CINEMATIC → LAUNCH_ASSIST → FREE_FLIGHT。准备完成时短暂经过PREFLIGHT_READY，整机与相机退出时经EXIT_READY立即移交。`hangar_cleared`由引导组件发出，飞行组件接管后只发一次`intro_finished`，留作未来接口；当前没有跨场景/跨游戏跳转、武器或敌人。
