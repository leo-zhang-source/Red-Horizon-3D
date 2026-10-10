from pathlib import Path
import json,math
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import set_precision
R=Path(__file__).resolve().parent.parent
load=lambda n:json.loads((R/'data'/n).read_text())
P=load('numeric_support_proposal_v4.json');A=load('proposal_assessment.json');D=load('source_probe.json');I=load('inspect_result.json');out={};rows=[]
for name,d in D.items():
 foot=Polygon(d['polygon_xy']);raw=[Polygon([v[:2] for v in t['vertices']]) for t in d['source_pool']];raw=[p for p in raw if p.area>0];union=unary_union(raw);dists=[p.hausdorff_distance(set_precision(p,1e-7)) for p in raw if not set_precision(p,1e-7).is_empty];margins=[]
 for c in P['plates'][name]['chosen_supports']:
  t=next(t for t in d['source_pool'] if t['source_object']==c['source']['source_object'] and t['triangle_index']==c['source']['triangle_index']);tp=Polygon([v[:2] for v in t['vertices']]);fp=Polygon(c['footprint_xy']);margins.append({'id':c['support_id'],'original_triangle_boundary_margin_m':fp.distance(tp.boundary),'nominal_plate_boundary_margin_m':fp.distance(foot.boundary)})
 out[name]={'original_projected_source_union_missing_area_m2':foot.difference(union).area,'max_source_triangle_precision_hausdorff_m':max(dists),'precision_grid_m':1e-7,'maximum_single_vertex_rounding_bound_m':math.sqrt(2)*.5e-7,'overlay_caveat':'Repeated Boolean operations on rounded line intersections do not prove exact source topology. Per-edge displacement/holes not certified solely by this vertex bound. Visible-domain residuals retained; no precision relaxation.','patch_original_margins':margins}
 p=P['plates'][name];a=A['plates'][name];q=a['worst_boundary_conflict']['query'];w=a['worst_boundary_conflict']['actual_source_obstacle_witness']
 rows.append(f"## {name}\n\n原设计五边形：`{p['nominal_polygon']}`，CW，面积 {p['nominal_area']:.3f} m²。原始完整源投影未覆盖面积 {out[name]['original_projected_source_union_missing_area_m2']:.12g} m²；最高层分域 {p['complete_source_domain']['visible_piece_count']}片，数值缺口 {p['complete_source_domain']['missing_area']:.12g} m²，分片面积和−并集面积 {p['complete_source_domain']['overlap_area_numerical']:.12g} m²。后两者是数值残余，不宣称零缝全域证明。\n\n实际源高程范围 {p['source_z_bounds_full_domain']}。原R3求值投影较原设计缺 {p['R3_actual_evaluated_projection']['nominal_uncovered_area']:.6f} m²、外扩 {p['R3_actual_evaluated_projection']['outside_nominal_area']:.6f} m²；含原几何缺陷与厚度/倒角，不据此改名义边界。\n\n提议底面采样范围 {p['proposed_field']['sampled_bottom_z_range']}；顶面采样范围 {p['proposed_field']['sampled_top_z_range']}；全域安全顶高上界 {p['proposed_field']['top_upper_z_bound']:.6f}m（非实际新模型界限）。\n\n**方法冲突**：边点 {q['xy']} 的源高 {q['observed_highest_z']:.6f}m；三角 {w['source_triangle']}／多边形 {w['source_polygon']} 的源点 {w['source_xy']} 高 {w['source_z']:.6f}m，只距 {w['xy_distance']:.6f}m。坡度0.65的连续上包络在边点至少需到 {w['required_bottom_z']:.6f}m；对应底下间隙 {q['bottom_clearance']:.6f}m。此约束下不能称低薄落座可行；未证明所有其他方法都不可行。\n\n|区域／ID尾段|中心XY|长×宽／投影面积m²|真实源三角／多边形|提议支承高保守上界m|\n|---|---|---|---|---|")
 for c in p['chosen_supports']:rows.append(f"|{c['region']}|{c['center']}|{c['length']}×{c['width']} / {c['projected_area']:.1f}|{c['source']['triangle_index']} / {c['source']['polygon_index']}|{c['certified_height_upper_bound']:.6f}|")
 rows.append(f"\n每片下脚：上表真实源三角平面+0.005m垂直偏移；完整世界角点、源法向、面积、81个上下接口样本和截面见 numeric_support_proposal_v4.json。中段提议为满脚面积低楔体，上端接连续3m盾体底面。脚在原始三角内部的真实余量见 precision_assessment.json；逐片与全部原始源三角求交，在交多边形所有角点评估线性高差，没有更高层违规（数值核对阈值1e-6m，不替代0.02m验收）。没有任何实造支座。\n\n两路径仅是拟议接口：每个查询点列最近两个不同支座，最远第二接口距离 {a['two_path_sample_max_second_distance_m']:.6f}m。原五边形内可以连到这两脚，但没有负载计算、实际接头或全域最大跨度证明，**不足以冻结最终跨度**。源顶层共享边台阶记录 {len(a['full_visible_domain_shared_discontinuities'])}条；边线精度残余可能使某些邻接未匹配，原始所有三角及采样跳变均保留。")
(R/'data/precision_assessment.json').write_text(json.dumps(out,indent=2))
header='''# P04 只读源面测量与支承方法结论

**本轮源测量完成；所评估的连续低坡度盾面方法存在明确大边缘空隙，不建议直接冻结最后一次模型修正。** 未创建/修改/保存模型、未渲染新造型、未装配。v14原视觉修正3次、v20已用2次几何修正及剩余1次不变。C需独立复核本固定包，P据此安排后续，作者测量不是C通过。

当前角色B_SURFACE；A0133只允许原设计范围内的宽整连续面与真实宽脚/短楔肋，P04仅派只读前置。源v06、R3、失败A4及设计绑定见inputs.json，前后SHA全部相同。失败A4未作为正常高度基准。SPEC和登记脚本保持原哈希。

## 测量及方案的区别

实际Blender5.2.1 LTS，路径 /Applications/Blender.app/Contents/MacOS/Blender，macOS27 ARM，Cycles；只读开源、求值提取用时0.347s、RSS442204160字节。root1946/1946、inner2067/2067查询成功，但5m网格与每边41点只是样本；完整三角已抽取供域分析。性能不是渲染或Godot实测。

有效邻板仅作为尺度参考：闭合/无退化不等于全部厚度合格。upper/lower/outer/shoulder/spear各有116/116/59/200/179配对成功，1/0/3/1/1漏测；极值包含局部异常，不静默丢掉。稳定配对2.5–2.8m样本的90分位坡度上取整得到提议L=0.65，这不是A/P批准限值。原实际样本和排除计数见neighbor_thickness.json及numeric_support_proposal_v4.json。边界邻接比较逐项保留真实厚度已配对邻板点、高差与XY距离；是不同位置的尺度参照，未冒充同位置精确板缝高差。

数值方法提议：底面 B(x)=sup_q[source_z(q)−0.65×XY距离(x,q)]+0.25m，q覆盖原轮廓内全部实际源三角；顶面=B+3m。这是最小0.65-Lipschitz源上包络加间隙，跟随实际局部源，不是整板统一抬高。名义垂直厚度3m；数学最小垂距界约2.515331m；提议短支承上限6m、脚间至少2m。所有这些仅供评估，未冻结。实际小脚区域可以满足，而整片边缘空隙否定了本方案直接实施资格。

## 数值错误与覆盖限制

原浮点差集在共享边(273.45748779762329,-164.22483877836655)发生GEOS TopologyException；原脚本/log03及凸交修订/log04保留。v3用1e-7m XY叠加精度网格跑通，v4增加脚间分离；源坐标原件完全未改。单次舍入顶点位移界7.0711e-8m，但不能代替重复求交后的全域误差证明。实际三角Hausdorff变化、原始源并集覆盖、数值上层分域的正负面积残余和root小缝均公开。精度处理未改0.02m承力要求。

为避免从精度叠加直接推出脚有效，另用未取整原始三角对8片完整脚做交集/仿射高差核对，记录三角来源、整片外面积和最小边距；全部源点查询计数原样留存。真实源很多三角原绕序法向朝下，原件不翻法向；其作为实际最高位置的证据与未来新支座外向法线要求分开。该问题须C复核，不能标源法向全部正确。

'''
footer='''
## 后续独立检查合同建议（尚未获模型任务）

未来真实每个求值面必须恰归一个类：visible_shield（顶面）、bearing_foot（源落脚底面）、rib（脚至上接口的侧/中段）、bounded_free_span（两有效支路之间的板底）、side_wall（限定3m板边）。以面稳定ID清单和面积总和核对互斥且齐全；上接口可作为体内连接截面另表。旧失败连接不能改名逃过检查。

承力脚必须用完整三角域与源最高层叠加，逐个交域上检查有符号差和边界/面内极值，<=0.02m、无穿入、0漏源；短距离BVH另核，并保留所有成功/失败计数。上下连接要实际封闭连接、无悬浮缝；检查完整脚、中段、上接口、自由底面的源交穿。实体检查包括退化、法线、边关联、体积、非相邻三角自交和有限包围盒；3m厚度/最小法向厚度与每片真实板缝/顶底包络需在冻结方案内核对。原源22恢复/1672保护、1935非目标、3580排气射线、入口、材料/灯光/世界、3600对象及400000求值三角上限照旧。

当前全域跨度和同位置邻板边界高差未充分冻结，数值包络有10/54m边空隙，不能把8片脚可落地换算成整板可行。下一步由P/C核对源分层与脚数据，P将具体造型冲突交A决定仍符合低薄边界的方法；不能据本提案直接开最后一轮模型修正。
'''
(R/'reports/METHOD_PROPOSAL.md').write_text(header+'\n\n'.join(rows)+footer)
state=load('state.json');state.update(status='readonly_complete_method_conflict_pending_C_P',validation={'source_measurement':'executed; samples and full triangles retained','proposal':'numeric_method_conflict_not_ready_to_freeze','C':'pending_independent_review','user_acceptance':'not_claimed'},next_action='P/C review fixed source/foot proposal; resolve low-thin edge clearance before separately released final correction',evidence=['data/inspect_result.json','data/numeric_support_proposal_v4.json','data/proposal_assessment.json','data/precision_assessment.json','reports/METHOD_PROPOSAL.md']);(R/'data/state.json').write_text(json.dumps(state,indent=2))
print(json.dumps(out,indent=2))
