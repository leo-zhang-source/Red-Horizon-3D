# 正式接入准备 v06

仍只运行独立F6测试场，未接入机库、巡航或F5。

`begin_encounter(context)`、`set_encounter_paused(bool)`、`get_encounter_result()`、`restart_encounter()`、`request_return()`与开始/结束/返回信号保持。上下文和结果按副本传递。embedded默认正常伤害，F6默认测试无敌；显式context.test_invincible可覆盖。诊断、开挂、跳波持续标记，不写正常最高分。

Legacy提供原波次、攻击计时、血量、计分、声音与结算。classic_arc_bridge负责三维移动、镜头、子弹和命中；classic_arc_view负责固定世界坐标与红色荒漠背景。旧2D Area碰撞及二维激光伤害关闭，不能同时启用两套命中。核心、炮台、船体沿用原伤害回调。

3840×2160是视口内逻辑坐标，UI适应实际窗口；无project级伸缩设置。暂停、慢动作和音频只影响本实例。新纪录用records_frontal.cfg保护旧records.cfg；音量仍用audio.cfg。性能schema_version=2，version=v06，combat_form=frontal_arc；无图形检查real_time_graphics=false。

第一场CombatPlayer3D、CombatCamera3D、CombatDash只复用，不修改。不注册会覆盖宿主的combat_*输入，不暂停全树。正式接入仍需上层管理出击时机、宿主输入、暂停与返回，当前测试不等于正式流程已连接。
