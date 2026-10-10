from pathlib import Path
import json,hashlib,sys
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
load=lambda p:json.loads((RUN/p).read_text());write=lambda p,s:(RUN/p).write_text(s,encoding='utf-8');js=lambda p,d:write(p,json.dumps(d,ensure_ascii=False,indent=2)+'\n');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
P=load('data/proposed_parameters.json');C=load('data/full_context_preflight.json');S=load('data/seat_exact_domains.json');I=load('data/interface_preflight.json');Q=load('data/continuous_stern_boundary_proof.json');F=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json').read_text());M=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/data/scene_manifest_correction1.json').read_text())['objects']
# Labels only were clarified: prove all chosen geometry/numerical pose values unchanged.
old=load('data/parameters_before_area_label_correction.json');renames={'bearing_frame_titanium':'bearing_top_titanium_gross_area','inlay_frame_bronze':'bronze_top_gross_area','bearing_frame_total':'bearing_top_total_gross_area'}
for a,b in renames.items():old['interfaces'][b]=old['interfaces'].pop(a)
assert old==P,'Layout must not change during documentation correction'
objects={n:{'source_parent':d['parent'],'source_matrix':d['matrix'],'source_collections':d['collections'],'proposal':'body common delta only' if n in P['body_ids'] else 'root transform proposal' if n.endswith(('.platform','.yaw','.pitch')) else 'support definition or bounded joint transform','existing':n in F['current']} for n,d in M.items()}
js('data/scene_manifest.json',{'status':'numeric mapping only; no scene created or changed','objects':objects,'owned_count':len(objects),'protected_non_target_ids':[n for n in F['current'] if n not in objects],'protected_count':1913,'source_mount_matrices':{n:F['current'][n]['matrix'] for n in ['laser.mount','weapon.0.mount','weapon.1.mount']},'entry_actual_bounds_in_full_context':{n:d.get('bounds') for n,d in F['current'].items() if n.startswith('ext.entry.')},'new_ids':[],'removed_ids':[],'historically_absent_not_recreated':['B15.laser.support.'+s+'.'+str(k) for s in ['fore_web','aft_web'] for k in [-1,1]],'expected_objects_if_later_authorized':1938,'numerical_boundary_triangle_count':sum(C['proposed_surface_counts'].values()),'proposed_future_budget_pending_P_freeze':{'owned_triangles_max':8000,'scene_triangles_max':110000,'objects_max':1938},'budget_note':'5980 analytical boundary triangles now; future actual triangulation/closedness needs verification; no engine/interactive performance measured','materials':'retain original existing named ceramic/titanium/bronze/optical shaders; no added material or light','original22_restored':'read-only collision/source context only; not an assembly payload','parameters_sha256':sha(RUN/'data/proposed_parameters.json'),'geometry_unchanged_during_area_label_correction':True})
write('reports/PROPOSAL.md','''# P15/B34：低侧唯一数值方案与连续上托架外伸问题

**当前交付是具体方案与量化范围矛盾，不是模型放行。** 九炮体高度与固定座同基准厚度满足A1723比较界，完整原源、外部运动证据较前轮改善；但上方旋转托架在±25°会越出真实舰尾源边3.632923505m。P15没有给予该上托架豁免，P已明确交C核查后向A作范围判断。B保持这一套参数，不平移/改尺寸再试，不因空中不碰撞自行放行，也不推断全局不可行。本轮没有Blender执行、新模型、渲染新模型或模型尝试消耗。

## 固定输入与角色

B_WEAPONS执行P15_LOW_MAIN_MOUNT_PROPOSAL；20项A/P/固定B24/B31/v06/v09输入SHA在data/inputs.json。完整场景来自冻结B31实际Blender5.2.1提取的1938对象与22恢复对象。B24失败候选和B31失败数值包只读。P派工/登记，C独立核检查覆盖，A决定外伸的设计范围；没有替代A/C验收。

## 唯一布局

九件实际光学体相对B24共同平移(0,-8,0)m，完整形体/材质及相互关系不变，中性向−Y。platform=(0,-789,实际源高+.008)，yaw=(0,-789,84.5)，保持世界Z偏航±25°；pitch=(0,-752,116)，独立X俯仰0–20°，无额外滚转。原laser.mount、weapon.0.mount、weapon.1.mount世界矩阵不动。原壳/入口/脊线及1913非目标不改。

固定座X±66、Y−824..−752，132×72m纵向切角足印，9216m²。下表面是每个实际最高源三角+.008m，上表面为max(原源+.5, min(80.5水平平台、45.157°纵向尾过渡、两侧切角平面))，47个解析域，少量宽整表面组织，不做径向扇锥或装饰罩。完整系数/源ID/剖面在proposed_parameters及seat_exact_domains。

foundation为64段r14..36、Z80.5..83的**完整真实环形实体**，其中前侧2056.840134m²与座体直接接触，为全环3450.203340m²的59.61504%；后侧40.38496%是实体环的真实悬臂，不是假称全域落地，也没有隐藏细腿。其整个XY圈投影都在真实原源内，最远Y=-825；最低离源1.287619m。环与下座之间开口保留，接触外侧部分的间隙最高27.750743m，极尾缘原源到foundation底约34.207970m；不能把这种空气间隙隐藏或叫作已承力接触。几何连续环与接触面积不构成真实应力认证。

bearing r14..35 / Z83..84.5；铜圈r33..35 / Z84..84.5，钛体做对应L形真实槽。顶部铜/钛互补，外壁在Z84分开，仅槽底Z84和实际64边形r33内壁是预定隐蔽配合面。frame为64段128×64椭圆，Z84.5..87.5。双支臂厚12m，X[-60,-48]/[48,60]，根部Y−799..−779，每侧实际240m²落在frame内；完整短厚YZ截面见参数。耳轴/帽/侧饰相对B24共同(0,-16,-14)m。没有新增或删除ID，仍3根+9炮体+13支承，共25owned，预期场景1938对象；四个旧B15web在源中已不存在，不重建。

## 同域高度比较，不隐藏其他固定实体

B独立用全部真实顶点核九体最高Z182.5m（dorsal_cap），新方案仍182.5。B24实际座体2026上/2026下三角逐域叠合，公共投影6210.366371m²，最大垂直实体厚22.141567230m；B34按同一fitted_plinth垂直域定义为21.123792760m，小于22.142界。不是只比少数采样柱。

另把现有foundation合并为连续固定实体栈明示：B24最大24.141567230m，B34为23.623792760m。二者都高于plinth单件数值，而B34仍较低。22.142比较界源自原plinth；不暗中混用“含环栈”与“座体单件”口径，也不把座体延长藏进新ID。详细同域数据见combined_fixed_basis.json。

## 实际承力交集与铜/钛分层

foundation→bearing的接触毛环是3227.508397m²。由于frame短半轴32小于bearing半径35，bearing→frame不能宣称全环接触：13个偏航姿态真实64边形交集中，总直接接触约3094.70m²，中性3094.712093，其中钛2776.042349＋铜318.669745；其余约132.796303m²是露出的环顶。铜→钛槽底426.570595m²。初稿把毛环公式命名为frame接触面积，原参数保留，log18/19只纠正字段含义并明确实际交集，几何完全不变。未来1%检查必须分别对每姿态明确真实交集、铜/钛分量与合计，不降低阈值或使用3227.5替代实际接触。

真实承力链是最高原源→固定座→前侧宽面→完整环形foundation→bearing/铜互补层→frame→两侧厚支臂→耳轴→原炮体。实际耳轴中心线与optical_hull交X±38.923077，轴端X±33；rear_collar交于X±35/±41。有限连接区域已在interface_preflight中按具体ID、X范围及Y/Z圆柱范围定义；**中心线结果不是完整轴孔/接头表面与体积验收**。本套已出现上托架范围矛盾，未据此继续建模；若A另行允许该范围，C仍须核对所有内部接头全域接触/包含和实际模型闭合、自交、正体积，不能把外部不碰撞视作内部全过。

## 全邻件、连续动作与包含证据

完整上下文涵盖1857外部网格、96573实际三角，原入口ext.entry.*、脊线与22恢复件均在其中，无ROI遗漏。117个真实炮体姿态及13组支承yaw组成1174项，83687候选三角对，未报外部表面相交。

另作作者连续区间充分证书：5°yaw×2.5°pitch区间中，以每个真实三角顶点的角点位置凸包，加R·角宽²/8插值误差球包含完整轨迹；对全部实际外部三角采用分离轴支撑极值。810件/区间、58809候选对全部可分离，最大误差球0.190370m，没有未定项。这是覆盖整个参数区间的保守数学边界，不把117采样冒称连续；只适用本次数值边界和冻结场景，不能自动转成未来float32模型通过。

同一yaw坐标系中，炮体/支臂X至少3m且俯仰不改变X；每个炮体实际顶点的全俯仰解析Z极值最低88.5，frame顶87.5，间隙1m；frame底84.5对固定座最高80.5为4m。闭合实体与内部有限接头仍另核。

双向中性包含筛查遍历全部对象，互相AABB内3142点用三条通用射线分类，0包含、0分歧。唯一相关hull.upper按原索引非闭合；只作精确坐标身份归并后仍有533条非双邻边，**没有修改原壳来补成闭合，也不声称原壳封闭体证明**。补以完整实际源域的“最高源面以下占据”保守排除：中性全三角/边裁剪最低源间隙约.00799653m；移动部件整区间半空间证书除frame外均分离。frame的20个初始保守外推未定项保留，并用连续全XY包络与实际源域裁剪解决，整个运动frame底到最高源至少3.598692m。外推仅用于足够条件不等式，绝未用外推平面生成原源。光学炮口超出舰体投影的部分未伪造下面的甲板。

## 真实连续上托架外伸：必须交A的范围问题

连续全域frame始终|X|≤64，实际原源完全覆盖|X|≤64、Y[-825,-749.3670765]矩形；其南侧直到frame最小Y没有任何正面积源三角投影，所以相关真实舰尾源边就是Y=-825。所有64框架顶点的三角函数端点/驻点给出全扫角最小Y=-828.632923505；三角内部是顶点凸组合，不能更低。

最大越界3.632923505m，发生yaw+25°顶点40和yaw−25°顶点56，XY=(∓31.452048812,-828.632923505)，同垂边Z84.5..87.5；实际最近源边Z46.292030，frame底在它上方38.207970m。**这是上方旋转托架真实投影越界，不是碰撞误报。** 固定座/基础环不越界，不自动构成上托架豁免。

若禁止这一上托架外伸，保持当前椭圆和±25°动作，至少需对该旋转框架参考作+Y3.632923505m位移才可能消除此项。该值只是当前结构下必要改变量，不是其它约束都通过的充分方案；未应用，不能推断全局最小修改或所有布局不可能。P明确固定包后交C，再带结论交A。B不自行搜索第二套。

## 交付边界

三张最终2400×1090三栏同尺图已逐张打开查看，并显示±25°品红边界。B/P认为较B31紧凑、未再抬炮，但未给予模型或视觉接受；尾侧开口/悬臂保留待审。当前仅5980解析边界三角用于数学/二维图，不是可导入模型。建议未来预算owned≤8000三角、scene≤110000、1938对象需由P冻结且实际验证，本批未测交互/渲染/游戏性能。

本任务模型预算0，P02已用1仍余2。服务capacity中断按P通知记作环境事件，不算模型失败。无current/checkpoint/装配/双炮/导出/Godot工作；输入B24/B31保持冻结。下一步为P/C/A范围与覆盖核查，任何模型均需另发correction2合同。
''')
write('reports/VISUAL_REVIEW.md','''# B34最终三向数值图实际查看

B已经逐张打开log16最终side/front/low_aft_comparison.png；2400×1090完整画布，三栏都用2.36px/m。左是B24实际模型，中央是B31固定失败参数，右是B34唯一参数。只绘真实源局部，不是完整舰体渲染；九炮体、固定/旋转支承没有裁掉。

侧：新炮体最高位置和B24相同，厚支承降低、环分界变宽。座体顺舰面纵向组织，没有B31的大高台；后侧环下真实开口明显。品红垂线标实际Y=-825，虚线轮廓标±25°上托架；越界没有藏在图外。

前：新宽环与短厚双支臂形成更紧凑的下部关系；固定座前向投影仍有体量，不能凭厚度上界通过就宣称效果接受。比较界只是B24失败输入，而不是最终设计。

低尾：宽环和非径向的座体表面组织可辨，真实悬臂/开口保留。品红两条轮廓完整显示极限yaw上托架投影，说明上托架的范围问题独立于座脚源覆盖。

所有图为半透明二维投影/真剖关系，不冒称原灯真实外观。原九体真实完整形状、侧层剖面虚线与局部源灰线均已标明；未来若另行建模仍须原灯同机位七图实看。P已实看此方向并等待固定包/C/A，B不授予模型或最终视觉通过。
''')
write('reports/CHECK_PLAN.md','''# C覆盖检查与未来实际模型验证边界

当前P15选择“量化范围矛盾”交回，未允许建模。C先独立核输入/唯一参数、连续误差球证书、实际源域和上托架3.632923505m外伸，核部分真实承力/逐姿态铜钛交集和包含证明范围，再交P→A。不要仅复述或重跑作者断言当独立通过。

若A/P之后另发模型合同，必须基于被接受的参数与设计SHA：
1.保护1913非目标、三原挂点、全相机灯环境、材质、集合父子及九炮体局部网格/修改器/相互关系；只允许九体共同刚移。22恢复件由唯一装配B处理，不在此偷偷加入。25owned映射见manifest，四旧web不存在，无新ID。
2.真实float32座体重开后按全部实际最高源域裁剪、包含和边界极值核0缺域、无穿透、原承力间隙≤.02m；同域比较九体maxZ和plinth厚度上限，另外披露完整固定栈。47解析域不是实际网格已闭合的证据。独立核流形、定向正体积、退化、全自交和非目标差异。
3.用真实网格确认59.615%前侧接触、完整悬臂环闭合与承力链。各层毛面与直接接触面积分开；frame顶层钛/铜交集每个姿态分别按1%，不要把3227.5毛环当3094.7实际直接接触。真槽外露重面0，只允许声明内壁/槽底配合区域。
4.内部有限耳轴、帽、侧饰、光学壳与rear_collar须做全区域表面/双向实体包含。作者只提供实际中心线、X/高度分离和明确有限接触体积，不是完整接头通过；任何超出这些有限区域的意外包容/重面必须拒绝。完整实际体的连续运动要重新绑定候选SHA，不把本参数证明直接盖到新float32对象上。
5.完整1913非目标+22原件/入口/脊线都纳入，不能ROI截断或整体豁免；源hull.upper是开拓扑，不可为验收改原壳，需采用明示源域/占据排除而不伪称封闭体射线证明。模型真实网格与数值证书不同处要重新核，未定项不得说通过。
6.原灯/材质/世界、同机位七图front/side/rear/extreme/context/low_aft/interface全部渲染并由B/C分别实际看：没有细颈或径向喇叭锥、座体低稳、不用灯或裁剪遮掉开口/越界。之后才考虑阶段检查点；本任务不接管用户最终审阅、全舰装配、导出或Godot。

可复用的数据和脚本留在本批；复算应在新批候选中复制并绑定输入，不往已冻结包覆盖写。运行新验证仍须journal；额外Blender操作须P先登记。本批没有模型保存/性能测量或可用游戏资产结论。
''')
write('reports/HANDOFF.md','''# B34/P15固定交接摘要

角色B_WEAPONS；唯一布局已完成数值/完整三向图与量化矛盾。本轮模型操作0、模型预算0，P02用1余2不变。完整说明见PROPOSAL.md，证据索引在data/fixed_handoff.json。

通过比较界的数值：九体中性maxZ182.5；同对象同域plinth最大厚21.123792760<22.142（实际B24为22.141567230）；固定座与foundation足印全部实际源覆盖。部分前侧承力59.615%，后侧真悬臂明确披露，内部完整接头尚需独立审查。全外部表面连续区间充分证书没有未定项；原壳开拓扑的包含限制与补充源域排除单列，不能说实际模型通过。

必须交A的事实：上方旋转托架在yaw±25°实际越出Y=-825源边3.632923505m，Z84.5..87.5。下方足印0越界不自动豁免它。P已明确不放行建模，固定包先交C核查，再由P带C结论交A。未变布局、未搜索第二套，不宣称全局不可行。

最终三栏图已纠正标注并加入极限边界，B逐张看过。所有输入B24/B31只读保留。服务capacity中断按P通知记环境事件cc3f8f2529fb，非建模失败。无运行进程、无重渲染槽占用、无checkpoint/current/装配/导出/游戏改动。P串行合并registry_update并索引；下一模型需独立correction2合同。
''')
state=load('data/state.json');state.update(status='single_low_layout_fixed_with_quantified_upper_frame_boundary_issue',program='height/source/interface and whole-interval external surface evidence complete; open-source containment limits explicit; full internal joint verification remains a future gate',visual='B viewed final3 complete diagrams; P observed compact improvement; no final effect acceptance',next='P fixed packet -> C independent coverage -> P with C result to A for upper-frame overhang boundary; no model or second layout',running_processes=[],model_created=False,layout_variants_tested=1,actual_boundary_issue={'upper_frame_max_overhang_m':3.63292350451286,'yaw_degrees':[-25,25],'part':'B21.laser.support.yaw_bridge','fixed_seat_and_foundation_source_missing':0},candidate='none',comparison_bounds={'neutral_nine_maxZ':182.5,'plinth_max_thickness':21.12379276045118},service_event='P-reported capacity issue logged, no budget change')
js('data/state.json',state)
js('data/registry_update.json',{'run_id':RUN.name,'title':'P15主炮低侧唯一数值布局与3.632924m连续上托架外伸问题','status':'fixed_numeric_proposal_A_scope_C_review_pending','source_run':'2026-10-08_0357_main_mount_numeric_proposal_v31','main_artifacts':['reports/HANDOFF.md','reports/PROPOSAL.md','reports/VISUAL_REVIEW.md','reports/CHECK_PLAN.md','data/fixed_handoff.json','renders/preview/side_comparison.png','renders/preview/front_comparison.png','renders/preview/low_aft_comparison.png'],'tags':['mantis_lux','B_WEAPONS','P15','numeric_proposal','design_scope_pending'],'note':'P serial registration only; zero model attempts, P02used1 remaining2; no automatic overhang exemption or modeling release'})
for name in ['SPEC.md','PLAN.md']:
 with (RUN/'reports'/name).open('a',encoding='utf-8') as f:f.write('\n## Current outcome\nOne chosen layout completed. Nine-body/seat comparison bounds pass mathematically; complete actual source/interface/continuous external-surface and containment-risk evidence available. Upper rotating frame overhang3.632923505m is a quantified unapproved design-boundary issue. See PROPOSAL/HANDOFF/CHECK_PLAN. No model or further layout search; P->C->A next.\n')
print('Reports/state/manifest complete; geometry identical after label clarification; no model action.')
