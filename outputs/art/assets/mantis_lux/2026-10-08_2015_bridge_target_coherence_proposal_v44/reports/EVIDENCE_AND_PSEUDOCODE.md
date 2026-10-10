# 待批准规则的有限证据与伪码（不是实现脚本）

本文件只规定下次若获准执行需产生什么；没有生产target/参数数组、没有完整数值算法。保留B40/P22全部有限面/逆向覆盖/全点误差/3D/足/资源证书，并增加以下表。精确有理数延续`[numerator,positive_denominator]`，源binary64位值不重新显示舍入。

## 补充证据表

| 表 | 必须有的字段/检查意义 |
|---|---|
| frozen_bridge_reference | 1840原ID、input SHA/JSON pointer、完整T_i/bottom_vertices、local_tw配对、bottom_plane及原顶顶+3；原值全部保持 |
| parameter_atlas | R精确范围、全部U_i/来源、所有正原子域/边/点、多重标签、完整无漏覆盖证书；不能只面积相等 |
| canonical_chart | 固定四角、R/L对角、两仿射矩阵及有理逆、正Jacobian、共享边系数相同、边界完整像；输入ID/hash不来自生成K |
| auxiliary_height | 公共参数节点/所有候选b_i/选中最小原ID/值、完整相邻分段、确定剖分、h系数、各原候选与h残差；标签保留不等于默认为兼容 |
| physical_bridge_atlas | L一次计数；全部原T_i的inside/outside/overlap关系；Q正域与边/点缺项账本；完整双向覆盖与无重叠证明 |
| completion_targets | 新ID、正域、lower/upper角色、W图及h图/原U_i来源、仿射场/顶+3、边界曲线、旧target_ids只作来源而不改其域/值 |
| original_reference_correspondence | 每原U_i→T_i的A_i、完整原S_i、U_i→共同P/h→K的有序正像；L外旧参考不能丢；参考覆盖与L物理一次计数分账 |
| side_reference_correspondence | 全18原C_j、s/a/b/length原值、每侧首末规范化公式、原breakpoint顺序、共同边轨迹、原/新参数全区间证书、所有旧Z残差 |
| interface_compatibility | 旧–旧/旧–Q/Q–Q/桥–18段/18段–板/足关系，完整公共边参数、所有带标签原曲线、唯一共同G/K、整边系数和三维误差、真实保护边身份 |
| error_ledger | 对每一原S及新增S_Q的完整分域Bernstein向量，P−A横向位移+h−b高度差+候选剖分误差总计≤20µm；64+32≤80，总≤100；actual字段null/unverified |
| first_failure | 第一个明确stage/check/精确域或边/原ID/双方字段/已完成块/未做阶段/资源/完整输入SHA；禁止以微小面积忽略或自动换构造 |

这些表是本轮JSON schema supplement中的字段规范，不含实例。旧S若重叠，原参考对应可以重叠约束同一K；这不允许物理L的atlas重复计面积。每个正物理域及每个原参考正域都有非零有序参数像；共享同一K不代表丢掉其原值。

## 唯一构造伪码

```text
verify all frozen inputs and rule/version hashes
retain every world reference T_i/B_i, local U_i, side C_j and old plate A_k
form parameter rectangle R from exact saved local_tw extents
prove complete parameter atlas, preserve all overlaps/edges/points
construct fixed two-chart affine P from R to saved local_boundary, prove homeomorphism
make exact conforming parameter subdivision, including P diagonal
for each parameter node:
    enumerate every covering U_i and its b_i(node)
    if none: STOP PARAMETER_ATLAS_INCOMPLETE
    auxiliary h(node) := value from lowest original integer ID
    retain all other values as immutable-reference provenance/residuals
triangulate deterministically with shared complete boundary segmentation
prove continuous h; a geometric collinear node is removable only if its full lifted trace is collinear too
W := piecewise h composed with inverse P
partition all of L against all original T_i and W charts, retaining lines/points
Q := uncovered physical part of L
for every Q cell: emit explicit completion.lower/upper targets from W / W+3
retain every original T_i/domain/value, including outside-L references, without reassigning Q to old IDs
construct positive original-reference maps using A_i inverse and P, plus side parameter maps
define unique candidate bridge G=(P,h), common plate interface=(x,W(x))
prove all old/new/side/plate whole-domain and whole-edge constraints, original meaningful folds and identities
if any geometry/semantic/coverage/error constraint fails: STOP with exact witness
continue the once-registered full four-plate K_sim and all prior physical/certificate checks
first stop ends the invocation; no repair, alternate diagonal, nearest fill, epsilon, grid or budget search
```

伪码没有授权产生真实R、h、W、Q或映射数据。实际边界兼容及20µm可行性未知，进入下一批后才由实现和一次有限运行证明。特定数学构造失败只能表明这一次构造/证书未达要求；不能自动证明所有桥造型不可能。

## 一个可审阅的静态矛盾

B27 start段0的zb和段1的za分别为183.97565709086075、183.9756570900212，而保存world_b/world_a一致。这是保存字段不相等的静态事实，不是本轮测量。它足以说明“保留两值为参考”和“要求连续实体精确逐值等于两值”是不同要求；本方案选择前者并保留已批准的统一20µm表示约束。没有使用该差值当作偷偷改目标的额度。
