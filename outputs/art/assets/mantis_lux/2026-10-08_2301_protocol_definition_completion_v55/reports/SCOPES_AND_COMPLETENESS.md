# EP1.1：独立应有全集与六调用

本文件只定义未来检查者如何得到应有集合，本轮不计算真实集合。注册绑定的原source_geometry、updated_proposal_final_v3、bridge_proposal_v3及B46规则是根；作者catalog、counts、passed布尔值、stage清单或其自签seal均不是根。

## 先于catalog的证明义务

检查者维护一条有向无环的**完整性义务图**。节点身份是(注册SHA、规则ID、输入/父义务身份、确定上下文)。节点的期望输出由以下规则独立导出；产出流只是待比较对象。必须先核父义务的全量映射、范围分割与确定顺序，才把它的对象作为子义务的全集。一个hash匹配或父节点自报complete不足。节点不允许直接或间接依赖自己的结果/catalog；拓扑遍历遇环、未证明父节点、缺规则/字段/枚举分支立即UNPROVEN_UPSTREAM，不能把缺少值当空集合。

将“结构齐套”和“后续物理/配对通过”分开，避免循环。例如枚举全部K面只要求构造追溯齐套，不依赖K自交树已经通过；之后自交、拓扑及误差是附加验收义务，不反过来授权面清单的来源。

|层|独立完整性规则及有序输出|禁止依赖|
|---|---|---|
|I0 输入身份|读取固定SHA原文件后按其全部字段枚举：source object键排序、各triangle保存索引；proposal plates保存插入次序/parts保存顺序及每个feet/source_pieces；bridge保存surfaces经原整数ID排序与固定四侧。核每个源索引有效、无重复身份、3863/4/87/12/1840及18只是附加核对，不代替逐条输入覆盖|任何作者输出目录或表counts|
|I1 参数原料|从I0的所有U_i三条边，随后R四边、P对角，按原代码顺序建立非零segment列表；R极值仅由所有原local_tw求。保留零长源在0D义务，不偷删来源。四侧全部端点按B46映到R，双Z参考不合并|parameter_segment_pair_coverage|
|I2 参数节点/原子/h|用I1每对原边完整交与共线/T点定义闭分割，逐原边全部节点排序、DCEL全部有向边各一次、B46规范环/洞归属/所有耳候选及确定删除序列核对。最后三点输出也必须纳入，即使旧h_ear_sequence没有单独emit最后耳。核每个节点全部闭U包含者、min原整数ID高度、每atom正域和边/点全集；按原atom顺序、每耳输出顺序得到patch 0..n−1及图号|独立h配对树、world_chart自报count或patch catalog自身|
|I3 原场资格与有限构造|I0完整四板域、全部source/目标/足/已核I2共同表示→原边界切分、最高层交叉、每subpoly候选/owner/源身份、全部cell→原role/field/H分组、完整合并边环、固定精确剖分、外墙/全部足壁、nomination全表。按冻结Representation生成顺序列全face plan与按repr(key)排序的V；精确核每个计划项到finite_faces/vertices一对一；输入/候选/跳过原因须全量而不是只核已输出面|K pair树、拓扑结果作为构造全集根|
|I4 映射与虚拟面|每region每member×全部其face_plan_indices的闭交，正域全部三角按原精确规则输出；side/foot_side单列。所有12足完整边界实际lower节点→完整虚拟剖分，全部attachment×virtual三角交，核正域/零域每个分支。序列严格按冻结嵌套循环，得到R.maps及R.virtual；不能由mappings表行数定义全集|partition_pairs或role_partition_pairs的complete|
|I5 角色片区|由I0/I2/I3/I4按下文RP各子族完整嵌套笛卡尔枚举与精确clip/固定三角分解得pieces；全部测试候选及跳过条件可独立判定。对18侧全部patch/原板/outline交点得到完整knots，所有相邻非空interval都分类，再形成两band三角；不从role_mapping有无某tag推定应有tag|role_partition_pairs/catalog及其passed字段|

这些是明确的未来验收义务，不是宣称B48已具齐套证据。若现有记录不足证明某层，未来adapter须补完整过程证据/独立核算法，或检查者从固定根独立求出完整集合；不能省掉该门。新增证明计算、索引和字节仍计原预算，不能另开免费重算额度。本轮只用literal义务图核定义，不调用生产构造。

## 六处调用：身份、根、顺序、空调用

每个scope key为`[call_site_id, context_tuple]`，完整值以typed结构比较，不拼接字符串猜测身份。static_audit.json绑定六处源SHA/行；以下ID固定。scope序号按本逻辑表的独立期望序列从0递增；hash仅是身份的字节引用。

|调用ID / 表|独立应有scope与次序|root_left/right及self|闭合父义务|
|---|---|---|---|
|PA / parameter_segment_pair_coverage|恰好1个，context=["parameter_arrangement"]，即使无segment也有scope|I1非零segment的旧整数列表索引i；box按原参数端点；原`sorted(boxes,key=tuple(sum(v) for v in box))`稳定排序，ties保持I1原i顺序。两侧同列，self=true|I0、I1|
|HP / independent_h_partition_pairs|恰好1个，context=["h_partition"]|I2的完整patch id按patch构造插入顺序，两侧相同，box为原uv三角，self=true|I2结构齐套（不要求此树先通过）|
|FP / partition_pairs|按I3 face序列逐个选role不为side/foot_side的面；每面1个context=[face_id]；未选的两role有明确排除规则|I4中face_id匹配的全部R.maps，保持R.maps顺序，root为该局部列索引0..m−1，两侧相同，box取image_uv_vertices，self=true|I3、I4，且面role不能由catalog任选|
|KS / K_pair_coverage|恰好1个，context=["finite_self"]|I3完整R.faces索引0..F−1，box为同一V32表组成的simulated三角，两侧同列，self=true|I3完整faces与存储绑定|
|KO / K_source_pair_coverage|恰好1个，context=["finite_original"]|左I3全face索引，右I0原source按load_inventory顺序的索引0..3862；box分别V32/原xyz，self=false|I0、I3|
|RP / role_partition_pairs|下列四子族按原worker调度顺序连接成一个应有序列；每项即使pieces=[]也有scope|两侧都为该项独立I5 pieces局部索引0..m−1，box为piece原2D域，self=true|I0–I5中该子族真正依赖的完整父节点|

RP子族的独立枚举不能由产生过的tag集合反推：

1. **original_U**：I0全部bridge surfaces原整数ID升序，每项lower再upper。context=["original_U", surface_id, role]，旧tag=`original_U.<id>.<role>`。对每原U，按I2所有patch顺序做U∩patch，再P到世界；对surface_faces(role)全部面做闭交，正域固定三角分解后P逆映回U；枚举次序与原check_coherent.original_references一致。surface_faces(upper)=I3 inner1 upper；lower=I3 inner1 lower后接I4 inner1 virtual，均保持各自顺序。pieces是这些uv片的全部有序列，不是现存role rows。
2. **completion**：I2按每patch顺序、按全部旧T升序逐一convex_subtract得到的完整Q正域序列；每q lower再upper。context=["completion", q_id, role]，旧tag=q_id+role。独立与全部surface_faces(role)交，固定三角分解得pieces。Q为空时该子族0调用，必须由完整L−全部旧闭T的Q空证据证明；缺completion_target表不意味着Q空。
3. **exterior_band**：I5在四侧left/right/start/end各原段顺序、所有完整knots相邻interval、固定inds=(0,1,2)再(0,2,3)枚举band。仅location=0（原outline边界）调用，location=1内部有证明排除，location<0失败。对每band先star后simulated，context=["exterior_band", side,index,interval,inds,storage_stage]；旧tag由同原rid+stage精确格式。全部I3 inner1 side面按序，核共面及闭交，保存每个正面积hit polygon（此处原代码不再三角化）；两侧根仍局部pieces索引。不能按作者external flag自签。
4. **thickness**：I0 parts保存顺序，各I3该part全部upper面按face顺序；然后I0 feet字典建立顺序，各I4属于该foot的全部virtual按序作为upper。每个upper必1项，context=["thickness", "plate"或"foot", owner_id, upper_face_id]，旧tag=`thickness.`+upper.id。plate下候选=同part I3 lower后接I4 virtual；foot下候选=同foot I3 foot_sole。按全部候选原序做闭交，每个正面积q polygon形成piece；零交有独立判据，不依赖已有thickness_pair行。父身份包括upper对象，不因两上下ID文字相同混并。

原空根pair_tree内部不emit，不代表调用可省：EP1.1 catalog必须有scope_begin(root=[]，独立empty理由)，随后scope_end(rows=0，frontier空)。若域本应正面积而pieces空，表示层仍可识别空调用，但数学完整性门判失败。缺整个scope即使其它hash全对，也在expected/observed lockstep中失败。未达到的后续scope可记未执行，不能全局complete。

## 全表、全阶段与原始emit事件齐套

注册预期集合为固定66表和固定29阶段，不能由最终结果自行选择。即使某表本配置没有适用输出，也必须有独立期望空的manifest/seal。比如coherent对象存在时旧bridge_side_correspondence分支静态不执行，其空理由绑定该分支和本注册配置；“无文件”不是空证据。

非pair-tree六表之外的所有表（包含minimum_distance_pairs/thickness_pair）只有一个NONPAIR_ALL scope，不把表名含pair误当树。其应有行通过**源级事件义务**枚举：static_audit的79个emit_site + 其函数调用栈身份 + 每层循环iteration key + 条件分支判据；函数输入集合先按I0–I5齐套，严格按冻结源表达式/纯函数语义求每个分支及发射值。所有终止/未定义分支均失败，不用空流兜底。检查者不得导入作者生产代码充作独立实现；规范引用其固定语义，不将其执行日志当证明。完整payload逐项对照该事件义务，漏一行/整表/阶段都会缺预期事件。最后只有预期流与观测流共同EOF、全部阶段数学门成立才允许complete。

函数内未直接emit的命名对象（原子、region、virtual、gap origin、side knots、error domain等）同样由对应父义务的确定生成语义建立独立命名域，写入有界alias sidecar；不能因为暂时没专门主表就随意找同名行。原生产中的选择/ear/clip等算法没有更改；真正实现完整独立事件枚举及所需额外证明仍是未来工作。
