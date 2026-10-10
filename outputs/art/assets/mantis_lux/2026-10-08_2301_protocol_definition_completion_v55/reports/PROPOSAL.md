# B55 EP1.1：独立全集、引用和值域定义补全

本轮完成P36所派五类六处定义补全，提交P→C复核；**尚未宣称定义已获独立通过，更没有生产许可**。原B53完整保留，以下明确条款覆盖其对应歧义。方向、构造、物理/20+80/100µm标准和旧额度均未改变。

|C2251缺项|本修订具体定义|证据及限制|
|---|---|---|
|scope_expectation|I0–I5无环完整性义务；逐一绑定六调用PA/HP/FP/KS/KO/RP，RP拆四个明确子族；root顺序、完整上游、空调用、66表和29阶段共同EOF|SCOPES_AND_COMPLETENESS.md；literal漏整scope/表/阶段、未证明父和循环拒绝。未求真实期望集合|
|typed_cross_reference_grammar|66表、79emit-site、逐字段namespace/形状/基数；每个旧JSON节点另有origin对独立事件义务的总覆盖；多形reference按caller/kind选择，非同名搜索；前向最终有序join|reference_map_66.json、REFERENCES.md；错域/上下文/基数/歧义/缺目标反例。生产adapter未实现|
|fraction_equivalence_domain|等价对象是旧JSON解析值Π_old；准确Fraction→两字符串、tuple→list、set→旧sorted，数值key规则及冲突拒绝；新typed AST编码Π_old|EQUIVALENCE_AND_HASH.md；独立标准库旧default对照含C的Fraction反例，非新codec自比|
|row_hash_wording|恰好seq/scope/meta/previous/payload五字段canonical object，sha256自身与LF不参加行摘要|schema.json及五字段实例，五项逐项篡改均拒绝|
|stream_order|每表scope连续、独立期望次序、begin/end包括空scope、关闭不重开；非树表单scope；前向/跨表/期望域用计入原预算的有限外排索引|STREAM_AND_MARKER.md；交错/重开/孤儿/乱序/索引超界反例。无大型外排实现|
|pre_marker_read|marker前可原始字节流SHA和控制元数据身份核对；不得解释生产几何。创建即消费，fsync文件及目录后才可解析/构造，再核解释字节SHA防TOCTOU|STREAM_AND_MARKER.md；前hash允许、前parse/solve拒绝、未durable拒绝、损坏/历史消费不二跑。无真实生产marker|

实际静态绑定：38个P输入+合同=39固定引用，读取旧20脚本文本不导入；66表、79直接emit、6 pair_tree与29阶段，均明确枚举。新66表语义map另补physical_edges共同region字段及expected_M四侧key；初始builder源码保留以对应log01实际代码SHA，最终builder与JSON一致性在最终检查核对。

**99项literal检查通过、0失败**。合成只读新B55内literal/协议文件；没有生产几何打开或生产模块导入。实际命令、资源和代码SHA见VALIDATION.md及收据。

预算保持每record4MiB、表256MiB、总2GiB；row+sidecar共享单record限额，索引/期望/alias/归并临时额外消耗原表/总量，给出保守需求公式与拒绝门。新typed AST和sidecar可能增加体积；不能保证任何真实全树完成，不把旧前缀约80%冗余当节省承诺。

未来仍缺：全部实际adapter、独立生产完整性/数学leaf检查、有界producer/codec/索引、完整J/S/W+marker持久化/OS故障与真实资源实测。它们与本轮定义修订分开列在IMPLEMENTATION_REMAINS.md。C若发现同范围缺项，由P派B/C在新固定修订闭环，不逐轮要求A重复批准；设计/验收语义或新额度才交A。定义经C闭合后，一次把可实施合同和尚缺实现交A决定后续范围。
