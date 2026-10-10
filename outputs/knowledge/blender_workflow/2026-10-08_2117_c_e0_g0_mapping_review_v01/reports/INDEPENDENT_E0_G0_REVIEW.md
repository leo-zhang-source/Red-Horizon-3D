# C 独立复核：B47 E0 来源捕获与 G0 坐标映射

## 依据与只读审计

按 P28 `C_E0_G0_MAPPING_REVIEW_TASK.md` 单独复核 B47 固定包。`data/fixed_handoff.json` SHA-256 为 `a309ee76afee2661ddc68a879f12f4b6987b0b87f7dcc909f722213985d654d1`。C 自写静态程序重算 **41 个本批文件、427 个项目输入和2个外部运行时文件，470/470 SHA 一致**。8份来源归档 SHA 均与本包索引相同。证据：`data/static_e0_g0_audit.json`、`logs/02_static_e0_g0_audit_corrected.log`。首次 C 审计误将两条原许可 `frame` 缺失本身当成布尔失败，修正断言后另日志通过；原 `logs/01_static_e0_g0_audit.log` 保留，这不是 B47 包缺陷。

## E0 结论：身份与只读捕获成立，连续精度仍未知

监督记录一次 E0 捕获完成、退出0、无重试、5.3700495秒、19次采样进程组峰值389349376字节。前后各 **428 条绑定**的 expected/actual SHA 一致且路径无重复；两次完整中立快照逐值相等，也等于 B38 R3 冻结快照。捕获脚本的静态读审未见 `bpy.ops`、Euler角度 setter 或几何求解调用；其属性写入是 ctypes 参数型和 Python `dont_write_bytecode`，候选保存标志为 false、root setter计数0，候选 SHA 前后相同。该证据支持本次**中立只读来源捕获**，不支持几何无误或后续姿态的推断。

运行时自报 Blender 5.2.1 LTS、revision `9e2066aef7ef`，可执行文件 SHA 为 `ea651e507c6b197df0e234bfa04e5ed43e7f4d498267a7df93fcb38f21928a5c`。加载的 `libsystem_m.dylib` UUID 为 `a3fb340f3ed530f48b649d5860f64d35`，sin/cos/sinf/cosf/fegetround 符号解析至该库；fegetround 原码为0。8份归档文本与该**自报 revision 的路径**相符，可定位 RNA数组入口、XYZ Euler矩阵、局部/父链以及 Matrix×Vector 分支。C 在已归档文本中复核了 `pyrna_py_to_array` 调用、`eulO_to_mat3`、`parent * parentinv * local`、`column_vector_multiplication` 的定位。符号解析和文本定位均不能证明本机发布二进制的实际调用点、完整 tuple→RNA 写入、Vector helper/求值顶点依赖或编译分支；Matrix×Matrix 的 double 运算不能冒充 Matrix×Vector。六个节点的实际二进制等价和误差字段均保持 `unknown`。

`-ffp-contract=off` 是捕获到的构建属性，不是全部翻译单元/库的无融合证明。fegetround=0 缺匹配 ABI 常量，不能命名舍入模式；libm 精度合同、FMA、FTZ、非正规数及整条传播界仍缺。**E1 连续误差认证不就绪**。B42 的117个离散姿态不能补成全域界。本次按 P28 限域停止来源搜索，没有重跑捕获或编造 ULP。

## G0 结论：十条许可的中立符号映射可作为独立预检输入

C 将 `G0_reference_map.json` 的十份 `original_license` 与 **B38 `internal_joint_scope.json` 原列表逐字段、逐序比较：10/10完全相同**；signed-X 薄层、side、半径、有限 Mask、1e-4 表示界与参考优先级未改。B31 `full_actual_geometry.json/current/<reference_object>` 对十行所引用对象均有实际 world `vertices` 与 `triangles`，所以参考应先取这些已保存 world 坐标再用冻结 D=(0,-16,-14) 平移，不能把它们当局部坐标重复乘原矩阵。B38 manifest 中8条轴参考的对象 parent 为 pitch、两条 trim 参考 parent 为 yaw；yaw/pitch 根中立位置分别是(0,-789,84.5)/(0,-752,116)，B42 setter是 yaw 绕 Z、pitch 绕负 X。由此参考到中立是 D，8条轴的姿态表达式为 Y·Q·D，2条 trim 为 Y·D。

原许可索引4和9，即 `B14.laser.yoke.±1` 与 `B14.laser.yoke_trim.±1`，**原 `frame` 确实缺失**；映射将 `original_frame_present:false` 留下并另列 `derived_frame:shared yaw only`，没有在原许可里补字段。B38 原 `preflight_joints.py` 明说每条许可的物理连接段处在 yaw frame 且轴为 X；原 `exact_region` 写 shared yaw 与 applicable pitch，结合两对象只挂 yaw，trim 的 applicable pitch 为无。故对**中立预检及这两个实际父级**，`side·X(Y⁻¹p)` 是有来源的共同 yaw 系表达式，Y=I 时退化为原 `side·world_X`。若未来实际模型父链或有序许可语义与此不同，应报具体两种读法并停止，不以本推导改写原许可或放宽薄层。

**G0 可以准备一次有限的中立参考坐标与闭合分量预检**，但本轮未将 D/Y/Q 用于任何真实顶点，也未核 B38 网格与 B31+D 的逐点一致性、闭合、定向、退化、自交、实体交集或 Mask 体积。P 需先审 B 的独立 G0 实现、固定脚本/argv/输入 SHA及≤300秒/3GiB/100000单元/2000000窄相预算，再登记单次运行。坐标身份或闭合分量不适用时首败记录并停；只有通过适用性才进入后续实际 Mask，不从当前交叠反造参考实体。G0 中立预检结果不能代替 E1 连续误差或完整模块/视觉验收。correction3、模型、Blender、渲染均未获本报告放行。
