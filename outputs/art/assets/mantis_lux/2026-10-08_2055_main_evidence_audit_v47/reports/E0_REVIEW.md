# B47 E0：只读捕获完成，连续误差依据仍不齐

B_WEAPONS 按 P28 执行一次 B47_E0_PROVENANCE_CAPTURE。模型写入、姿态设置、渲染、G0 实际几何和 E1 连续计算均为 0。候选仍是 B38 correction2 的未验收版本；本结果不授权 correction3。

## 实测与保护

外层监督 5.370049500023015 秒；250ms 采样 19 次，进程组峰值 RSS 389349376 字节。退出 0，无资源停止、异常或清理事件。426 项项目输入及两个外部运行时绑定前后一致。完整中立快照与 B38 R3 相符，捕获前后不变；候选 SHA 为 `fdd7299bd0f6db63ad80cac0d4c8c87657a7bac2b3738cc4145fdc84b9eac41a`。

实际 bpy.app 报告 5.2.1 LTS、release、`blender-v5.2-release`、构建 revision `9e2066aef7ef`。主程序磁盘 SHA `ea651e507c6b197df0e234bfa04e5ed43e7f4d498267a7df93fcb38f21928a5c`，加载 UUID `1a6d3b46a2e5394e926f1a36f94c273a`。捆绑 Python 自报 3.13.13 / Clang 21，float_info 为 53 位尾数，C float/double 为 4/8 字节。这些是运行身份与属性，不是完整浮点实现证明。

数学符号 sin/cos/sinf/cosf/fegetround 均解析至 `/usr/lib/system/libsystem_m.dylib`，加载 UUID `a3fb340f3ed530f48b649d5860f64d35`；无可读独立磁盘文件，未把另一库替代它。符号解析不证明 Blender 的实际调用点。fegetround 原值 0；未取得匹配 ABI 常量，仍不将它命名为某一舍入模式。C/C++ 构建属性包含 `-ffp-contract=off`；这不证明所有翻译单元、内联数学库、预编译依赖和最终指令均无融合。FTZ、数学函数精度合同仍 unknown。

## 限域来源核对

应用 Resources 内扫描 6352 项，无四类入口的源文件。随后只定位一次官方 Blender 仓库中实际自报 revision 的四入口和直接依赖，共 8 个固定文件；URL、原路径、文件 SHA 与抓取状态见 `data/source_archive_index.json`。未改用 main，未安装/编译、未执行下载代码。

下面的“源码已定位”只表示对应 revision URL 可取得相关文本。没有发布构建证明、完整构建设置或指令级比对，**各节点对本机二进制的运算等价及最终精度仍 unknown**。

| 节点 | 已有身份/操作证据 | 尚缺的必要证据 | 可得结论 |
|---|---|---|---|
| 输入角度与 Python radians | B42 原脚本第75行是局部 Euler tuple setter；本轮读取原通道且不设置。Python 版本/float_info 已捕获 | 捆绑 CPython math.radians 的实际实现、常量和编译路径未绑定 | 原输入调用路径 matched；数值误差 unknown |
| RNA/角度存储 | rna_object.cc 将 rotation_euler 指向 rot；DNA_object_types.h 声明 rot/drot 为 float[3]；bpy_rna.cc 区分 array 转换入口 | tuple→pyrna_py_to_array→实际 RNA 写入的完整依赖及生成代码尚未绑定；不能拿 scalar 分支当 tuple 证明 | 声明/入口已定位；实际转换 DAG 与误差 unknown |
| XYZ Euler 矩阵 | math_rotation_c.cc 的 eulO_to_mat3 使用 double 中间量、sin/cos，再写 float 矩阵；XYZ 表为轴0/1/2、偶排列 | 本机调用点、准确编译运算顺序、libm 全域误差合同、舍入/非正规数前提 | 源级候选运算可描述；连续误差 unknown |
| 局部基/父逆/父链 | object.cc 的局部转换结合旋转、delta、scale、位置；object_update.cc 先求局部矩阵，再 parent × parentinv × local；math_matrix_c.cc 有条件编译分支 | 本机分支与指令、所有对象实际父类型到分支的绑定、乘法加法及跨节点误差传播未证 | 源级父链顺序已定位；不可据 arm64 猜定 SSE/兼容分支 |
| 求值局部顶点→世界 | B42 第25行实际使用 e.matrix_world @ v.co；mathutils_Matrix.cc 的 Matrix_matmul 将 Matrix×Vector 交 column_vector_multiplication | 下游 helper/回调、求值局部顶点生成与存取、本机编译表达式尚未完整绑定 | 调用点 matched；不能把同文件 Matrix×Matrix 的 double 累加代码替代 Matrix×Vector |
| 数学函数/浮点环境 | 数学库加载 UUID、符号来源、build flags、fegetround 原值已捕获 | 匹配该 UUID 的精度合同、实际调用/ABI、FMA与FTZ完整依据 | identity matched；operation/accuracy unknown |

逐节点路径、SHA、源码定位范围和缺项的机器记录见 `data/e0_node_audit.json`。无完整精度依据时按 P28 停止来源扩展；不增加姿态采样、不采用 B42 最大误差作全域界，不给有限表中的 unknown 虚构 ULP。

## G0 独立状态与下一步

`data/G0_reference_map.json` 只从原许可、B31 来源字段、B38 父子关系建立符号映射。8 条轴参考是 Y·Q·D，2 条饰圈参考是 Y·D；D=(0,-16,-14)，Y 围绕 (0,-789,84.5) 偏航，Q 围绕 (0,-752,116) 负X俯仰；signed-X 在去偏航的中立世界 X 系测量。两条原饰圈 frame 缺失仍保留原状，推导另列，待 P/C 核对。没有将符号变换用于实际顶点，没有检查闭合、定向、自交、Mask 体积、铜槽或包含；未提交可执行 G0 求解器，也没有 G0 放行结论。

E0 足以固定“本机是什么、哪些源入口能定位、缺什么”，不足以开启 E1 连续实际误差认证。P/C 可先核 G0 映射，再另派/登记有限中立预检；E1 保持 unknown。缺乏证明不是模型有缺陷的证据。首次/最终视觉与用户验收均未发生。
