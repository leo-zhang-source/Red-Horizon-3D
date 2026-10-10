# G0符号映射准备，未作真实几何计算

独立参考为B31 full_actual_geometry.json/current/<reference_object>的实际world顶点与triangles；该schema没有局部顶点字段。原B34 proposal_geometry.py:56对轴/饰圈/帽采用world平移(x,y−16,z−14)，与10许可证raw_reference.translation一致。B38中立raw/实际几何与父级是待比较对象，不能反过来生成参考Mask。

令D为原平移(0,−16,−14)。Y为绕(0,−789,84.5)世界Z的偏航；Q为绕(0,−752,116)负X的俯仰。参考规范位置为：

- 8条以trunnion为reference的许可：中立D(ref_world)，规范姿态Y·Q·D(ref_world)。原B31和B38 parent均pitch。
- 2条yoke/trim许可：中立D(ref_world)，规范姿态Y·D(ref_world)。原B31/B38 trim和yoke均parent=yaw，原exact_region的applicable pitch对它们不适用。补出的frame明确为shared yaw；不增加pitch，也不改许可原字段。
- signed-X测量：对规范姿态点p取 `side * X(Y^-1(p))`；中立Y=I，因此为原world-X。yaw枢轴X=0，pitch绕X且枢轴X=0，原8条pitch许可的X薄层也在此共同系；不拿旋转后的world-X直接与原薄层比较。

这只固定规格表达式，不声称规范Y/Q与本机浮点评估链在全域逐位相同；实际G0只评中立，连续误差仍依E0/E1。原signed_x_interval原值原样复制，原半径/许可面域/参考实体优先级不变。1e-4表示检查、实际实体和Mask外交叠必须分开；不把表示界加到Mask边界当物理豁免。

`data/G0_reference_map.json`每行保留原license、原参考world字段、源父级、中立父级、平移与未执行表达式及signed-X定义。静态父级/定义一致只提供唯一映射的来源链，**不是**实际网格变换、参考实体一致性、闭合/体积或中立放行。

未来G0脚本应先逐参考做精确坐标/三角身份与变换核验，核实际中立分量闭合/定向/退化/自交，保存所有未分类项；失败就不进入体积Mask。铜槽外露/隐面身份来自冻结面域而非临时交叠生成，双向包含采用适用闭合分量的精确分类。若实际数据不能满足该映射或有限许可存在两种不相容语义，应给出具体对象/源字段/两读法交P/C，不擅自扩大薄层或更换参考。
