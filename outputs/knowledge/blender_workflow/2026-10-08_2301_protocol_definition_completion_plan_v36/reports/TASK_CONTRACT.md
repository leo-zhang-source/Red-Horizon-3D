# P36：EP1五类六处定义补全，原B技术闭环

任务P36_PROTOCOL_DEFINITION_COMPLETION。原表面B 01a11a29-9f49-7192-bd0a-cb0fe370a73c自行定义具体协议、字段映射和合成检查；P规划/边界/派工，C 01a119ef-aef0-74e0-8cdd-26096f530faa独立核定义闭合。输出 outputs/art/assets/mantis_lux/2026-10-08_2301_protocol_definition_completion_v55。A明确即时授权及后续同范围技术闭环见A_TECHNICAL_REVISION_DIRECTION.md；固定输入SHA见data/inputs.json。旧B53/C/P34均只读，保留失败证据。本轮新生产numeric/model/Blender/render均0，旧B48/B41各1/1已用，不能新建真实生产marker或argv执行。主炮P35/B54不属本任务，不重复派。

## 要完成的具体缺项
逐条对应C2251 assessment，不以笼统“验证全部”代替定义：
1. 六处pair_tree调用分别写独立应出现scope/根的规范：所依赖的原输入或已独立证明齐套的上游、枚举顺序与身份、空域/空调用、root_left/right/self/context/来源、完整性门及依赖图。检查者不能用作者catalog自证应有全集；必须能识别遗漏整个scope/表/阶段以及循环自证。动态face/role/tag集合不能靠产出者自己的数量推断齐套。不读取真实桥域求这些实际集合，本轮给可执行规范/映射和小literal独立例子。
2. 对66逻辑表的derived_from/source/role等跨引用给闭合的逐字段目标命名空间/输入域、允许值形与基数、scope上下文/原ID解析、前向引用的最终门和空值规则。允许逐表sidecar或闭合通用语法，但须给66表完整对应，保留原payload，禁止临场猜字符串或任意同名目标；新增映射引用自身同样有完整性规则。
3. 明确等价域，给Fraction/tuple/set及其它原Evidence.encode支持值到旧JSON投影的准确规则，区分原Python值、旧JSON解析值和新typed值；对原支持与不支持/冲突值明确拒绝。原集合排序/身份等按原固定代码语义，不能改数学解释。不能只比较自身新编码前后而宣称旧值保持。
4. 行SHA准确覆盖seq/scope/meta/previous/payload五个非sha256字段的canonical字节，规范文本、机器schema和例子一致；sha256字段自身不参加。保留原所有payload及表binding，类型/空白/排序/重复key拒绝规则无歧义。
5. 明确scope连续流顺序及结束封存，或给计入原逻辑表/总量和内存预算的有限索引规则。预期scope证明与跨表解析也不能依赖无限set/多frontier；规定乱序、重新打开旧scope、孤儿和超预算时如何首败。具体实现方式由B选，不能通过换scope/物理分块重置256MiB表或2GiB总。
6. 明确marker之前仅允许只读流式固定文件哈希/授权与身份核对（若选择此顺序），实际生产几何解释/构造/求解必须在持久一次marker之后；或选择另一自洽顺序并明示失败消费策略。规范、状态机、正反例统一，准备cache不授权、存在/损坏marker不能二跑。旧not_issued与原证据不倒改。

## 继承、不新增及验收
继承P34/EP1的完整payload/left-right/分类/推导树/数学见证、原20+80/100µm和全部物理标准；原计数2048位、record4MiB、逻辑表256MiB、全包2GiB、全局4MiB、1680/1740/1800秒及6/8GiB不变。每表内metadata预留从原表量扣，所有索引/映射/catalog/日志/临时计入原界。新规则若带来额外需求，更新静态预算账与拒绝条件，不承诺极值可全部装入。前缀约80%冗余不证明未来整树可完成。禁止删配对、删见证、抽样、放宽阈值或更换几何构造。

仅需定义与小型静态/合成证据闭合，不要求本轮完成66生产adapter、真实数学leaf独检、有界生产producer/writer、J/S/W/OS故障；这些应继续列出尚缺实现及未来验收门。方案可检验不等于生产就绪或数值执行授权。
以C已有literal反例及独立新增正反例检查：整个scope/根/表/阶段遗漏仍hash自洽时必须拒绝；上游齐套不足或循环自证；跨表歧义/错域/错基数；空调用遗漏；旧分数/tuple/set投影；准确五字段hash篡改；scope乱序/索引界；marker前仅hash与生产解释的分界。反例要由声明规范推出可判定失败，不以检测某个硬编码案例替代通用定义。

合成只用独立literal，不读/重编码实际桥表、不导入执行生产模块、不计算真实几何。静态只读原20脚本文本/固定文档/注册字段可用；代码/规范实现由B决定。每命令journal新日志≤300秒/1GiB树，合成产物总≤64MiB，有限监控且不声称不支持的OS内存硬钳制；记录实际runtime/代码SHA、时长/采样与限制。普通fixture失败保留原件和新尝试日志，最多三轮局部修正，不能无限试验或重置旧额度。

## 固定交付与闭环
交SPEC/PLAN/state、PROPOSAL/六缺项逐条回应、完整新schema/66表引用映射/六scope独立期望规则、等价域、顺序/marker协议、预算影响、正反例代码/结果、尚缺生产实施和验收清单、registry_metadata与fixed_handoff（明示files与external_inputs或inputs字段）。P核固定包→C独立核定义。普通同范围定义/接口缺项由P直接派原B在新修订中处理→C复验，不逐轮再找A批文；出现设计/验收语义改变或需要新增生产/模型预算，才带具体可审结果交A。C确认定义闭合后，将具体可实施协议和仍缺的实现一次交A决定后续范围。本任务本身不给生产许可。
