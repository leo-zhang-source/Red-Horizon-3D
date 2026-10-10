# -*- coding: utf-8 -*-
from pathlib import Path
import json
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());load=lambda n:json.loads((R/'data'/n).read_text());P=load('candidate_proposal_v2.json');A=load('assessment_sections_complete.json');S=load('supplement.json');B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23';F=json.loads((B/'data/fixed_handoff.json').read_text());inputs=load('inputs.json');known={v['path'] for v in inputs}
for v in F['source_bindings'].values():
 if v['path'] not in known:inputs.append(v);known.add(v['path'])
(R/'data/inputs.json').write_text(json.dumps(inputs,indent=2))
lines=['''# B26_P1：一张根盾＋三张内侧大面（只读提案）

**有限提案已完成，未就绪直接建模。** 四张大面及12处宽脚已给出固定数值、原新边线和高差剖面；主问题是内侧主面多出一条203.875×1.5m长槽（305.811m²）。这是极窄源层间隙被退边放大，不将它默认为设计意图；本轮不继续扩搜方法。P先核完整性，A核实际覆盖、退角、分缝与此开放问题，C可独立复算，再决定后续。最后1次模型修正未用，不认可模型或装配。

## 来源与有限选择

P07合同、A0214修订、C0212复核与v09概念/设计绑定inputs.json。只读取B23固定原始三角和邻板数据；本轮没有Blender新提取/模型创建/保存/渲染。原v06/R3/A4均保留；拓扑、材质、世界与原场景灯光没有模型写入。A0214允许局部收边和少量大面，未批准本次具体边线。

按完整已抽取上层片共享边的仿射高度连续性分组（0.02m仅用于连接辨别，不是放宽未来承力容差）：root主区99.4498%、小角0.5502%；inner85.2008%/7.7793%/7.0199%。小数值片来源全部保留。候选取root主区和inner三大区，各自0.75m退边形成名义1.5m相邻缝，轮廓最多0.01m折线简化；没有参数优化搜索、没有重用L=0.65作为设计硬值、没有把两大高差折成竖裙。支脚补齐/精度对象的只读布尔结果修正属于同一候选的技术完成，原脚本与日志保留。

需纠正早期口述：root舍去的是159附近低侧小角（该孤立区源三角725），不是删除高源片159；所有源片包括159/688原件都不改。

## 原新轮廓、面积和退边

机器坐标及每块边界/洞口、原新差集多边形均在candidate_proposal_v2.json；固定候选以此文件为准。没有叠接占位冒充实体覆盖：本候选只分缝，投影重叠面积为0，覆盖按实际拟议多边形并集计算。

|板组|原面积m²|新并集m²|减少m²|保留率|最大外缘退让：采样／保证上界m|\n|---|---:|---:|---:|---:|---:|''']
for name,p in P['plates'].items():lines.append(f"|{name}|{p['original_area']:.3f}|{p['new_union_area']:.3f}|{p['area_removed']:.3f}|{p['retained_percent']:.4f}%|{p['outer_retreat_worst_sample']['distance_to_new_union']:.4f} / {p['outer_retreat_upper_bound']:.4f}|")
lines.extend(['','根板最宽局部退让在原角(238,-181)；其余普通边退0.75m。inner最宽外缘退让样本(364.592,-227.512)，并非203m长槽的宽度。外缘上界由每边1001点＋半采样间距的距离1-Lipschitz界给出，不把采样最大值冒充严格最大。两组均没有外扩原域。inner.1↔inner.2的实际最小缝1.500000m；inner.1↔inner.3为1.499995m（数值误差公开），共同源分界各侧设计退0.75m。inner.2与inner.3相距105.858m，不是相邻缝，不能纳入“缝宽1.5m”统计。','','|大面ID|面积／占原板|底面Z范围m|顶面Z范围m|名义垂直厚／最低法向厚m|脚数|\n|---|---|---|---|---|---|'])
for plate in P['plates'].values():
 for p in plate['parts']:lines.append(f"|{p['id']}|{p['area']:.3f} / {p['fraction_of_original']*100:.4f}%|{[round(v,4) for v in p['bottom_range']]}|{[round(v,4) for v in p['top_range']]}|3 / {p['minimum_normal_thickness_m']:.6f}|{len(p['feet'])}|")
lines.extend(['','底面跟随本大面的实际最高源分片+0.25m，顶面再+3m；不是抬整板越过异层。对应最低法向厚由实际源平面坡度算得，未把垂直3m宣称各处法向3m。未来若A/P要求法向厚度硬值，须另冻结；不得为达数擅自加厚。','','## 每面真实落脚与跨度','','所有12脚为新候选，已按原始未取整三角重核，不能沿用旧8脚结论。每片矩形完整处在实际源面与对应新大面内；与所有原始三角的交域上检查仿射高差极值，0更高层违规。完整世界角点、源对象/三角/多边形/原法向、矩形面积、下脚与上接口在候选JSON。原源下向绕序保留；未来新实体外向法线另验。','','|脚ID|中心XY|长×宽m／投影面积m²|源三角／多边形|\n|---|---|---|---|'])
for plate in P['plates'].values():
 for p in plate['parts']:
  for c in p['feet']:lines.append(f"|{c['id']}|{[round(v,4) for v in c['center']]}|{c['length']}×{c['width']} / {c['area']:.1f}|{c['source']['triangle_index']} / {c['source']['polygon_index']}|")
lines.extend(['','每脚下底=源平面+0.005m，中段为同一矩形足迹的宽薄楔体，上端=源平面+0.25m，与盾底完全同域接合；提议高度0.245m，非细腿或点支撑。未来实际底面需≤0.02m且不穿入，接头/封闭实体尚未创建。','','|大面|第二近不同上接口的全域距离上界m|边界两条连接路线最大长m|未连通边界路线|\n|---|---:|---:|---:|'])
for k,a in A['parts'].items():lines.append(f"|{k}|{a['largest_second_interface_distance_upper_bound']:.4f}|{a['max_selected_boundary_route_length']:.4f}|{a['missing_routes']}|")
lines.extend(['','第二接口上界覆盖每个4m裁剪单元，使用代表点距离加单元最远角点半径，是拟议板域的几何跨度指标；不是实际力学认证。机器记录每个最不利点的两处接口ID。边界点经可见性图给出绕开凹口/长槽到两个不同宽脚的明确折线路径（assessment_sections_complete.json），未来相同板实体提供连续上部连接链。真正网格连续性/厚度、脚和上接口仍待模型检查。长槽使路径绕行，本轮没有掩盖它。','','## 159/688与其他分界截面','','previews/final/section_root_source_159.png显示原低边到Z213源片的跳高；候选只在保留侧源面+0.25m起板，未铺长竖裙。section_inner_source688_interior.png在实际688分界中段展示高低两大面各自低贴源、1.5m开缝；原边点剖面section_inner_source_688.png退边后不再经过拟议板，这不是漏画，通过内侧补剖面显示实际新板。inner_worst_step覆盖最大台阶，inner_lower_local_step覆盖另一条局部台阶；root_worst_step保留额外源转折。每张剖面原点/方向/1001样本/实际命中三角均在assessment_sections_complete.json，没有将插值图当真实模型图。support_sections.png单独标各面脚中段和上接口，脚微间隙有注明竖向夸张，精确值以数据为准。','','## 未解决问题与证据边界','','1. **长槽未就绪**：inner.1内部孔边界面积305.811476m²，最小旋转包围矩形203.874576×1.500000m。原层片1128/1131等极窄区域的原始数值没有删除；孔中点原始最高源Z126.947169，而偏X±0.02m为约137.444/137.452m，表明确有局部源缝/下层命中，不能直接声称整片完美连续。退边将极窄间隙放大到可见长槽；本候选没有偷偷填平源、没有把此槽当批准的新格栅或自由面。本轮到此停止，交P/A明确是否接受或需限定局部桥接提案。\n2. 源最高片覆盖残余：root拟议主面约2.6974e-6m²尚未被导出的顶层分片并集覆盖，inner.3约2.27e-13m²；其余为0。完整原始三角尚在，不把残余算通过。未来模型需用原始域重新得到实际全板覆盖和最高源检查，不能从二维图推出全域零缝。\n3. 已覆盖分片与原始全部源三角重叠域共737次仿射检查，源最高距提议板底约−0.25m，未发现穿入；仅针对当前数字分片，并非未来网格通过。\n4. 五个未修改邻板投影及三角高度区间检查没有候选表面穿入提示，仍不能当全舰/武器空间碰撞验收。supplement.json保存20个与厚度配对有效邻板样本的近邻高度比较，列双方XY/距离/顶高差；不是同XY精确边缘高差，必须保留这一限制。\n5. root局部13m退角是否仍忠实、inner三大面和长槽的视觉是否合理，须A按实际图审；不以97%覆盖率替代设计一致性。所有图是2D数值提案，原灯真实模型效果没有生成或验收。','','## 交接与文件使用','','候选以data/candidate_proposal_v2.json、data/assessment_sections_complete.json和data/supplement.json为准；data/candidate_proposal.json是补齐4/4/2/2脚时写入的同内容工作别名。初始两脚数值摘要保存在log08，脚本保留；因输出名替换漏匹配发生覆盖，未将工作别名谎称冻结初稿。定稿副本另存后再复算。原日志12文件名错误保留。','','系统Python有numpy/shapely/Pillow，无matplotlib；bundled Python亦无matplotlib且无shapely，日志01/02/05保留依赖失败。后改用系统Python数值和Pillow二维图，不安装库。log03 numpy布尔序列化失败修正后log04通过；初始精度对象小buffer造成路径覆盖误报，重建同坐标Polygon后用独立可见性图复核到log13，非修改承力标准。没有新Blender运行、没有环境建模验证宣称。','','本轮A具体边线未批准、C本包未独检、P未发模型合同。下一步仅P/C审核固定提案及开放问题，P交A判具体效果；不自行花最后修正，不扩展新候选。'])
(R/'reports/PROPOSAL.md').write_text('\n'.join(lines))
(R/'reports/FINAL_CORRECTION_PLAN.md').write_text('''# 若后续获批：剩余一次修正的有限执行建议

本文件是计划建议，不是执行授权。前提：A核具体边线/分区和长槽问题；P冻结每面ID、轮廓、厚度、支承、源残余处理与保护，再登记不可变构建/独检脚本。当前不建模。

1. B从固定R3新候选恢复22原件，精确匹配1672源保护；只替两目标板及获批派生B26.root.1 / B26.inner.1–3、*.foot.*，不改1935非目标。边界以获批机器坐标，不临时据失败包围盒调整。\n2. 各大面沿已核源曲率建立共同顶/底细分，名义厚3m；各脚使用明确源三角足迹，完整底面+0.005m、上端与板底同域，中段宽而短。少量边缝无高裙；未获批的长槽/桥接不能自行实施。作者自行选择可靠拓扑，不使用近折线Solidify偶数偏移尖峰。\n3. 构建与检查分脚本。保存候选后独立重开：全顶/底/侧/脚面分类互斥且面积齐全，整片最高源域及真实接触<=.02/0漏源/不穿入，真实上接口/连续支路、最薄值、有限包围盒、自交/退化/非流形。所有边界与源小域纳入，不能忽略裂隙或只看脚角点。\n4. 回归源22/1672和R3其他1935件、原材质/world/灯光/相机、入口与3580排气射线、武器空间、3600对象/400000求值三角预算。新真实场景的全域结果不能由本提案代签。\n5. 用原灯生成同hero/top/repair_zone、两板边/接脚近景并实看对照v09；交固定SHA给C，C结论交P/A。失败保持候选/日志，不再以换批次获得下一次修正，不装配或提升current。
''')
(R/'reports/VISUAL_REVIEW.md').write_text('''# 二维提案图实看记录（非模型视觉验收）

已打开两张source_layers和两张初稿proposed_plan、159/688与inner最坏剖面、支脚示意；另打开final目录两张新旧板形图、source688_interior、lower_local_step、root_worst_step与支脚图。最终其它剖面的数据/几何与初稿相同，仅标注增强；未称看过Blender新图。

root仍为宽整盾形，局部低角退让在图上可读，标注纠正“退让高台”的早期口述。inner三大区仍为宽面，但主面出现一条长斜槽；已测203.875×1.5m并红字标未认可，不能把图中缺陷隐藏。688内侧截面实际看见两个不同源层各贴低薄板，留开口而非高裙；lower_local_step的错层很小。支承剖面为0.245m短楔至3m板体，刻意注明间隙夸张，不是成品效果。

数值图只说明提案关系；原灯材质、全舰搭配、真实拓扑/碰撞、Blender/Godot效果均未验收。
''')
state=load('state.json');state.update(status='one_candidate_complete_open_slit_issue_pending_P_A_C',new_model_attempts=0,remaining_geometric_corrections=1,main_proposal='reports/PROPOSAL.md',next_action='P reviews fixed candidate and slit conflict; A reviews concrete edges; no model release',candidate='B26_P1',model_candidate=None);(R/'data/state.json').write_text(json.dumps(state,indent=2))
(R/'data/scene_manifest.json').write_text(json.dumps({'kind':'proposed IDs only; no scene objects created','actual_scope':['B14.shield.root.1','B14.shield.inner.1'],'proposed_parts':[p['id'] for plate in P['plates'].values() for p in plate['parts']],'proposed_feet':[c['id'] for plate in P['plates'].values() for p in plate['parts'] for c in p['feet']],'inputs':'data/inputs.json','source_and_interfaces':'data/candidate_proposal_v2.json','protected':'All original source/neighbor objects and all model files. Future22/1672/1935 protections remain.'},indent=2))
print('Reports, state and input/source bindings updated; one proposal, no model')
