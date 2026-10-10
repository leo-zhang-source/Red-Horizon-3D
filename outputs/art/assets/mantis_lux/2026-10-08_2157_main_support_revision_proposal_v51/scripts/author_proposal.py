from pathlib import Path
import json,hashlib,copy
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parents[1]
def read(p): return json.loads((ROOT/p).read_text())
def write(p,v): (RUN/p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def md(p,s): (RUN/p).write_text(s.strip()+'\n')
d=read(str(RUN.relative_to(ROOT)/'data/dispatch.json'))
b34='outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34/data/proposed_parameters.json'
p=read(b34)
changes=[]
def change(id,field,before,after,effect): changes.append(dict(id=id,field=field,before=before,after=after,effect=effect))
newplanes={k:[v[0],v[1],v[2]-6.5] for k,v in p['fixed_seat']['upper_planes'].items()}
change(p['fixed_seat']['id'],'fixed_seat.upper_planes',p['fixed_seat']['upper_planes'],newplanes,'降低原楔面；保留真实源域和0.5m最小座厚，不靠外包蒙皮隐藏楔台')
change(p['foundation']['id'],'foundation.z',p['foundation']['z'],{'bottom':'max(74.0, S(x,y)+0.5)','top':83.0},'环壁名义最大厚9m；在升高舰面处收短，保留后扇区开放空气；S为原始全源最高有效表面，不用单一近似平面替代')
change(p['yaw_frame']['id'],'yaw_frame.ellipse',p['yaw_frame']['ellipse'],{'planar_domain':'union of regular 64-gon radius 35 centred (0,-789), and rectangle [-60,60] x [-799,-779]','z':[84.5,87.5],'polygon_phase':'theta_i=2*pi*i/64, i=0..63; exact same phase as original bearing'},'取消宽椭圆盘前后长边；中心圆层配横向连续托梁，非相交网格叠放')
profile=[[-799,87.5],[-779,87.5],[-738,98],[-732,108],[-732,126],[-748,137],[-764,134],[-782,114],[-799,106]]
for id in p['yokes']['ids']:
 change(id,'yokes.yz_profile',p['yokes']['yz_profile'],profile,'后脚竖向增厚、拓宽斜臂下轮廓；足底20m和X厚12m不变，不拉动轴帽')
write('data/proposed_changes.json',{'status':'proposal_only_no_candidate_geometry','source_parameters':b34,'changes':changes,'unchanged':{'body_ids':p['body_ids'],'body_delta_from_B24':p['body_delta_from_B24'],'shaft_delta_from_B24':p['shaft_delta_from_B24'],'root_transforms':'exact B38 actual roots, including platform Z62.76020431518555 (not B34 ideal decimal)','world_yaw':[-25,25],'pitch':[0,20],'fixed_seat_footprint':p['fixed_seat']['footprint'],'fixed_seat_bottom_gap':.008,'fixed_seat_floor_upper_minimum':.5,'fixed_seat_max_allowed_vertical_solid_thickness':22.142,'foundation_radii':[14,36],'bearing':p['bearing'],'inlay':p['inlay'],'yoke_x_intervals':p['yokes']['x_intervals'],'yoke_contact_patches':p['yokes']['contact_patches'],'foundation_partial_contact_fraction_min':.55,'interface_area_tolerance_fraction':.01,'materials':'all exact original bindings and datablocks','license_count':10,'new_ids':[],'removed_ids':[]},'unknown':['new actual contact areas and open-air extent','new complete self/cross intersection and containment','continuous motion and E1','original lighting visual success','entry clearance'],'diagram_only_source_plane':[0,0.4572270911429639,423.5043805274179]})
write('data/inputs.json',{'contract':d['contract'],'inputs':d['inputs'],'extra_inputs':[{'path':x,'sha256':hashlib.sha256((ROOT/x).read_bytes()).hexdigest()} for x in ['AGENTS.md','docs/learning/AUTOMATIC_WORKFLOW.md','docs/BLENDER_MODELING_PLAN.md','config/blender_workflow_control.json']],'note':'config records current dispatch only; no edit or future execution authorization implied'})
md('reports/SPEC.md','''# B51 / P32 支承合并修正规格

B_WEAPONS负责具体截面方案。P32合同SHA 544e0e04e79c10a67c2013f033e5c7b532350a79bc49fcdff17f507987540b75；设计与全部25项绑定见data/inputs.json。v09已确认；B38是真实失败候选，不是已验收模型。技术参考为B34、A1819、B49/C2146，视觉退回为A2135/C2136。

单位米；+Y舰首、−Y舰尾；主炮中立向−Y；世界Z偏航±25°、原局部负X俯仰0..20°。本轮交可审核文档、二维规划图和精确参数差分；模型、Blender、新实际几何/生产数值、模型渲染、导出均0。used2/reserved1，剩余一次尚未释放。

识别点：九光学件的粗厚炮身、红色同心套层与内凹保持；下方采用低宽圆形分层座、厚根双侧斜臂、原侧轴帽，固定座依舰面退坡。不能抬炮、建高台、加隐形腿或把后侧空气补成实体；不能靠提亮材料/灯光/曝光/隐藏证明成功。具体环底降低占据一部分旧空气，保留开口的意图与尚未实测范围必须交A明看，不表述为旧空气体积原封不动。

25原拥有对象仍25，22网格仍22，改5网格（固定座、基础、框架、双支臂）；另外17网格、3根完全保留。三原挂点与1913非目标、材料、相机、灯光、世界、集合/可见性、几何/变换/约束均保护。九件中立世界安装、最高Z182.5及物理轴位原样保留。无新ID/资产/外部资源；工程不接Godot，既有母场景由获派装配B唯一写入，本任务无装配写权。

固定源模型、源几何、设计图/文档、实际预览和C检查绑定SHA见data/inputs.json；全量原实际清单为B38 scene_manifest，不复制成新实际清单。候选尚不存在。程序硬指标与视觉验收分开，最终外观和用户验收均待后续。''')
rows=[]
for c in changes:
 rows.append('| `'+c['id']+'` / `'+c['field']+'` | `'+json.dumps(c['before'],ensure_ascii=False)+'` | `'+json.dumps(c['after'],ensure_ascii=False)+'` | '+c['effect']+' |')
md('reports/PROPOSAL.md','''# B51：低环座、厚根双支臂的一次合并修正提案

**只交方案，未建模；由P收件、C核技术一致性、A审效果与最后一次模型额度。** B实际重看v09概念和B50原灯main_side、low_aft、context：同意V1薄悬盘与亮三角楔台主导的退回；V2环底/内侧暗部只是不易辨认，不编造断裂；G0既有26单体/四参考限定通过，不以不存在的单体自交为返工理由。既有照片足够规划，本轮不要求补图。

## 单一改变与精确差分

令S(x,y)为B38所绑定原船壳/脊线全源中该XY最高有效表面，不是下图示意平面，也不是新壳。固定座底仍S+.008，顶改为 `max(S+.5,min(四个新平面))`。四平面各减6.5m，足印不变。基础环水平顶保持83，底改为 `max(74,S+.5)`；环仍原64边、r14..36，外轮廓投影及轴线不变。这样将座内的一部分高度转给真实环壁；后侧未落座扇区仍保留开放空气，不建立裙板/隐形脚。

| 稳定ID / B34字段 | 冻结改前 | 唯一拟改后 | 效果 |
|---|---|---|---|
'''+ '\n'.join(rows)+'''

以上是精确构形指令，不是实际几何已通过。原64边环方位必须从原轴承保留，圆座和横梁做一个无重叠边界的闭合实体，不能简单叠放两个闭合网格。原框架Z84.5..87.5不加高；圆座+横梁的128m原宽收为120m，中心圆直径70m，横梁Y宽20m；支臂仍位于X±48..60，炮身空间不被横向填满。框架名义中心圆仍薄，但不再由长椭圆盘独自主导；基础环增加的体积和支臂厚根共同表达座体。

## 不动字段与接口

固定座footprint八点、bottom_gap=.008、floor_upper_minimum=.5、seat厚度上限22.142不动。基础r14..36、顶83；bearing全部截面、铜嵌件r33..35/Z84..84.5、64边相位/材料不动。支臂X[-60,-48]/[48,60]、足底Y[-799,-779]/Z87.5、每侧240m²目标不动。原轴、轴帽、trim六网格原始几何与世界安装不动；三根实际矩阵不变，不能把B34平台理想Z62.76020561561935重新写入实际Z62.76020431518555。

九光学件逐ID见data/proposed_changes.json，B24→B38共同(0,−8,0)不再叠加；shaft/trim既有(0,−16,−14)亦不再重复执行。光学件材质和父子关系不变。十接头许可、参考、signed-X薄层全部原样，yoke/trim只用原两条yaw-only派生框架。**支臂变形不获新的穿透豁免**；shaft/yoke在signedX48..60、trim/yoke在59.5..60内仍须交集落于原实际参考和双方实体，不能以包围盒或表示差替代Mask。

## 真实体积、连接和空气

负载路径表达为：源壳上的贴合固定座→基础环局部底面→原Ti/Cu轴承顶面→圆座与横梁一体框架→两片宽根斜臂→原耳轴和轴帽。固定座与环都属于原固定层，框架及支臂随yaw，耳轴/炮体按原pitch，各父子矩阵不改。

原环底80.5降到74，**明确占用原环下部最多6.5m高度的一部分空气**，并将旧座实体削低；这是待A审核的体积分配，绝非声称旧空隙逐点保留。后部仍有 `74 - max(S+.5,min(新四面)) > 0` 的开放区，内孔r<14保持，后方不加围板。固定座顶与基础底逐XY比较：顶≤底；只有两者相等的真实区域计接触，严格小于者记空气。这只是定义关系，不是全域实算。接触比例仍要求≥55%，不能沿用旧59.615029%；完整开口、最小间隙、无接触区位置和环壁截面厚度必须未来披露。若A认为部分旧空气占据也违反保留意图，则本唯一提案退回P，不擅自收缩许可；不先消耗模型额度。

原基础→bearing接触、Ti/Cu槽全部保持；新框架中心完整r35多边形预期增加原被椭圆截去的轴承覆盖，但旧3094.711280m²不沿用，也不能把名义圆面积当实证。240m²两脚目标和1%面积容差不放宽。固定栈最高Z83不变，座/基础各自最大实体厚、合计实体厚、开口竖向高度分别重算，空气不计实体厚。

## 同尺规划图与现阶段风险

renders/preview/side_plan与low_aft_plan各含B38失败候选轮廓和B51拟方案；两栏同尺3px/m、20m尺标、同投影，同一炮体/轴帽/舰面参考。图是二维规划线图，不是Blender渲染、可见性证据、完整实体或运动可行性验证。全部炮体和所有支承对象均标入；舰面仅局部原参考，不裁枪以夸大座体。低尾用25°方位/12°仰视关系投影，非B50相机原图；后续实图必须复用B50原相机参数作比较。

图中的新座/基础沿原B34中央参考平面作稀疏线示，侧翼实际S变化尚未展开；不能凭示意宣称全域接触。紫色旧九件轮廓来自冻结B38的逐件二维投影；红色原光学套层不改变。新支臂示意是准确声明YZ多边形的两侧投影；轴中心仍(0,−752,116)，yaw仍(0,−789,84.5)。两轴水平偏置37m不能改，因此“短厚”只指消除细腰、增大根部体积关系，不能承诺轴距缩短。

A1819只给frame有限例外Y≥−828.632923505/Z84.5..87.5，基础和固定座不能借用。新frame的完整旋转包络必须重核；图不画成功的扫掠。5个改动网格的中立/动态交集、接头Mask、全源落座、入口与连续项均未算。E1未知继续保留，不靠离散姿态改写为连续通过；若新下环实际入壳/新支臂产生许可外相交，必须回报确切ID、姿态、截面与证据，不能动九光学件/轴/壳或增加许可补救。

## 与既有证据的关系

B49/C2146的单体结果继续作为B38历史证据；5个改件的结论不能移植，17个不变网格和4参考只有完整坐标/拓扑/矩阵哈希仍同且上下文适用时才可引用中立单体结果。跨对象检查对涉及5改件的全部配对重做；未改物也可能与新件发生新关系。B42仅可复用local Euler动作方法，B43仅可复用全源/面积/外部检查方法及固定原源；新117姿态、接触面积、全源空隙、包含/连续都须相应重验。旧十许可和四参考没有因改件而废止或扩大。E0环境身份也须核版本与二进制仍同，不能据此跳过E1。
''')
md('reports/PLAN.md','''# B51 / P32 方案和后续唯一构建计划

当前：方案编制完成待P/C/A。输入/合同/作者/精确截面见SPEC、PROPOSAL和data/proposed_changes；source为未验收B38，上一正式检查点不变。当前写域仅B51，本轮不改共享配置、登记索引、模型或current。

1. P核固定包与范围→C静态独立核查新定义与旧许可/保护是否一致→A实际看二维图并决定形态、部分旧空气的体积重分配及是否释放correction3。此时不得运行Blender、实际几何预计算或变相试模。本任务不是再次征用户对既有设计许可。
2. 仅在未来P绑定最终批准方案SHA与具体argv/输入/预算后，由B_WEAPONS一次创建新批次候选，B38输入只读；沿用Blender5.2.1LTS/原CPU Cycles/Apple M4 16GiB经核环境，不升级。模型构建由B，C只读，装配仍指定B唯一写入。
3. 唯一方法：从原源投影分区建立固定座的分段线性高度边界；在旧47域基础上重新求所有max/min交线与源三角分区，保留原足印，不用近似单平面。基础环底也按全源与Z74分区。共享边用同一符号交点/索引管理，侧壁封合，定向一致，不靠焊接阈值吞掉薄片。原轴承/铜槽/六轴件直接保留；frame按原64边圆与矩形的二维精确边界并集拉伸，去内部重合面；双臂按声明九点剖面各拉伸12m、重建旧ID。保留材质槽与原稳定ID/父级/矩阵，幂等替换5数据块，不叠加变换。该方法只是计划，当前未写/运行构建内核。
4. 构建后先中立完整性与所有受保护对象哈希，再保存→重开→实际提取，禁止把理想参数冒充实际。通过后才按localEuler采真实117姿态并恢复原中立全快照；外部/内部、全域源、接触、许可/铜槽/包含及连续项按登记监督分步进行。碰到首次实际失败保留候选与日志，耗用最后一次后不自动重跑建模，不因常规默认三修规则重置剩余预算。P/C/A核证据后决定后续，B无权自行额外一次。
5. 原灯可比main_side/low_aft/context先核整体轮廓，再按接口/前后/极值需要补视角；原材料、世界、曝光、灯光、分辨率口径一致，完整炮体与座体入镜。B自查，C独立重开与看图，A判断设计，任何数值通过不替代外观。

预计资源（规划值非测量）：一次构建含保存重开≤300s、峰值RSS≤3GiB；22拥有网格总三角预算≤12000、全场≤110000（若实际分区超预算停止，不删检验或修改保护）。原B38为6168/99657，仅作规模参照。真实姿态/跨对象/连续验证另由P登记独立限额，不能塞进300s构建宣称全部完成。三张原灯预览目标≤120s/RSS≤3GiB，沿用原采样20与B50可比设置；都是待登记预算，当前额度0。

恢复：读AGENTS、经验、此SPEC/PLAN/state和源清单；核固定包SHA与P正式派工。没有新建模授权则停在方案；不把失败B38提升检查点，不导出、不装配、不进Godot。

## B自检 / C独立复验矩阵

| 要求 | B未来检查 | C独立依据 / 判据 |
|---|---|---|
| 五改件/17不变件/3根/1913保护 | 实际重开前后原始/求值几何、矩阵/父级/材质/集合/呈现逐字段 | 自取实际场景、对固定源，不只重跑B自检；根和17件同一性、1913零非预期变化 |
| 轴动作/挂点 | 原三挂点与根精确保持；localEuler真实117姿态恢复 | 独立动作/保护复核；采样不称连续 |
| 5新件完整实体 | 原索引闭合定向、顶点link、正体积、自交全对及退化重复 | C自有中立谓词重新检查实际5件，17件引用须核同一性；不得重用旧5件通过 |
| 原十Mask及铜槽 | 所有跨对象表面交集、双向包含、实际参考和薄层逐区域分类 | 独立实际实体检查；未分类即unknown，不使用1e-4作为接触膨胀；铜钛真实互补 |
| 全源与空气 | 整个足印/环底域及内部断点，S最高源、gap、接触/悬臂分布 | 非闭合壳按原全源法；座底目标+.008、座厚≤22.142、环不穿壳、后区开放；真实接触≥55% |
| 接口与厚度 | 上下端和每脚240m²；原1%面积容差；分别披露新frame覆盖/固定栈/空气 | 不引用旧73面积或59.615%；真实几何上的连续连通与接触，不新增应力认证 |
| 外部/入口/运动 | 所有受影响内外配对，117实际姿态加待就绪连续证据；A1819专属frame界 | 原壳/邻件/入口无新影响；极值/表示误差独立；E1仍unknown不得混签 |
| V1/V2/V3 | 原灯完整侧/低尾/上下连接与context，看厚根环座和开放区 | C实看并对v09、A2135；A效果判断。暗处不明就unknown，不因程序通过放行 |
| 最终交付 | 重新打开、依赖和目标导出读取、全部记录 | 仅后续授权阶段执行；本轮无导出/引擎结论 |
''')
write('data/scene_manifest.json',{'status':'proposal_manifest_not_new_scene','actual_manifest_input':'outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/scene_manifest.json','actual_manifest_sha256':'da7ddf54c108601b9a30eaf2664846253203ba5b1e1493a6db661e36a36cf750','modified_ids':[c['id'] for c in changes],'new_ids':[],'deleted_ids':[],'assembly_writer':'P-assigned B_ASSEMBLY only; B51 has no assembly authorization','protected':'17 other meshes, original 3 roots and 3 mount anchors, all 1913 non-target objects and presentation','interfaces':'reports/PROPOSAL.md; existing internal_joint_scope.json unchanged'})
write('data/state.json',{'assignment':d['assignment'],'role':'B_WEAPONS','stage':'proposal_only_pending_P_C_A','candidate':None,'source_candidate':'B38 unaccepted; no new model','last_accepted_checkpoint':'unchanged; no promotion','SPEC':'reports/SPEC.md','PLAN':'reports/PLAN.md','manifest':'data/scene_manifest.json','attempts':{'model_this_task':0,'Blender':0,'actual_geometry_validation':0,'model_render':0,'correction_used':2,'remaining_reserved_not_authorized':1},'programmatic_status':'document and SHA audit pending; no actual geometry result','visual_status':'B38 V1 remains failed; B51 2D proposal only','user_acceptance':'not requested anew; existing design authorization inherited, correction3 not released','unknown':['cross-object Mask','copper slot','containment','continuous E1','entry','revised shape visual success'],'next':'freeze packet to P, C consistency review and A design/budget decision'})
print('B51 documents and exact proposal fields authored. No Blender or candidate geometry.')
