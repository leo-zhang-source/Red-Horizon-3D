from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
q=json.loads((RUN/'data/vertical_axis_candidate_v2.json').read_text());sec=json.loads((RUN/'data/seat_sections_v2.json').read_text());ref=lambda p:{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
params={'status':'PROPOSED_FOR_P_FREEZE_NO_MODEL_COMMAND_REGISTERED','assignment':'P05_MAIN_SEAT_REPAIR','attempt':'P02 correction1 not started','input':json.loads((RUN/'data/inputs.json').read_text())['candidate'],'roots':q['root_proposal'],'rigid_optical_delta':[0,0,-6],'yaw_axis_world':[0,0,1],'pitch_axis_neutral_world':[1,0,0],'ranges':{'world_yaw':[-25,25],'world_elevation':[0,20],'unintended_roll':0},'fixed_seat':{'id':'B14.laser.fitted_plinth','center_xy':[0,-788],'rx':66,'ry_aft':36,'ry_fore':24,'segments':64,'lower_z':'topmost actual source atXY +0.008','upper_z':'r<=22:75.3; r>22: linear radial blend of75.3 to source_z+2 at asymmetric outer boundary','source_geometry':ref(RUN/'data/actual_geometry.json'),'domain_evidence':ref(RUN/'data/vertical_axis_candidate_v2.json'),'section_evidence':ref(RUN/'data/seat_sections_v2.json')},'foundation':{'id':'B14.laser.foundation','radii':[9,22],'z':[75.3,77.3],'segments':64},'bearing':{'id':'B14.laser.bearing','radii':[9,20],'z':[77.3,79.5],'segments':64},'inlay':{'id':'B14.laser.bearing_inlay','radii':[18,20],'z':[79.3,79.5],'segments':64},'yaw_frame':{'id':'B21.laser.support.yaw_bridge','center_xy':[0,-788],'rx':60,'ry':20,'z':[79.5,87],'segments':64,'parent':'B14.laser.yaw'},'eight_yoke_axle_parts':'B14.laser.yoke/yoke_trim/trunnion/axle_cap +/-1: preserve actual l0 geometry; common world translationZ-6, original parents retained','removed_ids':['B15.laser.support.'+p+'.'+str(s) for p in ['fore_web','aft_web'] for s in [-1,1]],'removed_function_replacement':'continuous actual fixed seat carries foundation; no separate black cheeks','protected_ids':json.loads((RUN/'data/target_groups.json').read_text()),'acceptance_patch_area_m2':{'bearing_to_frame_at_z79_5':1000.5589684841547,'each_yoke_to_frame_at_z87':148.917617974},'patch_area_relative_tolerance':.01,'minimum_declared_bearing_gap_m':0,'maximum_abs_declared_bearing_gap_m':.02,'scope_limits':['no extra objects or materials required','no model creation in numeric probe','original3mount/1913non-target and9optical local meshes protected','new complete scene collision tests required; probe ROI not final scope'],'risks':sec['limits']}
(RUN/'data/parameters_v2.json').write_text(json.dumps(params,indent=2))
rows='\n'.join('|{world_y:.1f}|{width_m:.3f}|{lo:.3f}–{hi:.3f}|{tlo:.3f}–{thi:.3f}|{numeric_cross_section_area_m2:.3f}|'.format(**s,lo=s['bottom_z_range'][0],hi=s['top_z_range'][1],tlo=s['thickness_range'][0],thi=s['thickness_range'][1]) for s in sec['seat_sections'])
seat=q['fixed_seat'];ring=q['fixed_ring'];bodybounds=[[min(p['bounds'][0][i] for p in q['optical_25pose_bounds']) for i in range(3)],[max(p['bounds'][1][i] for p in q['optical_25pose_bounds']) for i in range(3)]]
text='''# P05 技术SPEC数值提案 v2：保持世界Z回转轴

**状态：供P核范围/冻结，未登记模型命令，不是实施授权或已通过模型。** B_WEAPONS，P05_MAIN_SEAT_REPAIR，属于P02初始l0后的correction1；v14视觉3、v19a0/a1和l0历史不清零。输入l0仍是视觉失败候选，SHA40f4ce91f48f5b07a39a784b07d960b57772ec3f443fe56a5d37567bd4b87de6。完整合同、A0158/C0155与设计SHA见inputs；固定数值见parameters_v2.json。

## 方法和预期侧影

保持世界Z偏航与独立俯仰，世界范围±25°/0–20°、零非预期滚转。倾轴方案已排除，原因见AXIS_SEMANTICS.md；并非因数值便利而改变动作。

移除四个独立黑色颊块，用同一真实闭合宽座承接整个源面与回转环。座宽132米，尾侧到首侧长60米，沿斜甲板落脚，中心上端为真实水平承托盘；外围为连续收边斜面，不另加外罩/假甲板。旧黑竖座分离轮廓改为紫色主体宽而连续的固定座，铜色仅保留薄镶边。旋转横梁改成120×40×7.5米的整片椭圆摇架底部，U架实际几何整体降低6米，继续靠近炮体；不采用长细横梁加高腿。

与首次数值草案的区别：旧Y−800对称24米纵向脚距只给尾缘2米过渡，会形成约84.6°高墙，因此未实施。v2改中心Y−788，尾足半径36、首足24，尾缘过渡扩至14米。**仍存在62.198°尾侧斜收边和局部约22.142米厚度，视觉可能仍显高楔；明确作为P评审风险，不把有面积的实体自动当低稳通过。**中性同侧机位须直接判定，不能靠前视隐藏。

## 实际源面/足迹

原甲板中心线坡度0.457227091（24.571163°），静环旧足迹完全覆盖而旧13yaw凸域含无上壳部分。新固定座使用64段不对称椭圆：中心(0,−788)，X半径66，−Y半径36，+Y半径24。下表面每点来自实际最高源三角+0.008m；整个下表面是承力区域，不将空区改名自由面。源数据从完整v06 hull.upper+repair_skin.upper提取、以每个真实三角平面构成二维分区；路径、源三角ID/多边形/分区面积/最高面均保存在vertical_axis_candidate_v2.json，全部候选函数来自actual_geometry.json的已核SHA。不是只在几点打射线。

足迹投影面积{seat_area:.6f}m²，覆盖面积{seat_covered:.6f}m²，漏域{seat_miss:.6f}m²；实际源Z46.749257..74.182883。中心源Z63.209433。静环r22足迹面积{ring_area:.6f}m²，漏域0，源Z53.150437..73.268429。分区计算用于提案；新保存模型底面仍须独立全文域和边界检查≤.02/0miss，不继承此程序结论。

## 根、几何和承力链

platform=(0,−788,63.21743270676236)；yaw=(0,−788,79.5)且轴world+Z；pitch=(0,−736,130)且中性轴world+X。原挂点不动；原层级与scale保持。九光学件共同世界平移(0,0,−6)，局部几何/边/面/材料/修改器均不变。

固定座底为源面+.008。以新中心的径向r≤22，顶面Z75.3；在r22到外边界之间，顶面线性插值为75.3→对应真实源面+2。通过按内圆和源三角细分后焊合整张底片、再统一外边界封边形成单个真实闭合实体；不为每个三角产生内部墙。中央盘与环的几何连接是实接触，不依赖最小距离。

foundation环r9..22，Z75.3..77.3；bearing环r9..20，Z77.3..79.5；bronze inlay r18..20，Z79.3..79.5。旋转ellipse frame半径60×20，Z79.5..87。保持l0的两U架、两饰环、两轴、两轴盖实际几何及原父子关系，只共同世界Z−6；原底面Z93因此到87，原俯仰中心Z136到130。原shaft/bushing机械区域同移，不扩大为整物体碰撞豁免。

承力链：完整固定座底→中心盘Z75.3→foundation→bearing→旋转frame底Z79.5→两U架底Z87→同轴耳轴→受保护炮体。64边形承力环到frame理论面积1000.558968m²；用l0实际三角面平移后裁切新frame域，两侧U脚每侧实际预计148.917618m²。新模型独立测同一界面面积，容差1%，并检查所在平面/间隙；不以overlap计数替代面积。frame X=0截面计划300m²，U架旧Z105.137截面移到Z99.137仍应约559.3933m²；必须实际重开求值检查，不冒充本轮实际截面。

旧B15四颊块仅在新候选中移除，功能由完整固定座承担；映射在parameters_v2。B21横梁ID保留但几何重制为宽椭圆底座；无新增ID或材料需求。B14.fitted_plinth保留3个未使用legacy材质槽防止保存清理原材质。其他1913对象完全保护，包括三原mount、壳、入口、其他模块、灯光/世界/相机和其属性；不改Godot。

## 固定座计划截面（基于真实源面函数，未建模）

每截面401点数值积分，仅供规格预测；模型后重新切实际三角面检验。宽度为真实提案边界解析值。

|世界Y|宽度m|底部最低–顶部最高Z|厚度范围m|预测截面积m²|
|---|---:|---:|---:|---:|
{rows}

尾沿中心线从(−824,Z48.749257)到(−810,Z75.3)，水平14m/升26.550743m，收边坡度62.197667°；这个风险不省略。全座顶Z不超过76.182883，故不含指定机械环的情况下，frame底Z79.5对固定座全局竖直分离至少3.317117m。只是基于计划上包络的保证，实际离散网格必须重新核验。

## 运动预查和独立检查边界

13个yaw角下新frame投影与全部真实源三角分区计算，frame底到有源面区域最高甲板的最小竖直距离2.046111m。无源面部分允许作为有实际中央承托的旋转自由悬出面，不能称贴壳承力面。九件实际光学顶点共同Z−6，再按新根计算25姿态，最低Z88.5，距计划frame顶87为1.5m；合并顶点边界{bodybounds}。这只区分几何上下层，不证明U架/光学相交、其他邻居/实体包含或连续运动。

新候选检查不得仅用bounds：对实际求值三角，最少25pitch/yaw+13yaw及风险中间角；pitch体对自有frame/座/U架及全外部邻件；完整yaw组对静座和全邻件；全v06恢复22context。明确限定轴承/耳轴真实机械接触区域，不使用整物体豁免。原probe保守ROI不能替代全场验收。报告表面、实体包含与连续扫掠分别测了什么；未测不称全动作通过。

还须零新增非流形/退化/支承自交，真实底面最高源一致/0miss/≤.02，九光学原始几何和完整修改器、共同正交刚变、3roots和1913非目标/原材质世界精确，预算3600对象/400000求值三角。供能管线仍未实现，只保留孔径/路径，不凭孔洞当功能通过。

## 图像与交付

同l0前/侧/后/context/extreme机位和原灯材世界；对照v09/l0侧视。另给相机能真实看清座面/承力连接的低角近景，必要透明度或剖切仅允许P另行明确的诊断方式且不能保存模型变化；不重复用黑色无封盖裁剪作通过证据。不得隐藏邻件或只给美化视角。B实看逐图后交C，视觉和结构分别判断；C技术独检/A效果前无装配/正式checkpoint/current。

本SPEC尚待P冻结；未运行任何建模命令。Blender5.2.1LTS、原macOS/CPU环境，先导probe0.182s/RSS414MB。后续构建预计<5秒/1GiB；原同机位六图约30秒/1.7GB，必须P单重槽。一次correction1，不自动追加correction2。所有输入和失败数据保留，任何参数修改形成新提案记录，不修改l0或历史证据。
'''.format(seat_area=seat['area_m2'],seat_covered=seat['covered_area_m2'],seat_miss=seat['missing_area_m2'],ring_area=ring['area_m2'],rows=rows,bodybounds=bodybounds)
(RUN/'reports/SPEC_PROPOSAL_V2.md').write_text(text)
state=json.loads((RUN/'data/state.json').read_text());state.update(status='worldZ_numeric_SPEC_v2_pending_P_freeze',program='read-only probe and numeric domain/axis/spec diagnostics complete; no new model',next='P reviews scope/parameters and visual risk before model registration',technical_spec=ref(RUN/'reports/SPEC_PROPOSAL_V2.md'),parameters=ref(RUN/'data/parameters_v2.json'),excluded_method='inclined yaw rejected: heading/elevation/roll coupling');(RUN/'data/state.json').write_text(json.dumps(state,indent=2))
print(json.dumps({'spec':ref(RUN/'reports/SPEC_PROPOSAL_V2.md'),'parameters':ref(RUN/'data/parameters_v2.json'),'fixed_seat_area':seat['area_m2'],'fixed_seat_source_count':seat['source_count'],'fixed_seat_cells':seat['cell_count'],'bodybounds':bodybounds},indent=2))
