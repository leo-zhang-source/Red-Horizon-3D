import json,hashlib,datetime,shutil,subprocess
from pathlib import Path
B=Path(__file__).resolve().parents[1];P=next(p for p in B.parents if (p/'AGENTS.md').is_file())
def read(n):return json.loads((B/'data'/n).read_text())
a=read('animation_validation.json');g=read('baked_geometry_validation.json');god=read('godot_validation.json');rt=read('glb_roundtrip_validation.json');assert a['status']==g['status']==god['status']=='PASS';assert 'GODOT_TEST_CONTROLS PASS' in (B/'logs/godot_test_controls.log').read_text()
inputs=read('input_manifest.json');frozen=B/'backups/v08_frozen_input.blend';assert hashlib.sha256(frozen.read_bytes()).hexdigest()==inputs[0]['sha256']
resume=read('input_resume_audit_2026-09-09.json');retained=[]
for r in resume:
 p=P/r['path'];actual=hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None;retained.append({'path':r['path'],'resume_sha256':r['current_sha256'],'delivery_sha256':actual,'unchanged_since_resume':actual==r['current_sha256']})
assert all(r['unchanged_since_resume'] for r in retained)
for file in ['RobotArm_ARES_Service_v09.glb','Red_Horizon_ARES07_Aircraft_v09.glb']:
 assert hashlib.sha256((B/'models'/file).read_bytes()).hexdigest()==hashlib.sha256((P/'godot_project/assets'/file).read_bytes()).hexdigest()
for p in (P/'godot_project/assets').glob('*v09.glb.import'):shutil.copy2(p,B/'godot'/p.name)
metrics={'checked_animation_frames':len(g['frames']),'minimum_body_aircraft_edge_clearance_m':min(r['body_aircraft_conservative_edge_clearance_m'] for r in g['frames']),'maximum_hose_endpoint_error_m':max(max(h['endpoint_error_m']) for r in g['frames'] for h in r['hoses']),'minimum_hydraulic_overlap_m':min(h['overlap_m'] for r in g['frames'] for h in r['hydraulics']),'minimum_hydraulic_closed_end_clearance_m':min(h['closed_end_clearance_m'] for r in g['frames'] for h in r['hydraulics']),'maximum_godot_blender_bone_position_error_m':max(c['max_blender_position_error_m'] for n,r in god.items() if n.endswith('.glb') for c in r['clips'].values()),'maximum_static_world_bbox_error_m':rt[1]['static_check']['max_world_bbox_error_m']}
clips='\n'.join(f'| `{name}` | 1–{count} | {count/24:g} 秒 |' for name,count in a['clips'].items())
report=f'''# ARES-07 机械臂 v09 交付与验收报告

完成日期：2026-09-09；批次起始日期：2026-09-08。依据 `robot_arm_animation_plan_v09.md` 顺序执行六个大任务。

## 交付结论

独立机械臂资产、保留原机库的 Blender 主文件、四段骨骼动画、两份 GLB 和隔离 Godot 测试场景已完成。里程碑 A（骨架与附件）、B（动画）、C（Godot 自动测试）均通过。本轮未制作火花、烟雾、声音、飞机、挡轮器或电缆动画。最终视觉确认由用户结合录屏完成。

- [预览与下载页](../previews/index.html)
- [Blender 主文件](../models/Red_Horizon_ARES07_Aircraft_v09.blend)
- [独立机械臂 GLB](../exports/RobotArm_ARES_Service_v09.glb)
- [完整场景 GLB](../exports/Red_Horizon_ARES07_Aircraft_v09.glb)
- [Godot 完整播放录屏](../previews/Robot_Maintenance_Godot_v09.mp4)
- [Blender 完整动作预览](../previews/Robot_Maintenance_Blender_v09.mp4)
- [骨骼检查图](../renders/preview/rig_bones_v09.png)

## 源文件与当前项目状态

首次读取的 v08 实际包含 **2399 个对象、0 个 Armature、0 个 Action**，比计划中的对象计数少 1；骨架和动作均以实际文件为依据。作者控制层级、三根 Curve 软管和两组液压朝向约束与计划一致。

2026-09-08 21:20 前核对，原 v08、Godot 项目设置、main.tscn 和原 v08 GLB 均与首次输入哈希一致。暂停期间，v08 于 22:00 更新，主场景随后改为 v10，并新增玩家控制；旧 Godot v08 GLB 已由其他项目工作移除。不能把当前旧路径的哈希一致性标为通过。

2026-09-09 续作时，从原目录 `.blend1` 找回了**字节完全一致的首次 v08 输入**，保存为 [v08_frozen_input.blend](../backups/v08_frozen_input.blend)。SHA-256：`{inputs[0]['sha256']}`。本批次继续使用这一冻结基线；没有回滚新 v08，没有替换正式 v10 主场景、玩家脚本或当前项目设置。续作前后这些现有文件哈希一致，见 [续作审计](../data/input_resume_audit_2026-09-09.json) 和 [交付审计](../data/delivery_validation.json)。

因此，本批次完整 GLB 保留的是**首次 v08 布局**；正式 v10 中的老化贴图、最新照明和玩家逻辑没有合并进本批次。独立机械臂 GLB 供后续正式整合使用。

## 姿态、骨架与附件

- 进行了 625 组邻近角度搜索。原候选 `+40/-30/-40/-70` 与右翼相交，未采用。
- 最终折叠角度：BaseYaw 0°、BasePitch +40°、Shoulder −20°、Elbow −30°、Wrist −70°、ToolRoll 0°。工具中心距底座的水平距离约 1.566 米。三个通过候选及同机位图片见 [候选数据](../data/accepted_fold_candidates.json) 与预览页。
- 工作姿态的 BasePitch 改为 +1.75°，消除原 v08 夹爪进入发动机表面的情况。工具接触挂点距表面约 {a['contact_error_m']*100:.3f} 厘米。
- `RIG_RobotArm` 共 32 根骨骼：9 根核心 FK/夹爪骨、4 根液压骨、18 根软管骨和 1 根 `SOCKET_FX_EngineContact`。
- 根骨和骨架对象均为零位移、零旋转、单位缩放。所有动作中根骨固定。
- 92 个刚性零件保留为独立导出网格，每个顶点仅一个骨骼、权重 1.0，权重和误差为 0。逐关节跟随检查最大误差约 0.0029 毫米。
- 原始物体、控制 Empty、Curve 和约束保存在隐藏的 `AUTHOR_RobotArm` 集合。`EXPORT_RobotArm` 为骨架及 95 个网格（92 刚体 + 3 软管），不存在 Curve、Constraint、Driver 或作者 Empty 的运行时依赖。
- 三根软管各使用 6 根骨骼、41 圈截面、每圈 12 顶点和规范化渐变权重。第一轮发现后轴承盖边缘干涉，已回退软管阶段，向外调整路径并重建后续动画；失败记录保留在 [geometry_round1_rejected.json](../data/geometry_round1_rejected.json)。

## 四段动画

统一 24 fps，逐帧烘焙位置、四元数旋转与缩放。

| Action | Blender 作者帧 | GLB/Godot 时长 |
|---|---|---|
{clips}

完整动画：1–24 帧折叠停留；25–96 展开；97–192 工作；193–264 折回；265–288 折叠停留。模块与完整片段逐帧对应。工作中两次主要抬起—落下，加一次较小的整理动作；最大肘部摆动 4°、腕部 6°、底座 ±0.6°、工具滚转 ±5°、夹爪单侧滑动 0.006 米。

`FX_CONTACT` 记录于工作片段第 25/73 帧、完整动画第 121/169 帧（5.0/7.0 秒）。[事件清单](../data/contact_events.json) 与 GLB 动画 extras 均保留这些记录。挂点可由 `BoneAttachment3D` 定位；本轮没有效果实例。

Blender 的 N 个作者采样帧覆盖 (N−1)/24 秒，因此 GLB 在精确的 3/4/3/12 秒终点补入相同姿态的保持边界。作者 Action 仍保持指定的 1–N 帧。这避免导入后得到 2.958 秒或 11.958 秒的片段。

## 验证结果

| 检查 | 实测结果 |
|---|---:|
| 检查的动画帧总数 | {metrics['checked_animation_frames']} |
| 导出网格最低 Z | 0 米 |
| 主体到飞机的保守边缘间隙下界 | {metrics['minimum_body_aircraft_edge_clearance_m']:.6f} 米 |
| 三根软管最大端点误差 | {metrics['maximum_hose_endpoint_error_m']:.9f} 米 |
| 液压杆与缸体最小轴向重叠 | {metrics['minimum_hydraulic_overlap_m']:.6f} 米 |
| 液压杆至缸体封闭端最小轴向余量 | {metrics['minimum_hydraulic_closed_end_clearance_m']:.6f} 米 |
| 折回前工具先行脱离量 | {a['withdraw_before_large_fold_m']:.6f} 米 |
| Blender 工作循环/完整动画首尾位置与角度误差 | 0 / 0 |
| GLB 回导静态网格包围盒最大误差（2196 个对象） | {metrics['maximum_static_world_bbox_error_m']:.9f} 米 |
| Godot 对 Blender 骨骼采样最大位置误差 | {metrics['maximum_godot_blender_bone_position_error_m']:.9f} 米 |
| Godot BoneAttachment3D 挂点误差 | 0 米 |

碰撞检查使用实际评估网格的 BVH 三角形相交、最低点及最多 2 厘米间隔的边缘采样，边缘间隙扣除 1 厘米采样不确定量。工具也完成无飞机三角形相交检查。自碰撞保留原装配中的轴承、销轴和缸杆嵌合；新增底座接触通过交点计算确认位于原转轴壳体内部。该检查是离散动画帧的几何验收，不等同于连续体积碰撞或工业机械行程认证。

- [骨架/权重数据](../data/core_rig_validation.json)
- [物体—骨骼映射](../data/object_bone_mapping.json)
- [动画与首尾检查](../data/animation_validation.json)
- [528 帧网格检查](../data/baked_geometry_validation.json)
- [GLB 回导检查](../data/glb_roundtrip_validation.json)
- [Godot 自动验收](../data/godot_validation.json)

## Godot 接入与使用

当前项目中新增 `res://v09_robot_test/robot_animation_test.tscn`，正式 `main.tscn` 保持 v10 引用。可直接打开测试场景并按 F6，或运行本批次 [启动脚本](../scripts/run_robot_test.command)。

- 1–4：分别播放展开、工作循环、折回和完整动画。
- Space：暂停/恢复；折叠空闲时开始完整演示。
- R：停止并回到折叠 Rest Pose。
- “Deploy > Work x3 > Retract”：运行连续组合并复位。

两份 GLB 都在 Godot 4.6.3 中验证了四个命名动画、32 根骨骼、24 fps 导入、十次工作循环、三次完整动画、连续组合和复位。另对测试界面的所有播放按钮、暂停、恢复和复位进行了实际脚本调用检查。最终日志无动画导入、缺失骨骼轨道或脚本错误。

Godot 默认优化曾造成最高约 1.3 厘米的动作偏差，已在两个新资产的 `PATH:AnimationPlayer` 导入设置中关闭 optimizer/compression。设置依据与实际复测一致，参见 [Godot 官方导入器源码](https://github.com/godotengine/godot/blob/4.6-stable/editor/import/3d/resource_importer_scene.cpp)。没有在 Godot 内重做动画。

## 材质与预览边界

Blender 主文件保留完整原材质。GLB 对程序化节点的支持有限，原黄色涂装导出时会丢失颜色；本批次仅对机械臂该材质补入原 diffuse 颜色 `(0.70, 0.43, 0.095)` 和依据原粗糙度节点计算的均值 0.31。完整程序化细节仍在 Blender 中，GLB 未进行整场景贴图烘焙。

飞机和机库的材质分配与冻结输入一致；重复及未使用材质槽由 GLB 合并，回导检查按实际被面使用的材质名称核对。旧场景的其他程序化材质在隔离 Godot 预览中可能偏灰白，最新 v10 的贴图不在此资产中。

隔离测试场景屏蔽导入灯的显示，使用自己的检查灯光，便于查看动作；原 Blender 相机、灯光和 GLB 灯参数未被修改。Blender 预览为 480×312、12 个渲染采样/秒编码为 24 fps；Godot 录屏为 1280×720、24 fps、完整 12 秒。

## 可复现与审计

构建、姿态搜索、绑定、烘焙、导出、回导、Godot 安装和验证脚本均位于 `scripts/`，Godot 脚本及最终 `.import` 设置镜像位于 `godot/`。历史阶段工作文件位于 `models/`，正式入口为 `Red_Horizon_ARES07_Aircraft_v09.blend`。原始候选模型仅作过程记录，以 `selected_pose.json` 和正式主文件为最终依据。

所有正式文件哈希见 [delivery_manifest.json](../data/delivery_manifest.json)。本批次不自动替换正式 v10 中的静态机械臂；将独立机械臂接入当前正式游戏时，应针对 v10 的最终布局再做整合检查。
'''
(B/'reports/robot_arm_animation_v09_delivery.md').write_text(report)
validation={'status':'PASS_WITH_BASELINE_HISTORY_DISCLOSED','milestones':{'A':'PASS','B':'PASS','C_automated':'PASS','user_visual_confirmation':'pending_user_review'},'metrics':metrics,'frozen_v08_sha256':hashlib.sha256(frozen.read_bytes()).hexdigest(),'original_path_hash_unchanged_across_pause':False,'original_input_recovered_byte_exact':True,'current_v10_project_retained':retained,'completed_at':datetime.datetime.now().astimezone().isoformat()}
(B/'data/delivery_validation.json').write_text(json.dumps(validation,indent=2))
html='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ARES-07 机械臂 v09</title><style>*{box-sizing:border-box}body{margin:0;background:#111820;color:#e6edf4;font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}main{max-width:1180px;margin:auto;padding:50px 24px}h1{font-size:42px;line-height:1.2;margin:0 0 16px}h2{font-size:24px;margin-top:42px}p{color:#b1bec9}a{color:#f4c96f}video{display:block;width:100%;max-height:660px;background:#060a10;border-radius:12px;margin:20px 0}nav{display:flex;gap:12px;flex-wrap:wrap;margin:24px 0}nav a{padding:10px 16px;border:1px solid #3e4d59;border-radius:6px;text-decoration:none}.pill{display:inline-block;color:#badfca;border:1px solid #426252;border-radius:30px;padding:5px 14px;margin-right:8px}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}.grid img{width:100%;border-radius:8px}.grid small{color:#b1bec9}.note{border-left:3px solid #d1a859;padding:12px 18px;background:#1a2631}details{padding:14px 0;border-bottom:1px solid #33414e}summary{cursor:pointer}footer{color:#8d9eac;margin-top:40px;font-size:14px}@media(max-width:750px){.grid{grid-template-columns:1fr}h1{font-size:32px}}</style><main><p>RED HORIZON / ARES-07</p><h1>机械臂动画 · v09</h1><p>折叠 → 展开 → 发动机维护 → 收回。独立骨架资产与四段可复用动画。</p><span class="pill">4 段动画</span><span class="pill">32 根骨骼</span><span class="pill">Godot 自动验收通过</span><nav><a href="../models/Red_Horizon_ARES07_Aircraft_v09.blend">Blender 主文件</a><a href="../exports/RobotArm_ARES_Service_v09.glb">独立机械臂 GLB</a><a href="../exports/Red_Horizon_ARES07_Aircraft_v09.glb">完整场景 GLB</a><a href="../reports/robot_arm_animation_v09_delivery.md">验收报告</a></nav><div class="note">本批次基于最初的 v08 布局。当前正式 v10 场景、贴图和玩家控制保留原样；机械臂已装入隔离测试场景。</div><h2>Blender 动作预览</h2><video controls loop preload="metadata" poster="../renders/preview/animation_001.png" src="Robot_Maintenance_Blender_v09.mp4"></video><h2>Godot 实际播放 · 12 秒</h2><p>四段动画、效果挂点、循环与复位均已通过测试。场景使用检查灯光；机库和飞机的最新 v10 贴图未合并。</p><video controls preload="metadata" poster="../renders/preview/godot_contact.png" src="Robot_Maintenance_Godot_v09.mp4"></video><h2>折叠姿态候选</h2><div class="grid"><div><img src="../renders/preview/fold_candidate_01.png"><small>选定：+40 / −20 / −30 / −70°</small></div><div><img src="../renders/preview/fold_candidate_02.png"><small>备选：+40 / −20 / −35 / −65°</small></div><div><img src="../renders/preview/fold_candidate_03.png"><small>备选：+40 / −20 / −40 / −60°</small></div></div><details><summary>查看骨骼与 Rest Pose</summary><img style="width:100%" src="../renders/preview/rig_bones_v09.png"></details><details><summary>在 Godot 中操作</summary><p>打开 <code>res://v09_robot_test/robot_animation_test.tscn</code> 并按 F6。1–4 切换动画；Space 暂停/恢复；R 停止并折叠。组合按钮会执行展开、三次工作循环、折回并复位。</p><a href="../scripts/run_robot_test.command">启动隔离测试场景</a></details><footer>制作与验证：Blender 5.2.1 LTS / Godot 4.6.3 · 2026-09-09。详细验证方法、输入版本变化和限制见验收报告。</footer></main></html>'''
(B/'previews/index.html').write_text(html)
files=[]
for directory in ['models','reports','previews','godot','backups']:
 for p in sorted((B/directory).glob('*')):
  if p.is_file():files.append({'path':str(p.relative_to(B)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(B/'data/delivery_manifest.json').write_text(json.dumps(files,indent=2))
print('DELIVERY_PACKAGED',len(files),metrics)
