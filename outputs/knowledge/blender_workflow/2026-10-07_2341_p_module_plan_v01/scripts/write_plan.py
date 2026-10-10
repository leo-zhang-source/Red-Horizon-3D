from pathlib import Path
import json,hashlib,datetime,zoneinfo,collections
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN=Path(__file__).resolve().parents[1]
rel=lambda p:str(p.relative_to(ROOT))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(name,d):(RUN/'data'/name).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def md(name,s):(RUN/'reports'/name).write_text(s.strip()+'\n')
v14=ROOT/'outputs/art/assets/mantis_lux/2026-10-07_2319_b_design_blockout_v14'
source=ROOT/'outputs/knowledge/blender_workflow/2026-10-07_2255_designer_modeler_roles_v06'
inputs=json.loads((source/'data/design_inputs.json').read_text())
inputs['design_brief']={'path':rel(source/'reports/B_DESIGN_BRIEF.md'),'sha256':sha(source/'reports/B_DESIGN_BRIEF.md')}
refs=[inputs['baseline'],inputs['design_brief']]+inputs['design_references']
for x in refs:
 assert sha(ROOT/x['path'])==x['sha256'],x['path']
inputs['candidate_inventory']=[{'path':rel(p),'sha256':sha(p),'status':'candidate_not_accepted'} for p in sorted((v14/'workfiles').glob('*.blend'))]
inputs['v14_evidence']=[{'path':rel(p),'sha256':sha(p)} for p in sorted((v14/'data').glob('*.json'))]
inputs['concepts_actually_viewed_by_P']=[x['path'] for x in inputs['design_references'] if x['path'].endswith('.png')]
inputs['candidate_views_actually_viewed_by_P']=[rel(v14/'renders/preview/candidate_r2'/f'{s}.png') for s in ['hero','propulsion','core_low']]
js('inputs.json',inputs)
m=json.loads((v14/'data/scene_manifest.json').read_text())
groups={'B_SURFACE':[], 'B_WEAPONS':[], 'B_CORE':[]}
for o in m['new']:
 k='B_CORE' if o['id'].startswith('B14.core.') else 'B_WEAPONS' if o['id'].startswith(('B14.laser.','B14.turret0.','B14.turret1.')) else 'B_SURFACE'
 groups[k].append(o)
unknown=[x for x in m['remove'] if x.startswith(('ext.rcs.','ext.repair_skin.'))]
removals={k:[] for k in groups}
for x in m['remove']:
 if x in unknown:continue
 k='B_WEAPONS' if x.startswith(('laser.','weapon.0.','weapon.1.','ext.laser.','ext.weapon.')) else 'B_CORE' if x.startswith(('dorsal_core.','ext.dorsal.')) else 'B_SURFACE'
 removals[k].append(x)
js('module_ownership.json',{'contract':'P01-r1','source_manifest':{'path':rel(v14/'data/scene_manifest.json'),'sha256':sha(v14/'data/scene_manifest.json')},'candidate_objects':groups,'authorized_legacy_replacement_candidates':removals,'hold_restore_until_A_decision':unknown,'protected_ids':m['protected']+unknown,'status':'candidate inventory only; C verifies actual scene; no acceptance inferred'})
p=json.loads((v14/'data/probe.json').read_text())
anchors={k:v for k,v in p['objects'].items() if k in ['laser.mount','weapon.0.mount','weapon.1.mount','dorsal_core.base','dorsal_core.center','hull.upper','hull.lower'] or k.startswith('ext.entry.')}
js('interfaces.json',{'contract':'P01-r1','units':'meters','axes':'+Y bow, -Y stern, +Z up','source_probe':{'path':rel(v14/'data/probe.json'),'sha256':sha(v14/'data/probe.json')},'anchors':anchors,'anchor_matrix_tolerance_m':0.00001,'hull_dimensions_m':[2610,1800],'required_mount_contact_max_gap_m':0.02,'new_solid_meshes':'manifold; open optical surfaces require explicit functional classification and no visible defect','pending_measured_interfaces':['each module evaluated world AABB and oriented contact footprint','weapons swept volume and support-shell contacts','core perimeter and emission-band height versus adjacent armor','propulsion aperture and full outward clearance','surface seams to core and weapon footprint'],'pending_interfaces_gate':'Final cross-module fit requires B publication and P/C review; independent construction on fixed source anchors may proceed after A confirmation','budget_source':rel(ROOT/'outputs/art/assets/mantis_lux/2026-10-06_2021_orientation_fix_v06/reports/SPEC.md'),'total_budget':{'objects_max':3600,'evaluated_triangles_max':400000}})
js('state.json',{'schema_version':1,'run_id':RUN.name,'role':'P','thread_id':'01a11a3c-0039-74d2-bbd6-3ea560c215ce','project_stage_ref':'config/blender_workflow_control.json','method_stage':'M1-M2 planning only','status':'awaiting_fixed_B_handoff_and_A_plan_confirmation','spec_path':'reports/SPEC.md','plan_path':'reports/PLAN.md','manifest_path':'data/module_ownership.json','candidate':None,'accepted_checkpoint':inputs['baseline'],'attempt_count':0,'repair_limit':3,'validation':{'input_hashes':'verified','P_concept_visual_read':'done','B_selfcheck':'partial v14 evidence; not accepted','C_module':'pending','C_assembly':'pending','A_plan_confirmation':'pending','user_blockout_review':'pending'},'known_issues':['v14 state lags latest candidate; fixed handoff pending','v14 r2 exhaust rays blocked','v14 r2 base contact ranges require detailed C inspection','20 RCS and 2 repair_skin deletions need A scope decision; protect meanwhile'],'next_action':'send concrete plan to A; only after A fidelity and role registration confirmation dispatch multiple B chats'})
js('coordination.json',{'contract':'P01-r1','A':'01a1149d-1e3e-70b0-958c-31c56f941ff9','P':'01a11a3c-0039-74d2-bbd6-3ea560c215ce','C':'01a119ef-aef0-74e0-8cdd-26096f530faa','mother_scene_writer':'01a11a29-9f49-7192-bd0a-cb0fe370a73c','B_SURFACE':{'thread_id':'01a11a29-9f49-7192-bd0a-cb0fe370a73c','status':'handoff requested; new task not dispatched'},'B_WEAPONS':{'thread_id':None,'status':'not created; create when released'},'B_CORE':{'thread_id':None,'status':'not created; create when released'},'authorization_basis':'A-created P task explicitly relays latest user instruction to immediately run A→P→multiple B→C workflow; authorizes real chats and messaging; first send plan to A and wait for role registration + fidelity confirmation','control_writer':'A until explicit handoff; no concurrent config writes','model_writes_by_P':False})
md('SPEC.md','''# P模块计划规格
P只拆分、计划、检查依据和协调；不写生产建模代码，不运行Blender。当前为已确认v09/v10后的首次整体粗模；A效果单决定设计，P不另造方案。最新用户A→P→多个B→C要求覆盖历史A直接派B措辞，原内容全部保留。

冻结基线v06，精确路径/SHA与两张图、两份设计文档、A效果单、v14候选见data/inputs.json。P已实际打开两张概念图。v14保留并按模块选择复用，r0/r1/r2都未获C或用户验收；v11/v08禁止复用模型/构建代码。所有v14文件只读，下轮B新批次候选，不重置历史失败次数。

米制，+Y尖首、-Y宽尾、+Z上；2610m宽/1800m长船壳、入口、内部、三武器挂点及原材质/灯光/世界/相机保护。外部dorsal_core与内部core严格分开。沿用v06总预算3600对象/400000求值三角形，以及承力贴合0.02m要求；旧v06推进舱72m外包络已被v09放大设计覆盖，不能拿旧尺寸限制新设计。

本阶段交付可编辑独立模块、真实检查视图、固定SHA、B自检、C单件与整舰检查，供A交用户首次粗模审阅；不接游戏、不精建、不发布正式current、不做最终游戏导出。未来阶段最终导出/回读由B做、C总检，但本计划不提前授权。

造型建议（喷口约旧宽2–2.5倍、主炮±25°/0–20°、核心高/径15–20%、6–8跨层支撑）保留为设计意图与实测比较项；不擅自硬化成可牺牲造型的孤立数值。安装矩阵0.00001m容差、母壳及保护属性精确回归是程序指标。
''')
md('PLAN.md','''# P01-r1 并行粗模制作计划

阶段/角色：P规划协调，A效果确认，三B隔离制作，既有B唯一装配；C只读独检单件与整体。A登记新规则后确认此计划忠实实现原设计，才派新任务；不重问用户已有设计许可。具体负责人派发回执写data/coordination.json。

| 任务 | 负责人 | 现在的就绪条件 | 工作与交付 |
|---|---|---|---|
| B_SURFACE | 既有B 01a11a29-9f49-7192-bd0a-cb0fe370a73c | 固定P_HANDOFF+A确认 | 复用适用v14推进、三分区装甲、两脊线、八刃鳍；修复排气/贴壳/不当删除；同组处理连续后肩 |
| B_WEAPONS | 新真实B，发布时创建 | 同上；固定v06三挂点已知 | 复用v14两类炮候选、单独完成主炮与双炮；同系列形体和支持关系；先主炮高风险首件 |
| B_CORE | 新真实B，发布时创建 | 同上；核心XY/壳面已知 | 复用v14外部核心候选；凹盆、小浅红透镜、分段压环和跨层宽支撑；三层真实体积 |
| B_ASSEMBLY | 既有B同人 | 3份固定模块/接口数据，C首件结论；P下达阶段装配单 | 唯一写母场景；低细节试装→问题闭环→齐套固定候选；不可自己代修他B模块 |
| C_SINGLE / C_ASSEMBLY | 既有C 01a119ef-aef0-74e0-8cdd-26096f530faa | 对应固定文件/SHA/证据到齐 | 单件、高风险首件、试装、最终齐套分别出结论同时给A/P |

并行含义：A放行后3个B同时开展独立模块分析/编码/制作/自检，不等其他B整件结束才启动。Blender重渲染实行1个重任务槽，其余B可并行代码和轻量验证；基于实测资源最多同时2个轻量后台检查。B14已记录单次构建约2秒、场景约10万三角形；P不据此推定多进程渲染资源安全。开始和结束时间、RSS/峰值、耗时记录到B日志及P调度账；若资源压力高只限重任务，不暂停无依赖的模块工作，不把顺序开工称并行。

依赖与接口：三个B可先按固定v06挂点/壳面独立工作；都须先输出世界坐标包络、支撑接触面、邻接禁入体和材料角色表。武器运动包络→表面组鳍/板净空；核心边界/环带标高→脊线末端/装甲安静区；推进肩与后肩由同B内协调。最终接缝与跨模块试装必须等数据冻结P01-r2；不需要三B从头重做已有效的v14几何。

步骤：
1. 固定交接、哈希、来源与已知问题；P把计划交A、登记确认原设计/角色。
2. 三B同时接单，自己新建正确分类批次，开工时报告路径；互不写他人目录。B只报技术任务注册材料，A/P串行登记控制文件；任何注册不得覆盖别人任务。
3. 三B先交接口与高风险首件，C并行准备检查；C有固定首件立即检，不等全舰。P合并接口冲突，涉及效果选择交A。
4. 各B完成自检及固定模块；C独检给A/P，P按严重度/依赖派原B返工，B不得自行签C通过。失败首轮后最多三轮修正，历史尝试保留，换批次不清零。
5. P确认接口证据一致后，唯一装配B做低细节试装并固定SHA；C核对整体比例、过渡、射界、排气、入口及模块版本。没有C整体通过不提升正式检查点。
6. B装配闭环并出首次粗模技术包；C齐套总检，A重看概念与真实图，交用户首次整体粗模审阅。此处停止；用户确认前不转精建。

交接与权限：C报告同时给A/P；P排返工，A定设计效果分歧。P不代写B实现，C不修改后自验。唯一母场景写入者不意味着可任意修改其他模块；装配偏移/材质覆盖必须在assembly_manifest明确，超出合同退原B。

恢复：读取本计划、state、inputs、module_ownership、coordination和最新接口/审查回执；校验SHA再续接。旧v14未通过项继续标候选。先恢复依赖满足的局部任务，不能重跑全舰掩盖不明确接口。
''')
md('INTERFACE_CONTRACT.md','''# P01-r1 接口合同

精确数值、世界矩阵和证据来源在data/interfaces.json，来源为B14从冻结v06读取的probe，C首次检查须对实际v06复测，不只信JSON。

| 接口 | 已固定值/关系 | 责任与验收 |
|---|---|---|
| 船壳 | X[-1305,1305]、Y[-900,900]；hull.upper/lower原求值几何 | 全员保护；只对外部候选作贴合，不移动原壳解决碰撞 |
| 主炮 | laser.mount世界(0,-650,30)，原矩阵保留 | 武器B以此作为挂点，支承可向真实壳面展开，不改挂点；俯仰轴/回转轴可辨 |
| 双炮 | weapon.0.mount(-633,-285,173.76942443847656)，weapon.1.mount(633,-285,173.7693328857422)，原缩放1.5 | 不重复施加父级缩放，原矩阵保留；仅两座每座两管 |
| 外部核心 | XY=(0,-67.5)，v06底座中心Z220.5仅来源，不约束重设计高度 | 核心B输出实际底部贴壳面、外径、顶高、环带高度及支撑位置；内部core.*保护 |
| 入口 | ext.entry.*及内部路线全保留，入口中心约X180/Y-814 | 禁止以概念示意迁移；真实门户/通道几何构成禁入区，不能只看一个AABB |
| 推进→后肩 | 两台、排气-Y，连续承力宽肩，原入口不动 | 同一个表面B完成，实测全喷口可见开口向外净空，不能只验中心射线 |
| 核心→脊线/甲板 | 环带高于周边甲板；脊线在底座外收束 | 核心B发布实际外圈/支撑足迹；表面B在其外侧做安静区；不得用改核心大小规避冲突 |
| 武器→甲板/鳍 | 固定挂点，原设计动作目标保持 | 武器B给运动包络与接触点；表面B避让包络；C量实际碰撞/可见承托 |

模块只交自身对象集合；读取的v06上下文可留在工作文件但交付集合必须明确标reference-only并排除装配。根节点世界矩阵与单位明确，禁止追加时双缩放/重复壳体。稳定ID归属见module_ownership；可沿用B14 ID以保留工作，但每个ID仅一B拥有，新增ID用该B任务前缀并登记旧新映射。

不共享可写材质数据：保留原材质，新增材质由各B独立命名，记录紫甲/暗结构/少古铜/武器核心红/推进青功能角色；装配B只做显式映射，不悄改他B灯光或材质。检查视角不得通过隐藏问题结构掩盖穿插。

实测接口待冻结：r1允许固定基线上的独立制作，不授权未测跨模块接缝。三B第一交付均附evaluated AABB、contact_footprint、adjacent_keepout、材料角色、底座/活动轴；P汇总为r2，C核对一致后才阶段试装。数值冲突先交P/相关B，改变视觉或功能交A。

总预算来自v06：≤3600对象、≤400000求值三角形；各B报告增量与实际装配占比，P保留余量，不给未测的局部预算冒充原设计硬指标。安装/承力接触间隙≤0.02m；设计开口/光学腔不按承力接触算，须明确标出实际承力面。不可用最小点0.1m掩盖基座大片悬空。实体退化面应修复，光学开放面按用途声明而非机械套用打印规则。
''')
common='''\n共同输入：data/inputs.json逐一列出的冻结v06 SHA、v09整体图/文档SHA、v10核心图/文档SHA、A效果单SHA，以及固定v14候选SHA；任务引用此清单作为不可分割部分。旧候选只能选择复用，不推定通过。允许ID精确集合在data/module_ownership.json。所有源只读，允许文件仅本人下一批次；禁止Godot、旧游戏、current、他B目录及任何v06/v14写入。保护属性：对象存在/几何/矩阵/父子/材质/可见/自定义属性、灯光/世界/原相机；内部core.*、入口、船壳、三挂点全保留。\n\n共同交付：独立可重开模块blend及SHA、隔离collection和稳定ID清单、作者自定构建/检查/参数、输入依赖、真实journal日志、程序结果、至少指定视角的实际图与逐项概念对照、接口JSON、保护回归、资源/耗时、已知缺陷/尝试计数、C交接。C按同版计划独检，结果给A/P。模型未通过项不得因程序passed隐藏。\n'''
md('TASKS.md','''# P01-r1可执行任务单

以下任务当前待A忠实度及登记确认；非模型实现代码。新B的实际聊天ID在创建回执后补coordination，之前不伪称派发。
'''+common+'''
## B_SURFACE / B_ASSEMBLY — 既有B 01a11a29-9f49-7192-bd0a-cb0fe370a73c
目标：推进口嵌入连续后肩，三种板形随原舰壳展开，八片宽根后掠刃鳍、前后渐缩脊线有主次。保留已有效v14工作，自检失败局部修，不推倒重做。
设计：v09主图、01、04A/B/C；A单B-01/02/05/06/07。允许复用/修改B14.drive.*、shield.*、spear.*、shoulder.*、fin.*、spine.*，与本组明确legacy替换表。其他模块只读。
硬指标：2推进口、4对8鳍、2脊线；排气方向Y<-0.999、实际开口采样及边缘射线无遮挡；承力贴壳≤0.02m；无新入口/通道侵入；零保护项差异。删除检修/散热百叶但不误删姿态喷口或repair_skin（待A范围核对）。
视觉：后视两台低宽深腔/青喉口；侧后宽肩自然接壳；俯视三板形分区而非整片无区别或密扇区；侧视鳍中高端低、根沿壳铺开，脊线连续渐缩。证据hero/top/stern/side/belly+propulsion/fin/spine/shoulder近景。
自检：从v06保护快照复核，重开实际求值；复核r2遮挡的两条射线并扩大到开口边界；不能把表面修正仅当平滑材质问题。C独检同一固定模块，重点推进承力/排气、装甲形体、鳍和核心/武器邻接。
依赖：可先推进/表面独立工作；核心周边与炮区最终定边等待对应B包络。担任装配B时另交assembly_manifest，装入C固定检查的各模块，保持其SHA与变换映射，禁止接管他B造型修正。
尝试：继承v14 r0/r1/r2历史；已知排气遮挡、贴壳视觉、候选拓扑问题未关闭。下一步固定交接后在新批次按局部任务执行。

## B_WEAPONS — 创建独立真实B后登记
目标：重型切角主激光炮+同系列两座双管，炮体厚重分段、深聚焦腔、短露出段、低回转、耳轴/U架真承托。
设计：v09图02/03+主图；A单B-03/04。允许候选B14.laser.*、turret0.*、turret1.*，相应旧武器替换集合；不改三mount或其他组。
硬指标：主炮1、双炮2且每座2管；三挂点矩阵≤0.00001m；供能/耳轴/托架连接关系可检查；主炮在yaw -25/0/+25与elev 0/20六姿态对真实近邻无穿插；本阶段注明不是全行程验证。双炮运动范围由B发布实际包络供A/P/C确认，不擅称沿用主炮六姿态就是其完整验收。承力贴壳≤0.02m，无入口侵入，保护零差异。
视觉：前侧近景对照切角分段+层叠发射口；侧视能分清回转/俯仰两轴和U承托；整舰后视不退化为小细管；两类炮材料/接缝尺度统一。证据main_front/main_side/main_rear/turret_front/turret_side和中性/极限姿态。
自检：实际几何接触面复测，重点v14平台max gap 45.84/50.91m是否为未贴合外圈/合法设计开口，给逐接触点与侧剖证据，不用一个最小距离通过。C重开比对设计及空间、检查轴支持与单件外包络。
依赖：挂点已定，立即可独立制作；先输出主炮高风险首件与运动包络给C/P/表面B；邻居最终版到齐后做整舰碰撞复验。
尝试：复用v14候选不继承视觉通过，保持历史记录；局部修复最多三轮，原模块失败未解决不重置计数。

## B_CORE — 创建独立真实B后登记
目标：中央核心是低宽嵌入装置，有分段厚压环、凹盆、6–8宽跨层支撑、小浅红透镜和亮核、环向能量带。
设计：v10主图/侧面层次、v09整舰搭配；A单B-08。允许B14.core.*及对应外部dorsal_core/ext.dorsal旧结构，严格保护内部core.*。不改周围装甲/脊线，由本组输出周边接口。
硬指标：核心XY=(0,-67.5)≤0.00001m、承力贴壳≤0.02m；至少三层真实可量高差，6–8个跨层宽支撑有真实接触；总凸起/外径报告与15–20%意图对照；环带高于相邻甲板且首段外射不撞脊线/装甲；无内部侵入、保护零差异。
视觉：低角度和侧面读出基座/发射带/浅透镜层次；俯视为凹盆小内核而非大红按钮；宽支撑跨层，不是金色小突点；外暗内亮但不以发光糊掉厚度。证据core_top/core_low/core_side/core_under_support/overall。
自检：实际半径/高差/支撑承力面、环带外射净空、依赖/重开；把v14已有分段和宽支撑作为候选复用基础，核对透镜与盆的相对体积，不重新设计。C独检同视角概念一致性和真实层次、支撑、甲板邻接。
依赖：XY和壳面已定，独立制作现在就绪；先发布外圈足迹/环带标高给表面B；最终环带/脊线无交叠需齐套复验。
尝试：保留v14历史，后续仅本模块修正；涉及改变核心直径/设计体积关系的方案分歧交A。
''')
md('C_REVIEW_BASIS.md','''# C独检依据 P01-r1
同一版本计划与inputs/tasks/interfaces/ownership同时发所有B和C，后续更新有版本差异表；C不使用旧v11缩减数值或旧passed代验新文件。

C接收固定.blend、SHA、依赖/manifest、B自检、多视角、接口和失败历史，独立重开只读。缺SHA/文件未固定即退回补交，不在可变工作文件上结论。可补只读视图，不保存模型变化。

逐项独立给结论：
1. 设计忠实度：实际开v09/v10概念与对应真实渲染，写设计要求→实际表现→证据→结论；主形失败不能留待精建。
2. 个体质量：厚度、背面、开口、承托、接缝、可编辑、依赖、退化面；按用途区分光学开放面与实体缺陷。
3. 整体搭配：真实舰壳尺度、主次、三分区、材质尺度、后肩连续、核心安静区、鳍节奏；单件通过不推导整舰通过。
4. 合理性：主/双炮轴与承托、测量姿态/动作范围边界，排气全开口净空，入口/通道实际几何，核心环带与内部隔离；只做18姿态不能称全程动画通过。
5. 非目标与交付：实际v06保护对象全量比较。P复核发现ext.rcs/repair_skin删除权限待明确，按保护处理。原材质/灯光/世界/相机/内部core/壳/入口/三挂点；重开、预算、唯一ID、双缩放、依赖完整。

证据检查次序：先武器主炮、推进肩、核心高风险首件；单件固定结果；早期试装；齐套同SHA总检。装配B任何变换或材料覆盖独立复验，C不得自己修正。

问题单字段：问题ID/严重度、责任B/模块、候选SHA、设计图SHA/区域、预期与实际、图像路径/量测、影响、复验条件。P排返工发原B；C结论同时给A和P，设计效果分歧由A决定。作者自检/C单件/C试装/C最终/A对照/用户审阅分别留状态。

当前已知候选风险不得漏验：r2排气2条受阻；底座最大间隙45.84/50.91m；表面黑色三角与体积接缝需判断实际几何/阴影原因；核心透镜是否过大过鼓、内盆是否可读；未知删除项恢复。P观察仅是风险输入，不冒充C结论。

本阶段完成定义：同一齐套首次粗模由C出四维分项结论及保护/依赖/预算报告，A实际对照后送用户审阅。未来精建/最终阶段还需全行程、导出回读和C最终总检，未授权不先做。
''')
md('INVENTORY.md',f'''# 只读盘点与复用结论
P已核验v06和v09/v10/A设计单SHA一致；实际看过两张概念。已看v14 r2 hero/propulsion/core_low三个真实图作为规划风险，不声称独检。

v14已有候选r0/r1/r2、作者保护/数量检查、18静态姿态和排气射线报告。r2为1937对象/97811三角形，新287对象；其中表面/推进组{len(groups['B_SURFACE'])}、武器组{len(groups['B_WEAPONS'])}、核心组{len(groups['B_CORE'])}（含各自接口根）。保护清单1650并不能证明删除集授权正确。三组可从固定v14候选按所有权提取/局部修正，原v06作为保护真值保留；不复制v11/v08。

最新state仍写preparing/candidate=null，与磁盘不符；P_HANDOFF尚待现有B冻结，不据猜测选最终交接。任务不消除旧内容，不要求整舰推倒重做。技术准备/构建脚本可在核对来源后由B选择复用，P不代改代码。

r2作者15项程序检查passed，但exhaust all_exhaust_clear=false；主/双炮底座表面最大差距45.843872/50.913452m，需要承力面与设计空腔分类证据；18姿态通过仅限样本。另有实体退化面和非流形观察需B/C按用途判定。

视觉风险：推进近景宽肩已经有方向但舰体平面横穿喷口可见区；整舰图出现黑色三角开口/接缝，必须证实是否真实破口或上下文结构；核心已有宽支撑和分段，但内核较鼓、凹盆弱，需C对应v10判断。以上不能以细节后补搪塞，也不是P自行设计修改。

允许复用结论：保留分组ID/父级、挂点探测、保护快照、真实脚本和图像证据；候选几何逐组复用需C核对，当前无一组被P标独立通过。未明授权的{len(unknown)}个删除对象列恢复/保护待A决定，不把误删扩大成新范围。
''')
print(rel(RUN));print('plan documents written; no model action')
