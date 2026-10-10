# 表、scope、行与完整性合同 EP1

## 1. 唯一编码与字段恢复

UTF-8兼容的ASCII canonical JSON：键按Unicode码点排序；ensure_ascii=true；无空格；禁止NaN/Infinity；每行一个LF；拒绝重复JSON key与非规范编码。普通int按十进制（绝对值位数≤2048）。有理数保留约分后的有符号分子、正分母，编码`{"$q":["num","den"]}`，两者≤2048位；不得用float代替。binary64原值编码`{"$f64":"float.hex()"}`，保留负零，解码恢复原位值，不能据此把原源值更换为新参考。普通映射禁保留前缀$；遇到冲突应SCHEMA_UNSUPPORTED停，不猜测/丢字段。列表顺序和原字符串逐码点不变，tuple仅按旧JSON语义解为list。

五个提升字段严格为 authoritative_inputs / input_path / input_sha256 / json_pointer / status。descriptor含version、logical_table、registration_sha256、schema_sha256和binding。`D=SHA256(canonical(descriptor))`。binding必须在该逻辑表逐行完全相等；非恒同则拒绝，不悄悄套首行值，不新开同名分表规避预算。数学状态/分类等原payload字段仍每行保留；提升的status是原pending_independent_review，不是完成标志。

每行严格含seq（全表从1连续）、scope（scope descriptor SHA）、meta=D、previous（上一行hash，首行64个0）、payload（删除且仅删除那五字段后的完整旧行）、sha256。hash是前六字段canonical字节的SHA；整行含hash和LF也进入文件SHA和字节账。禁止payload重新声明五字段；原id、derived_from、left/right、kind、children、axis/boxes/evidence等均原样保留。

解码先核行/descriptor/scope/注册绑定，然后`expand(row)=decode(payload) ∪ decode(binding)`，两键域不交。投影删除五字段与并回常量互逆：对任意满足恒同条件的旧记录x，有expand(factor(x))=x（旧JSON值语义；不承诺旧空格/键顺序字节相同）。数组顺序、整数/分数及来源字符串无损；元数据哈希不是替代数据。原参考字节SHA仍指原文件，不指重编码值。

## 2. scope与重复原ID

六处pair_tree调用可执行多次，旧id=p在不同face/role中重复。不得仅用原id作为全表主键。每次调用开始前生成一个scope descriptor：表描述符meta=D、逻辑表、连续scope序号、调用脚本SHA/静态位置、调用上下文完整值（如face_id/role）、输入/算法schema SHA、完整有序root_left/root_right、self_pairs、原box来源及有序来源refs。scope SHA由完整canonical内容给出；table metadata/catalog保存完整内容和SHA。scope序号禁止重复，同一内容也保留调用身份。

scope尚未预知，不能倒改D；catalog为追加的有界metadata流，行引用各scope SHA，最终seal绑定catalog文件SHA/字节/计数。每scope写入必须先预占表metadata累计份额；scope对应数据行发出前须完整写入并flush。完整性checker先读scope catalog，或逐scope流读，禁止悬空引用。非树表也用scope记录产出阶段与源字段规范，不凭空要求其id具有树语义。由scope+原id唯一定位树节点；seq唯一定位所有行。

本轮fixture以scope.1表示已注入的玩具scope，**原型未实现catalog落盘/来源谓词插件**；这是一项明确未来实现义务，而不是声称其合成已验证。

## 3. 完整树不是行数

对每scope按原root有序序列从p建立frontier。节点引用必须唯一、有父、恰好一次；父在前、子id严格p0/p1，完整parent由路径前缀唯一得出。split_left/right保留原中点切法及较长侧优先规则，逐元素核子left/right等于父的两个连续半列；顺序、重复身份（若输入允许）不可用set消去。两子笛卡尔域不交且并回父域。根中原IDs/boxes和顺序须从绑定上游完整证据复核，不靠自身声称。

叶分类不能只认kind：self_diagonal_or_reversed须在self模式且两侧单元素、原身份序关系满足；excluded必须核原axis、全部left/right exact AABB和严格分离见证；tested必须单对并用该scope登记的完整数学谓词重验evidence。保留原判断先后，禁止把失败谓词更名excluded。数组hash不能代替全列，叶成功数量不能代替闭合frontier。root空域需显式empty scope及上游空域证明，不能完全无记录。

多根、多表、跨行derived_from/source/role引用均需唯一解析至登记输入或其他已封存scope/行ID；前向引用在seal前必须解析，无来源标签不视为通过。树closed条件为所有预期scope具完整根、frontier空、无孤儿/重复/未声明scope、所有leaf数学成立。失败前缀允许frontier非空，但只能标prefix、列未完成scope/阶段；不能提升为complete。

## 4. 哈希闭合与中断

registration绑定schema/scripts/runtime/input清单SHA。D绑定registration和原source SHA；scope绑定D、调用和完整根；行绑定D/scope/seq/前hash/payload；table seal绑定D、catalog SHA、行文件SHA/完整行数/committed_bytes/末行hash、scope完成与frontier摘要；结果绑定全部table seal，worker receipt绑定结果，supervisor prepared绑定worker，外层观察绑定supervisor及其exit。

frontier不能仅保存摘要而声称可恢复内容：完整前缀与root足以确定它；若完整frontier序列超过metadata预算，则只保存固定错误码、前缀界及未完成阶段，明确“frontier未落盘，可只读重构；不可成功/续跑”。新运行不得从此恢复生产。

写入前reserve行/metadata/总量；写入后flush并记录完成偏移，最终fsync/close/hash。partial tail原样保留，不截断/覆盖；committed prefix只到上一次已确认LF偏移，hash仅对该prefix，physical_file_sha另含坏尾。下一轮只读识别，不自动补写。异常若连最终marker/receipt都写不齐，已有exclusive marker仍代表已消费，拒绝成功和第二次执行。
