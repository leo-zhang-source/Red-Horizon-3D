# EP1.1：66表引用域、形状与齐套解析

`data/reference_map_66.json`是66表完整对应表，包含79个固定emit-site的SHA/位置/表达式及逐字段规则；不使用字段名关键词猜引用。以下规定其闭合通用语法、namespace和未单列字面值的来源。原payload不改、不加sidecar字段。

## 闭合身份与sidecar

每个逻辑行配一个reference sidecar，key为(table_id,seq,row_sha)，内容包括emit_site、完整调用栈/循环iteration上下文、`origin`及`semantic_refs`。所有context均须在SCOPES的独立事件义务中存在，不能由行自己制造。`origin`对旧JSON投影后的**每个容器、key和scalar路径**恰好一项，目标为`[obligation_id, emit_site, invocation_key, old_payload_pointer]`，cardinality=1，shape/value须逐项等于检查者从已证明父义务求出的期望记录。无未分类路径、无额外路径、不允许删空list/dict节点。所有新sidecar项自身以有界grammar解析并随表seal绑定。

这条统一origin规则为66表补全未列字段和嵌套原对象的来源，不把所有字符串强解为ID；数学系数/常量/说明文本也按原事件逐值保留。它不接受“作者提供一个同值对象”作期望，必须来自I0根及独立闭合事件图。未实现该事件核验时只能报unverified，不能因为主表有hash就完成。

`semantic_refs`按machine map命中每个路径恰好一次（允许同一/id同时有行声明与一个明确原域alias，这两类标记分开）；条目含path、namespace、owner_context、target_key、target_projection_sha。每个目标必须命中该namespace及context下**恰好一个独立声明**。禁止全局按字符串找first match；zero/multiple均失败。目标声明来自根输入或已核结构对象全集，另附其主表行定位或输入SHA/RFC6901指针；无对应主表的派生对象用独立alias定义，不伪造主表。

单行sidecar和row合计仍≤4MiB；所有sidecar/index/catalog与主行同计其逻辑表256MiB和全包2GiB，不开第67个免费逻辑表。owner_context必须由事件义务给出，不得由同名值任选；namespace之间即使目标字面值相同也不互换。

## 路径、形状和基数

路径为旧JSON值域的RFC6901，`*`仅匹配一层数组元素或dict value，`@key`匹配该dict的原key；没有递归通配。匹配外层为空时该规则0项，但外层形状/是否可空仍由独立事件与origin核对。形状：one=一个该域标量；nullable=该域标量或恰好null（仅原事件也为null）；+=按原序非空list；*=按原序可空list；two/three/one_list=精确2/3/1个；tuple5=精确5个整数的EAR_OCCURRENCE；key=一个投影后的字符串map key；inline=固定输入子对象的完整旧JSON投影而非自由dict。

optional、optional_list、two_optional、inline_optional、must_null_optional：只在独立确定的emit-site/原分支确实省略时可缺，若存在分别遵one/*/two/inline/null；不能用“optional”跳过应有字段。must_null恰好null；empty恰好[]，不等于null或缺失。dictionary_only用于weights为字典的原分支；普通矩阵分支没有key引用，全部坐标仍origin核对。common_region_only仅field[0]严格为'common_region'时把field[1]解析为K_REGION，其它field为原数值向量，不能按近似形状猜。

每个列表元素引用cardinality始终1；列表本身的有序全集、重复保留与数量须等于独立原事件。例如owner列表必须是全部包含者，不只是其中某个合法ID。配对children在split节点必须精确两个，叶必须没有；left/right非空只适用于树节点，空根是scope事件而不是伪造空节点。

## 命名空间（所有注册名称闭合）

|域|来源、值形、唯一键与上下文|
|---|---|
|SOURCE_OBJECT / INPUT_TRIANGLE_INDEX / INPUT_POLYGON_INDEX / INPUT_VERTEX_INDEX|I0 source文件对象名string；在该object下保存triangle整数索引、triangle的polygon_index原整数值、vertex_indices各整数（范围为该object vertices）。polygon_index绑定原triangle字段，不假设有独立polygon数组|
|SOURCE / SOURCE_INDEX / SOURCE_SHEET|SOURCE为qualify.source_id同语义的object+'.triangle.%06d'%index string，唯一声明由全部object/triangle键得；SOURCE_INDEX为load_inventory全序0起整数；SOURCE_SHEET由同object精确共享3D边连通及旧union顺序生成的sheet string。sheet完整连通先核，不只认字符串|
|PART / FOOT / BRIDGE_SURFACE|分别I0 proposal全部part.id、其全部foot.id（string），bridge全部整数surface.id；上下文为原输入SHA与owner关系，重复id视输入身份错误，不能最后覆盖|
|INPUT_SOURCE_SELECTOR|inline `source_object`和`triangle_index`联合必须选中同一个SOURCE，整个s.source其它字段也与固定input pointer一致；不能拆成两个各自合法却不配对的引用|
|INPUT_SIDE_RECORD / SIDE_ENUM / INPUT_SIDE_INDEX|四侧枚举left/right/start/end，保存段索引0起，side为context不可丢；整raw/source段对象逐字段匹配原bridge boundary_curves[side].segments[index]。旧source字段若嵌在physical_edges，side/index从独立emit事件绑定|
|CHART|固定原图0/1整数，root corners及B46对角不变|
|PARAMETER_SEGMENT / PARAMETER_SEGMENT_INDEX / PARAMETER_OR_SIDE_ENDPOINT|I1完整'U.i.k'、'R.k'、'P.diagonal' string，零长源亦有源声明；INDEX为非零segment原列表整数位置，root另有稳定box排序；OR_SIDE_ENDPOINT另含独立18段端点0/1的生成string，必须属于该域之一且按输入位置唯一|
|PARAMETER_ATOM / EAR_ATOM / EAR_RING / EAR_OCCURRENCE|I2完整DCEL canonical atom整数；EAR_ATOM由**调用栈上下文**决定参数atom还是有限common_region剖分局部outer序号，不能混用；ring=该调用outer0/规范洞1起；occurrence=[atom,ring,原index,virtual_bridge,direction]，按固定耳规则生成、删除不重编号，方向0/1。只在正确ear调用域内唯一|
|SOURCE_CORNER_OR_EDGE_INDEX / SOURCE_TYPE|该BRIDGE_SURFACE下原三顶点或三边索引0..2；此固定代码provenance类型0=顶点、1=边。其它类型不由名称猜，若未来代码需要必须另登记表变体|
|PATCH / PATCH_DECIMAL_KEY / K_REGION|I2按全部耳输出顺序的patch整数；DECIMAL_KEY为其无前导零十进制JSON key；K_REGION为所有patch在原保护barriers约束下连通分组得到的0起整数，完整partition核对后唯一|
|COMPLETION / Q_BOUNDARY_EDGE|COMPLETION为I2完整差域正片的completion.%06d string；Q_BOUNDARY_EDGE为L边、旧T边或completion闭环边的tuple来源所生成string，本代码真正发射仅L/completion分支，不能把任意同名T边视可用|
|ATLAS_CELL / QUALIFICATION_BOUNDARY|I3 part归属下完整切分cell id；BOUNDARY为全部near source/declared/common/foot域环边及适用bridge perimeter按冻结格式给出的string，必须在该part候选全集里，不能跨part找同名|
|TARGET / TARGET_ORIGIN|TARGET是所有reference构造事件的独立命名表；TARGET_ORIGIN按下面变体选择源域，不是自由union|
|FACE / FACE_INDEX / VERTEX_INDEX / VERTEX_DECIMAL_KEY|I3全face plan中的f.%06d string/0起整数alias，或排序后共享V表0起整数/十进制key；同域必须核字符串id与ordinal一一对应。不可只凭后缀数字制造对象|
|VIRTUAL_FACE / ATTACHMENT / FOOT_TOPOLOGY|I4全12足虚拟面string、I3被足覆盖的lower cell attachment string、每个FOOT唯一的attachment_topology string。virtual是内部表示，不混入FACE；必须有整足义务即使主表尚未写|
|UPPER_FACE / LOWER_FACE / INTERNAL_FACE|由当前独立paired_faces/内部体积调用上下文确定唯一域：plate upper=FACE，plate lower=FACE lower或VIRTUAL_FACE；foot upper=VIRTUAL_FACE、lower=FACE sole。INTERNAL_FACE=该上下文桥内band派生面或foot virtual；同字符串不能跨域自选|
|MAPPING / FACE_MAPPING_INDEX / ROLE_PIECE_INDEX|I4外部mapping string；某FP scope筛选的maps局部0起索引；某RP scope的独立pieces局部0起索引。局部索引必须绑定scope，不转成全局index|
|ORIGINAL_EDGE|由I2全部原支持边有序分类出的parameter.edge string；plate.expected类型则依I3上下文的原板接口独立域，选择由emit-site决定|
|ROLE_MAPPING / GEOMETRY_ERROR|I5角色映射emit事件身份及其生成ID；对应完整误差事件身份与ID。原ID可能在不同事件重复，身份仍是site+调用栈+iteration，不任意选同名目标|
|ERROR_DOMAIN / ERROR_REFERENCE / ROLE_REFERENCE / NOMINATION_TARGET|按下文caller判别式解析，不能通过startswith猜一个全局对象|
|COMPONENT_INDEX|对I3全部有限面精确共享有向边连通的独立组件序列（从最小未访问face开始）0起整数；拓扑4实体/正体积另验，不能由topology表条数生成域|
|ALLOWED_SEGMENT_INDEX|当前subset调用的原allowed_segments完整列表0起索引，intervals及union_trace必须引用同一列表；不可当几何点/face索引|
|TREE_PATH|当前唯一scope内的p/p0/p1等原路径；split的两个children是有定义的前向节点义务，只能在同scope解析，不允许跨scope同名p；根p唯一，最长路径沿原树界|
|PHYSICAL_LAYER / FACE_ROLE / VERTEX_LAYER|PHYSICAL_LAYER lower/upper；FACE_ROLE lower/upper/side/foot_sole/foot_side；VERTEX_LAYER lower/upper或由具体FOOT声明生成的sole:foot_id。合法枚举仍须等于当前原事件的期望值|
|TARGET_ROLE / SURFACE_ROLE|TARGET_ROLE lower/upper/sole/internal_attachment；SURFACE_ROLE为B46固定15角色枚举，counts key与role_mapping同域，completion二角色只有独立Q确空时可不出现|
|PARTITION_TAG|与六scope规范RP context一一对应的原tag string；枚举来源是独立scope义务，不是已有role字段集合|
|STORAGE_STAGE|star/simulated，顺序按固定exterior-band调用|
|MODEL_PARENT|本数值阶段仅null，不能假装有Blender parent|
|FIXED_SPEC_SHA / INPUT_TOPOLOGY_BINDINGS|注册固定EXPECTED_M_DERIVATION文档SHA；参数topology_source_refs完整inline值，其每路径/SHA/指针逐项核注册和原输入声明，不能改指向自身result|

### 多形origin/reference闭合分支

references及reference_coverage的TARGET_ORIGIN由reference.kind确定（coverage先以reference_id唯一定位独立TARGET，再读该目标kind）：plate_declared→I0 part/source_pieces索引的declared base；foot_sole/foot_internal_attachment→FOOT；bridge→BRIDGE_SURFACE的bridge.%04d alias；bridge_common→PATCH的common.%06d alias；gap_extension→该I3 cell“无任何声明owner”分支产生的gap origin。gap允许前向引用尚未写出的atlas_cells行，但其独立cell义务已确定，最终必须有对应主行。未知kind拒绝，不落到字符串同名搜索。

ROLE_REFERENCE依调用栈：original_references→固定BRIDGE_SURFACE+lower/upper的bridge.orig alias；completions→COMPLETION+role；side_roles→INPUT_SIDE segment；nonbridge_roles外部mapping→TARGET，wall→该FACE的original_wall派生目标，virtual→FOOT。NOMINATION_TARGET仅choose_nomination在已证inner1+lower/upper+L内分支可为固定B46.common_G（指向已证明I2共同场义务），其余必须是该key全部提名TARGET中按旧规则选中的唯一值。

ERROR_DOMAIN由Representation.bound的**真实调用义务**决定：mapping内部→MAPPING；mapping墙→FACE.wall域；internal_mapping→attachment_mapping事件；BridgeChecker.error→ROLE_MAPPING事件（可能前向）；side_roles曲线/竖带→段、角色、interval和inds的派生域；原板interface bound→同band域加被完整枚举的TARGET。ERROR_REFERENCE与该caller配套为TARGET、wall_target派生墙目标、上述ROLE_REFERENCE或具体side段；没有不带caller的开放union。所有派生域保存其精确参数闭域与父声明，且与bound中的controls/basis及原20+80/100µm一致，不能为了找得到string补造目标。

### 共同字段与默认derived_from

/id是每个旧emit事件的原ID声明，重复原ID由site+context+seq区分，不能要求旧全表id唯一。对机器表显式列出/id目标的情况，另核其独立源alias等值；两项不是循环证明。

Evidence.emit原setdefault的derived_from严格依“原record已有字段→使用该字段；否则reference_ids存在→其原值；否则source_ids存在→其原值；否则id原值”。显式字段按66表映射，expected_M为inline参数绑定，completion为精确P/h_patch/owner字典，references/role_mapping按上文判别。缺省copy分支逐元素继承其原reference/source域；最后id回退只标`legacy_self_label`，值必须等于本行原id，不作为独立来源或完整性证明。**不得把self-label当作已证上游，从而形成循环。** 其真实来源仍由origin事件义务绑定I0–I5。

五提升字段必须与表binding逐值相同，input_path/sha/authoritative_inputs从注册固定源清单逐项查；json_pointer严格指该输入值域，空串表示根。binding.status仍原pending，不是验收状态。

## 前向引用、索引与终态

旧发射顺序存在前向引用（declared_sources.derived_ids、error_bounds→稍后role_mapping、gap→稍后cell等）。先登记一个“待比较引用义务”，不能临时接受作者自造target；独立命名域已给出目标身份/值和预计主行。最终必须恰好一个实际主声明且值一致，不存在就FAIL_UNRESOLVED_REFERENCE。sidecar本身若漏某必需ref、增加虚假ref、改namespace/context、错基数、含未解析循环，均失败。

使用有界磁盘索引而非无限set，具体文件与预算见STREAM_AND_MARKER.md。前向义务和声明在最终有序join前均不算通过；所有66表共同到达expected EOF、完整stage全集且join无缺失/多义才可seal complete。prefix可以留下未决列表/精确偏移，不能让未执行阶段的引用被当空或默认null。
