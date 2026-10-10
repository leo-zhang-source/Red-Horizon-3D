from pathlib import Path
import json,hashlib
R=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file()); B=Path(__file__).resolve().parents[1]
def load(p):return json.loads((R/p).read_text())
def dump(p,d): (B/p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def md(p,s):(B/p).write_text(s.strip()+'\n')
d=json.loads((B/'data/dispatch.json').read_text())
p34='outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34/data/proposed_parameters.json';o=load(p34)
p51='outputs/art/assets/mantis_lux/2026-10-08_2157_main_support_revision_proposal_v51/data/proposed_changes.json';old51=load(p51)
p43='outputs/art/assets/mantis_lux/2026-10-08_2011_main_physical_checks_v43/data/interfaces.json';i43=load(p43)
ref='outputs/knowledge/blender_workflow/2026-10-08_2214_c_b51_support_proposal_review_v01/data/affected_old_pair_proofs.json';inv=load(ref)
scope=load(inv['source']);changed=set(d['scope_ids'])
base={'status':'one 2D proposal only; no candidate mesh/geometry or geometry validation','definitions':{'S':'highest actual valid original source surface over XY; NEVER central drawing plane','F':'exact original eight-vertex seat footprint','h':'h(t)=0 if t<=0; 3*t*t-2*t*t*t if 0<t<1; 1 if t>=1','yc':'(80.5 - 881.2836908722468)/1.005502953211931','b':'76.5+4*h((y+781)/8)','Q':'h((y+824)/(yc+824))','Wx':'1-h((abs(x)-44)/22)','Gx':'h((abs(x)-36)/6)*(1-h((abs(x)-48)/18))','Gy':'h((y+805)/10)*(1-h((y+773)/21))','T':'min(S+22.150,83.0,S+0.5+Q*Wx*max(0,b-S-0.5)+2.5*Gx*Gy)','seat_domain':'(x,y) in F; S+0.008 <= z <= T','foundation_domain':'same actual original 64-gon annulus XY A38, b(y)<=z<=83; inner/outer footprint unchanged','E38':'actual frozen B38 yaw_bridge neutral XY polygon, not refitted ideal ellipse','P36':'actual frozen B38 foundation outer XY 64-gon','Rbar':'rectangle X[-60,60], Y[-799,-779]','frame_domain':'E38 intersect (P36 union Rbar), Z[84.5,87.5]','target_contact_D':'A38 intersect {y>=yc}; endpoints/zero-area boundaries counted once','target_true_area':'Aplan = integral over target_contact_D of sqrt(1+(db/dy)^2) dX dY','target_projected_fraction':'area_XY(actual contact) / area_XY(complete original annulus A38) >= 0.55; do NOT use actual 3D lower-surface area as denominator'},'constants':{'h_span_b_y':[-781,-773],'foundation_bottom_range':[76.5,80.5],'foundation_top':83,'shoulder_added_height_parameter':2.5,'fixed_seat_top_cap':83,'seat_actual_thickness_cap':22.142,'seat_bottom_gap':.008,'seat_min_top_offset':.5,'frame_z':[84.5,87.5],'x_core_plateau':44,'outer_shoulder_end':66,'shoulder_x_rise':[36,42],'shoulder_x_fall':[48,66],'shoulder_y_rise':[-805,-795],'shoulder_y_fall':[-773,-752]},'scope_ids':d['scope_ids'],'unchanged':old51['unchanged'],'yoke_yz_profile':[[-799,87.5],[-779,87.5],[-738,98],[-732,108],[-732,126],[-748,137],[-764,134],[-782,114],[-799,106]],'old_B34':{k:o[k] for k in ['foundation','yaw_frame','yokes']},'old_B34_seat':{k:v for k,v in o['fixed_seat'].items() if k!='load_domain'},'old_B51_changes':old51['changes'],'approval':'A2221 grants proposal exploration only, not these surface/air/area values','new_ids':[],'removed_ids':[],'unknown':['actual target areas','full source feasibility','exact air connectivity/visibility','95 internal pair outcomes','Mask/copper/containment','continuous E1','entry','new material/light visual result']}
dump('data/proposed_parameters.json',base)
dump('data/inputs.json',{'contract':d['contract'],'A_decision':d['A_decision'],'inputs':d['inputs'],'additional_inputs':[{'path':p,'sha256':hashlib.sha256((R/p).read_bytes()).hexdigest()} for p in [p43,p51]]})
proofs={'original_scope':{'path':inv['source'],'sha256':inv['source_sha256']},'original_licenses':scope['licenses'],'licenses_policy':'all ten licenses and original four reference solids unchanged; not old pair proofs','invalidated_old_rows':inv['affected_rows'],'invalidated_count':95,'conditional_rows':[{'source_index_0based':k,'pair':x['pair'],'reuse_condition':'both object actual mesh/material/parent/matrix and motion/context identity must be established; otherwise rebuild'} for k,x in enumerate(scope['pair_proofs']) if not changed.intersection(x['pair'])],'conditional_count':136,'invalidated_descriptions':['Z80.5 actual plateau interface','rotated ellipse as full new frame object footprint; actual new domain is clipped core plus bar'],'future_pair_ledger':'rebuild all 95 touched mesh pairs from actual new candidate; preserve original index mapping, outcomes and unknowns; external protected-object pairs additional','source_limits':'old G0 results for changed 5 meshes invalid; other17 and four references conditional identity only'}
dump('data/evidence_invalidation.json',proofs)
rows=[{k:v for k,v in c.items() if k in ['interface','pose','area_m2','expected_m2']} for c in i43['checks']]
dump('data/interface_targets.json',{'old_B43_rows':rows,'unchanged_targets':'foundation-bearing, slot bottom, all bearing/frame total/Ti/Cu and feet: preserve each old row expected_m2 centre with relative tolerance 0.01; old area_m2 is historical observation only','changed_seat_foundation':{'old_actual_3D_area':2056.8397539729826,'old_expected_3D_centre':2056.8401343515634,'proposed_3D_centre':'Aplan integral defined in proposed_parameters, not evaluated this task','proposed_relative_tolerance':.01,'approval_required':'A/P must accept this NEW true-area centre definition before any implementation; old centre remains unmodified until then','old_XY_whole_annulus':3450.203378102233,'old_XY_contact':2056.8397539729826,'old_XY_fraction':.5961502927703749,'proposed_XY_contact_centre':'area of D = A38 intersect {y>=yc}; formula-defined target, anticipated old footprint patch but unverified','XY_fraction_min':.55,'denominator':'entire lower annulus XY footprint, outer64-gon minus inner64-gon; not contact-only footprint, not 3D surface area','boundaries':'set union area, zero-area boundaries counted once; no double counting patch overlaps'},'fixed_stack':'report max(T-S-.008), max(83-b), actual connected solid vertical sum and independent air gaps; do not count air as solid','target_status':'proposal only, no new actual area computation'})
md('reports/SPEC.md','''# B52 / P33 低肩包合支承规格

角色B_WEAPONS；派工P33_INTEGRATED_SUPPORT_REVISION，合同SHA c8b5423d51666c254cca3e1ba85b34280eeaa4788ae4268063b703419821c491。A2221退回B51、允许同五ID重新组织截面。输入SHA见data/inputs.json；v09设计与B50真实图为效果参照，B38为失败候选，B51为退回的二维提案，均只读，均不是已验收基线。

当前只交单一二维规划，模型、Blender、候选实际几何构造/验证、模型渲染、导出均0。used2/reserved1，未释放correction3。米制，+Y舰首/−Y舰尾；本批无模型、无新增外部资源或引擎依赖。

改变仅5网格：B14.laser.fitted_plinth / foundation / yoke.-1 / yoke.1，B21.laser.support.yaw_bridge。25拥有对象的其余17网格与三原根均保留；九光学件原几何/材质/世界安装、平台实际Z62.76020431518555、yaw(0,−789,84.5)、pitch(0,−752,116)、三挂点、原worldZ±25°和独立0..20°、1913保护对象与原相机/灯光/世界/呈现不变。不抬炮，不改入口/壳/脊线，不接Godot。

固定座原八点足域、底S+.008、最小顶S+.5与实体厚度≤22.142；两脚各240m²、面积1%容差、XY整环足印接触≥55%；十原许可和四参考、signed-X薄层不扩大。A1819有限悬伸只对frame且Y≥−828.632923505/Z84.5..87.5，不转给固定座和基础。

形态：左右低肩包住座圈下部，纵向圆顺收薄，中部真实承托；座圈有体积、双臂根连续。禁止单个大直线三角面主导；允许必要渐薄端/真实悬臂。主可见面表达与程序条件分别审核；不借灯光、材质、隐藏或透明叠线遮掉问题。

本次拟环底76.5..80.5、肩部曲面、Aplan真实面积中心均重新提出，尚未获A批准；B51的74/6.5m旧空气/整圆3227.5084接触目标不继承。''')
md('reports/PROPOSAL.md','''# B52：左右低肩、连续收薄座体与厚根双臂

**一份修订方案，未建模，交P→C→A审查。** 取消B34/B51的“四平面取最低”上表面。现在固定座用连续双侧肩部与纵向S形退坡形成低矮鞍座，座圈下沿嵌入这组肩部关系，厚根双臂从活动横向承托接到原轴帽。九光学件不重做。

## 精确构形：定义而非实际结果

所有坐标为原中立世界米制。F为原八点足域，S为原全源最高有效表面；不能将绘图用中央参考平面代替S。所有函数只在F或所列环域定义，五件保留各自原变换/父级，构造时由原矩阵逆变换写局部坐标。

`h(t)=0 (t≤0); 3t²−2t³ (0<t<1); 1 (t≥1)`。

- `yc=(80.5−881.2836908722468)/1.005502953211931`，沿用旧B34水平承托开始的Y分界，仅作可明确引用的规划边界。
- **基础环底** `b(y)=76.5+4h((y+781)/8)`：Y≤−781为76.5；−781..−773作平滑过渡；Y≥−773回到80.5。顶83、原实际64边环足印A38（r14..36对应的冻结实际边）不变。规划环厚由后段6.5渐变前段2.5，不是B51整体降到底74。
- `Q=h((y+824)/(yc+824))`；`Wx=1−h((|x|−44)/22)`。
- `Gx=h((|x|−36)/6)·[1−h((|x|−48)/18)]`；`Gy=h((y+805)/10)·[1−h((y+773)/21)]`。
- **固定座顶** `T=min(S+22.150,83.0,S+.5+Q·Wx·max(0,b−S−.5)+2.5·Gx·Gy)`；底S+.008。因此`22.150−.008=22.142`为原实体厚度上限；原最小顶偏移+.5继续，不把它错误称为扣底缝后的.5厚度。

Q形成后端收薄，不再是长直线45°楔面；Wx令两侧在X±44以外回到原舰面薄缘。Gx只在|X|>36、即基础环外侧增加低肩：X36..42升起、42..48宽肩、48..66收薄；Gy在Y−805..−795起肩、−795..−773承托、−773..−752收尾。肩峰由≤83顶帽与厚度上限共同限制，不抬高旋转轴。它是同一fitted_plinth的连通表面，不是添两个外贴遮挡罩。原足域八个边界全部保留，边缘可有原最小厚。

**活动frame**：E38为原实际中立椭圆框的XY域，P36为原基础外64边域，R为X[−60,60]×Y[−799,−779]。新域 `E38 ∩ (P36 ∪ R)`，仍Z84.5..87.5。裁掉原大椭圆两侧/前后无功能悬片，保留与原轴承相交的中心区及横向脚座；P36用半径36的原实际域，不是B51半径35整圆替代。完整旧轴承覆盖是规划目标，尚未由新实际场景证明；未来按原总/Ti/Cu逐姿态目标验证，不引入3227.5084整圆frame中心。

**双臂**：X[-60,-48]/[48,60]不变，YZ闭合多边形依序：(-799,87.5),(-779,87.5),(-738,98),(-732,108),(-732,126),(-748,137),(-764,134),(-782,114),(-799,106)。每侧12厚、足底20长/240面积。厚竖根和宽斜臂连接原侧轴帽，不改变37米yaw/pitch水平轴距。此剖面作为本次整体方案重新提出，虽保留B51已见改善方向，但不声称单独获批准。

## 五改件的旧/退回/拟改差分

| ID | B34/B38基线 | B51已退回 | B52唯一提议 |
|---|---|---|---|
| fitted_plinth | 四平面min加源底限；大纵向直楔；足域132×72 | 原四面截距−6.5，形态仍为楔 | 上述T连续纵向/横向肩部场，替换四平面构形；F/底缝/最小顶/厚度上限保持 |
| foundation | 原环r14..36，平底80.5/顶83 | 底max(74,S+.5)/顶83 | 同A38，底b(y)76.5→80.5，顶83；不借max(S,...)静默变设计；若实际入壳即失败 |
| yaw_bridge | 完整64×32半轴椭圆域、Z84.5..87.5 | r35全圆并120×20横梁，改变frame面积中心 | E38∩(P36∪R)，Z不变，保留原逐姿态轴承接触中心目标 |
| yoke.-1 / yoke.1 | B34原九点细根剖面（精确旧数组见参数） | 宽根九点 | 本节完整九点，原X厚/足底/轴帽/耳轴保持；新95对关系另验 |

旧B34全部字段及B51五项差分原文保存在参数中，不改任何旧输入。无新增对象、无删除对象；bearing、铜件、耳轴/轴帽/trim六件及九光学件等17网格保留。

## 可见面关系与承托

主侧图应读到短厚环壁与低肩隆起组成的连续下轮廓；固定座后缘从舰面起缓坡、转入承托段、再顺舰面收薄，不能以一块长直线三角面连接全座。低尾应能区分左右低肩的宽面、座圈正后壁和通向原轴帽的两条厚臂。主图用不透明面区和粗轮廓，必要内孔/后开口用限定虚线和说明，不把全部层叠成透明网格。

真实关系是S→固定座→环底接触域→基础顶/原轴承→frame→双臂→原轴；固定肩最高≤83，活动frame最低84.5，中间1.5米是参数差，不是全运动净空检查。肩部在环外包合观感，不穿入环壁；因为Gx在|x|≤36为0，肩额外项不进入A38。固定座与新环底须逐点证T≤b，仅真实T=b计接触；若盖帽或实际源使预期等式失配，不放宽标准。

二维图是规划：炮体用冻结中立投影作轮廓参照；原船壳只画中央参考坡及F内的示意延伸，侧翼真实多面源未重算。可见面顺序是制图说明而非实际遮挡求解；新增曲面只画声明剖面/面带，未建立3D闭合实体或候选。最终原灯效果仍须在未来模型中由B/C实看、A判断。

## 空气占用和释放，不能说逐点保留

旧座顶记T0，旧环底80.5。基础会在A38上占用`b(y)≤z<80.5`，最多4米高度；前段Y≥−773不新增环下占用。固定座新增实体为`T0<z≤T`（仅T>T0处），释放为`T<z≤T0`（仅T<T0处）；肩部新增旧空气占用不能简化说成仅2.5米，因为2.5是本方案内部肩部项，不是对旧表面的差。frame释放E38减去新域的旧实体；双臂按新旧剖面差分披露，不能只披露环一处。

后开口规划为`A38 ∩ {y<yc, T<b}`上T与b之间的空域，连通到−Y外侧；保留后方无裙板、无隐形腿、无全环假落地。环/轴承原r<14孔域不填，新座仍在其下方，原frame在上方：这不意味着全栈有贯通孔。空气的体积、最小间隙、连通性和原灯可见性均未计算；上述是需要A审的局部重分配定义。将来若开口被肩部遮死或形成盲腔则不符合设计，不能仅凭正间隙签通过。

## 接口目标及待A决定

详见data/interface_targets.json，旧B43每一行实测area_m2与原expected_m2分别保留，不混同。新面积中心均是规划值/定义，不是实际结果。

| 接口/量 | 旧观察或中心 | B52拟目标与容差 |
|---|---|---|
| 座→环真实3D面积 | 实测2056.8397539729826；旧expected 2056.8401343515634 | **申请改变中心**为Aplan=∬D sqrt(1+b′(y)²)dXY，D=A38∩{y≥yc}；±1%。未求新数值；A批准定义后由独立数值阶段冻结数值，不能直接沿旧面积带称通过 |
| 同一接触的XY投影 | 旧2056.8397539729826；旧比率.5961502927703749 | D面积为规划中心，未来实际投影与D中心±1%；实际接触投影/完整A38面积≥55%（两门同时） |
| XY分母 | 旧整个下环足印3450.203378102233 | 保持同一A38原内外64边足印，边界面积0、重叠区域按集合一次计；绝不能用仅接触域或新斜面真实面积作分母 |
| 环→bearing | 旧实测3227.508636632687；expected3227.50839677 | 同原expected±1%，几何上界面Z83保持 |
| 铜槽底 | 实测426.5704753752216；expected426.5705947 | 同原expected±1%；旧铜钛互补未知仍须实际检，不凭面积替代 |
| 中立bearing→frame总/Ti/Cu | 实测3094.711279991043/2776.0418392834067/318.66944070763583；原逐姿态expected3094.70414954/2776.02832137/318.67582817 | 拟保留各旧expected±1%；另外保留neutral titanium/bronze行的原中心2776.042348873151/318.6697446132903与±1%。全13姿态逐项同表核，不能只用总面积抵消分项 |
| 双脚 | 240/240 | 原240±1%，足域/X厚不变 |

固定座最大实体厚≤22.142、环厚范围意图2.5..6.5、固定栈顶Z83不升。未来分别披露座体厚、基础实体厚、各XY实际连通实体总厚及中间空气，空气不计实体。曲面接触增加的真实面积不代表提高了接触足印比例，也不证明载荷/强度。本游戏不新增力学认证。

新Aplan中心、4米环下占用及肩部其他空气差分尚未获许可；若A不接受，则停在方案，不用旧通过数据或先试模型绕过决定。

## 原许可与旧证明明确分离

十原licenses、四原参考及signed-X薄层完整只读保存；其中两条yoke/trim保持原yaw-only映射，其余Y*Q*D框架不变。**95/231旧pair_proofs失效重建**，完整原索引/ID/旧类别/旧区域在data/evidence_invalidation.json，不能再写“整个旧scope仍适用”。旧Z80.5 plateau与rotated ellipse描述只能作历史；余136条必须核两对象及姿态上下文同一性才有引用资格。未改旧原始scope。

5件旧G0单体结论不移植；其余17网格和四参考仅条件沿用。B42 localEuler和B43全源/面积方法可参考，受影响结果重算；新117姿态仍是采样。Mask外交叠、铜槽、包含、连续E1、入口仍unknown，95内部对以外的改件对1913保护对象相关关系也必须验证。
''')
md('reports/PLAN.md','''# B52 / P33 执行与核对计划

当前是纯方案，B52仅写本批文档、参数、二维示意及固定包；B51/旧输入只读。角色：B_WEAPONS定具体构形与未来实施；P管派工/顺序/预算；C独立技术和图像复核；A决定造型/空气/接口范围。装配仍由P指定的唯一B，本任务无装配权。

依赖：P先核固定包→C核公式可理解性、约束/95证明失效、主面表达→A一次审具体效果和空气/真实面积中心。没有新方案SHA的明确批准与P登记，不进入以下生产步骤。当前最后一次模型预算未释放。

唯一未来方法：读取B38失败候选及固定S源，在新批次隔离候选中按同一原F/A38建立受控参数曲面。固定座T与环底b共享接触边界定义和采样节点；source三角边、F边、64边内外环、yc、y=-824/-805/-795/-781/-773/-752、x=±36/42/44/48/66和max/min切换边必须列入分区，不能跨折点用无约束平滑。每片采用参数曲面受控细分，曲面到批准定义的最大偏差目标≤0.001m（新建模逼近预算，不能当Mask/接触容差）；实际共享接触顶点和三角必须同位，不用.001或1e-4“吸附”通过物理接触。独立面积中心Aplan和三维逼近误差在P下一数值任务单内先冻结，不用Blender试做确定目标。

frame按E38∩(P36∪R)边界精确并交后一次拉伸Z84.5..87.5，不叠放相交实体；双臂按确定九点剖面拉伸12m。只替换5件数据块，保留ID、材质、父级与原矩阵，写入前逆原变换；不重叠副本、不重复B24历史平移。原17件直接保留。真实分区与拓扑是未来B工作，此轮不写或运行3D内核。

顺序：授权与输入哈希→一次候选构建→原1913/17/3根/挂点同一性→保存重开及5新件G0→全源T/b与空间/接口→全部95内部对及原10Mask/四参考/铜槽/包含→真实117姿态和受影响外部关系→原灯主侧/低尾/接口/context→C独立→A效果。连续E1和入口若仍无法证明，明确保留，不能用图或117采样补签。

首败即停：未来最后一次构建如失败，不自动重建或改几何再试，不拿默认三修规则重置used2/reserved1。保留候选/日志，定位确切ID/坐标/姿态/指标交P/C/A；不放宽阈值、移动炮体/轴/壳或扩大许可来通过。

预计资源（未授权、未测量）：未来一次构建/保存/重开≤300秒、RSS≤3GiB，5件曲面细分后22拥有网格≤18000三角、全场≤122000；超预算即报告，不删检查。独立几何/95对/全源/动作/连续需P分步登记单独监督预算。原灯三基本图目标≤120秒/RSS≤3GiB，沿用B50CPU Cycles20采样和可比相机/分辨率口径，其他视角另按检查需要登记。本轮实际Blender/模型/生产几何/模型渲染均0。

| 验收项 | B未来自检 | C独立依据 |
|---|---|---|
| 设计识别点 | 同灯完整主侧/低尾，无单大直楔，低肩/环/宽根连续、真实开口可读 | 实际打开源与候选，看v09/B50/B51/B52；A独立效果判断 |
| 受保护项 | 17件/3根/3挂点/1913原始与求值几何、矩阵、父级、材料、灯光/世界/相机/呈现逐字段 | C独立重开和取样；不只复述B报告 |
| 曲面与5单体 | 批准定义逼近界、原索引闭合/定向/顶点link/正体积、自交全对、退化重面 | 独立谓词/实际提取，新G0不得引用旧5件通过 |
| 95内部配对 | 按原索引逐对实际表面/体积交集和双向包含；未分类unknown | C自有检查；136条只有全上下文同一性才可沿用 |
| 10许可/铜槽 | 原参考真实实体与signed-X薄层内有限交集，禁Mask外穿入、查铜钛互补 | 四参考原始SHA、独立几何分类；表示界不作物理膨胀 |
| 全源/接口/空气 | 整F/A38，源最高面、底+.008、T≤b、厚≤22.142、后开口连通；真实3D面积、XY整环分母、Ti/Cu/两脚分别统计 | 独立全域实际验证，按已批准中心±1%及≥55%，不以名义图签接触 |
| 动作/外部/入口 | 原localEuler117实姿态、恢复中立、改件对原壳/邻件/1913相关关系、专属A1819界 | 独立采样和保护核查；连续E1/入口未证就unknown |
| 重开/交付 | 未来批准阶段重开依赖检查及可读导出 | 当前不导出/装配/改current/Godot |

恢复时读AGENTS/经验/SPEC/PLAN/state和原清单，核实际磁盘及固定包。没有新授权继续停在方案；上一正式检查点不变。
''')
dump('data/scene_manifest.json',{'status':'planning_only_no_new_scene','actual_source_manifest':'outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/scene_manifest.json','owned_count':25,'meshes':22,'changed_ids':d['scope_ids'],'unchanged_meshes':17,'protected_roots':3,'protected_non_target':1913,'new_ids':[],'removed_ids':[],'interfaces':'data/interface_targets.json','licenses_and_old_proofs_are_different':'data/evidence_invalidation.json','old_pair_proofs_invalidated':95,'old_pair_proofs_conditional':136,'source_is_unaccepted':True,'assembly_writer':'P-assigned assembly B only; not this task'})
dump('data/state.json',{'assignment':d['assignment'],'role':'B_WEAPONS','stage':'2D proposal preparation','SPEC':'reports/SPEC.md','PLAN':'reports/PLAN.md','manifest':'data/scene_manifest.json','candidate':None,'last_accepted_checkpoint':'unchanged','attempts':d['budgets'],'programmatic':'documents pending audit; no new actual geometry validation','visual':'new 2D images pending creation/view; B38/B51 rejected','user_acceptance':'existing v09 design retained; B52 shape/air/Aplan not accepted','next':'draw and view opaque planning plates, freeze to P/C/A','unknown':base['unknown']})
print('B52 one formula-defined proposal and explicit 95/136 evidence ledger authored; no 3D candidate.')
