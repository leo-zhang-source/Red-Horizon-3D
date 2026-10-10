from pathlib import Path
import json, hashlib
RUN=Path(__file__).resolve().parent.parent
ROOT=next(p for p in RUN.parents if (p/'AGENTS.md').exists())
manifest=json.loads((RUN/'data/source_manifest.json').read_text())
prefixes=['ext.belly_service.','ext.radiator.','ext.dorsal.','ext.laser.','ext.plate.','ext.spine.','ext.weapon.','spine.','fin.','weapon.','laser.','dorsal_core.','next.drive.']
removed=[o['name'] for o in manifest['objects'] if any(o['name'].startswith(p) for p in prefixes)]
protected=[o['name'] for o in manifest['objects'] if o['name'] not in removed]
contract={'task_id':'A_BLOCKOUT','scope_revision':RUN.name,'role':'A','thread_id':'01a1149d-1e3e-70b0-958c-31c56f941ff9','input':json.loads((RUN/'data/input.json').read_text()),'removed_source_objects':removed,'protected_source_objects':protected,'new_prefix':'bo.','presentation_prefix':'BO_','output':'workfiles/blockout_candidate.blend','hard_requirements':{'turrets':2,'barrels_per_turret':2,'thrusters':2,'fins':8,'core_center_xy':[0,-67.5],'core_outer_radius':192,'core_top_z':290,'core_bottom_z':211,'laser_anchor':[0,-650,30],'turret_anchors':[[-633,-285,173.76942443847656],[633,-285,173.7693328857422]],'thruster_outlet_width':160,'old_outlet_width':70,'nozzle_axis':[0,-1,0],'max_new_objects':400,'max_evaluated_scene_triangles':1000000,'protected_diff_tolerance':'exact snapshots after save/reopen except float representation quantized 1e-5 in comparisons'},'non_targets':'all other objects including hull.upper/lower, entry/ext.entry, core.*, interiors, original cameras/lights/world/materials','visual_views':['stern','bow','top','side','core','propulsion','weapons','portal'],'limits':'coarse geometry and interface only; no final topology/material/gameplay acceptance; no final rig/animation claim'}
(RUN/'data/task_contract.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n')
(RUN/'reports/SPEC.md').write_text('''# v11整体粗模规格

设计确认：APPROVED_DESIGN.md及data/user_authorization.json；v09整体与v10核心已确认。角色A，只做整体比例、接口及大形，不包办B精建。来源为v06静态检查基线，SHA在data/input.json；不使用撤回v08或未获认可的v07新部件。

坐标米制，+Y尖舰首、−Y宽舰尾、+Z上；基础船壳1800m长2610m宽严格保护。原入口、内部、光照环境、旧相机及非目标物体保持。只在新候选中替换合同列出的实际对象ID；新对象统一bo.*。

粗模目标：两台横向160m喷口（原70m，约2.29倍）、连续嵌入下部的推进肩；两座双管炮和一门厚光学主炮，具独立yaw/pitch父子；八片后掠刃鳍；两段连续低脊线；大曲面分区装甲；半径192m的三层核心，高度约79m，中心(0,-67.5)不移。

核心高度约外径20.6%，为原比例建议的粗模落地取值，后续按图审阅；不据此更改原内部。护甲、推进肩与主炮套筒可按设计嵌入外壳作为安装过渡，但不得改写受保护源对象。取消外置检修和百叶，旧对象在本候选中移除，原文件保留。

预算：新增对象≤400，求值全场景三角形≤1,000,000，保留细节给B精建；实际数据实测记录。输出可重开blend、八视角预览、合同与清单、作者自检、C独立复核和状态。本阶段不做引擎导出/游戏弹幕。

技术：沿用本机Blender5.2.1 LTS、M4、16GB内存，Python API本地执行。M0原链路既有证据复用，并通过本轮源读取、构建、渲染、保存重开复核。
''',encoding='utf-8')
(RUN/'reports/PLAN.md').write_text('''# v11计划与恢复入口

1. 登记真实设计确认和当前blockout阶段；读取实际v06并建立保护快照。已完成。
2. A在新候选落实整舰大形与接口，按task_contract.json列明的对象边界替换；禁止改旧文件。
3. 实际保存重开、自检并渲染/查看多视角；失败只在授权粗模范围内修正，首次失败最多三轮。
4. 创建真实C聊天，交固定哈希与合同，独立复核结构/比例/接口和原内容；C发现问题退A，不直接改后自己通过。
5. 粗模及C意见交用户审阅；这是外层计划规定的首次粗模审阅，不撤销已确认设计。之后冻结接口，按B1舰体/B2推进/B3武器/B4核心派工，A不自行精建全套。

母场景当前唯一写入者A。当前source/checkpoint/候选与技术状态在data/state.json，外层权威在config/blender_workflow_control.json。B尚未派工；C实际ID及交接在coordination.json。正式current不提升，旧v08隔离保留。
''',encoding='utf-8')
(RUN/'reports/TASK_BLOCKOUT.md').write_text('''# A_BLOCKOUT：已授权整体粗模

用户依据与确定方案：APPROVED_DESIGN.md、data/user_authorization.json。任务角色A/01a1149d-1e3e-70b0-958c-31c56f941ff9。

输入版本/路径/SHA：data/input.json；实际对象、移除与保护名单、挂点、数量、预算在data/task_contract.json。依赖：只读源探查与确认方案完成。

允许写：本批次workfiles候选、data检查与清单、renders预览、模型粗模检查点。仅替换明确名单并新增bo.*及BO_预览相机，不改变原对象、材质和世界。禁止写旧批次、内部核心/通路、入口、游戏、旧工程。

硬验收：合同数量/接口/预算、检修百叶全移除、源保护快照一致、无失踪对象/依赖、保存重开。视觉验收：八视角看原轮廓、部件体量、连接、层次、入口及转轴。粗模允许未精建细节，不允许明显悬空、入口遮挡或方案反向。

交付：候选blend、脚本/参数、实际清单、独立检查脚本结果、实看图像、状态。作者自检不冒充C。失败限定候选，记录次数和证据，粗模待用户审阅。
''',encoding='utf-8')
print('CONTRACT',len(removed),'replaced',len(protected),'protected')
