# EP1.1：旧JSON值等价域与准确五字段哈希

本修订覆盖B53“恢复原Python值”的歧义。正确等式为：

`DecodeNew(FactorAndEncode(x)) == Π_old(x)`。

右边是旧Evidence.emit加入默认字段之后，旧`json.JSONEncoder(default=Evidence.encode, allow_nan=False, separators=(',',':'))`输出经无重复key的JSON解析后的值。不是Python对象身份，也不要求旧文件空白/键序字节相同。原整数/有限binary64/布尔类型严格区分（True不等于1）；float以binary64 hex及负零区分。数学字段沿原约定将分子/分母字符串解释为有理数；投影不更改其数值、不把原参考替换成共同场。

## Π_old 的准确域

|原Python输入|旧JSON解析值与限制|
|---|---|
|None / bool / int / str|分别null/bool/整数/string；int与bool按真实类型区分。遵守原2048位资源门，不把超位值变字符串绕过|
|有限float|原CPython3.9.6 JSON有限数字，parse后同一binary64（含-0.0）；NaN/±Infinity旧allow_nan=False即拒绝|
|Fraction|旧encode精确为`[str(numerator), str(denominator)]`。分子/分母约分后为Python Fraction自身的规范值，分母正；两者≤2048位。它与原来就有的同样两字符串list在**旧JSON值域**不可区分，EP1.1不声称恢复该Python类型身份|
|tuple / list|保持元素次序，递归投影成JSON array。tuple由JSONEncoder原生处理（encode中tuple分支通常无需调用），旧JSON值都为list|
|set|严格执行冻结encode的`sorted(x)`，然后递归投影所得list；比较采用原Python3.9元素比较语义，不能按新canonical字符串排序。不可比较混合集合产生TypeError，旧编码不支持；不改变比较或去重规则。若distinct元素投影后同值，列表仍保留原sorted中的每个元素，不能二次set化|
|dict|保持原JSON支持key语义：str直接，int/float/bool/None转JSON key字符串（例如1→"1"、None→"null"、True→"true"）；值递归投影。非有限key旧拒绝；tuple/其它key旧不支持。新canonical只是对投影后的字符串key排序|
|其它类型/循环引用|frozenset、bytes、complex、自定义对象没有旧default支持；循环不能JSON化。明确拒绝，不给猜测adapter|

重要域限制：旧dict允许不同Python key投影成相同JSON key，如1与"1"。旧JSON文本可能有duplicate key，默认解析可能覆盖一个值；EP1.1为保留身份明确**拒绝这一冲突**（SCHEMA_CONFLICT），而不是宣称它可无损恢复。这是编码失败边界，不改数学或删数据。字面`$q`等原字符串key不再冲突，因新codec对所有JSON节点使用同一种外层类型标签。

## 新typed JSON AST（只编码Π_old的值）

闭合形式：`["null"]`；`["bool",b]`；`["int",十进制规范字符串]`；`["f64",float.hex字符串]`；`["str",s]`；`["list",[各子节点]]`；`["dict",[[key字符串,子节点],...]]`，dict pair按key码点严格递增且无重复。拒绝额外槽位、未知tag、类型错误、非规范整数前导零/负零、非有限float及hex重编码不一致。这里分数已经是旧式两字符串array，因此不再有单独$q标签，也没有原tuple/set恢复的虚假要求。输入码点/JSON escape遵CPython3.9规范ascii canonical，允许原字面保留字而不与标签冲突。

Factor只从Π_old记录删除那五恒同字段，其余整个值树进typed payload；binding保存五字段的同类typed值。Expand把decoded payload与decoded binding不重键地合并。字段集、数组长度和顺序、所有scalar类型和值均须与Π_old记录匹配。这是静态可证明的逐节点归纳：Π_old先消除原容器类型差异；typed Encode/Decode对JSON值树互逆；删除/补回已核恒同且键域不交的五字段互逆。

测试的旧参考端必须独立调用本机标准库JSONEncoder配上**单独写的旧default语义**，再parse，而不是用新Decode当作旧标准。本轮literal覆盖Fraction、tuple、set、nested、numeric dict keys、$字面键、负零、旧不支持类型和投影key冲突；没有读取真实生产表。

## 行SHA只覆盖五字段

行对象恰好六键：seq、scope、meta、previous、payload、sha256。先取**恰好五个非sha256字段**构成object：`{"seq":...,"scope":...,"meta":...,"previous":...,"payload":...}`。计算`SHA256(canonical(unsigned_object))`；sha256字段自身不参加，LF也不参加这个行摘要。canonical为ensure_ascii=true、sort_keys=true、separators=(',',':')、allow_nan=false；string输出ASCII字节，无空白/LF。完整六键行另加LF进入文件SHA/字节账。seq必须真实int≥1（bool拒绝）；scope/meta/previous均64字符小写hex。

解析器拒绝duplicate key、额外key、缺key、非canonical字节；payload是typed值树，必须decode成不含五提升键的object。meta绑定完整descriptor canonical摘要；scope绑定独立应有调用及descriptor D；previous绑定上一行sha或首行64个0。篡改五字段中任意一项都必须使原sha失效；恶意重算hash仍须过独立scope/引用/数学门，hash不替代这些门。

新typed AST与sidecar增加开销，本轮不宣称比B53原型更省。所有额外字节仍计单逻辑记录4MiB、表256MiB、全包2GiB；上界或元数据分摊不足就停止。精简重复五字段的方向保留，不用丢类型/见证換容量。
