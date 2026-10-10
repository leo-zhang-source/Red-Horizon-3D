# C 独立复核：B49 中立单体预检

## 结论与边界

**限定范围通过。** C 以自行实现的精确整数谓词，对冻结的 22 个 B38 候选网格和 4 个 B31 原 world 参考网格完成原索引的闭合、定向、顶点 link、正体积与全量同网格自交复核。26 项均为单个闭合、定向一致、正体积的连通分量，未发现非法或未分类自交。四个参考与同 ID 候选的有序顶点和三角索引对应，原 world 加 D=(0,-16,-14) 后的逐坐标最大差值分别为 `1/131072`、`1/131072`、`0`、`0` 米，均小于原 `1/10000` 米**表示界**。这些数值与 B49 的逐项结果一致，比较账无差异。

此结论只确定中立姿态下各**单个网格的表面适用性**和参考表示差。没有检查两个实体间穿入、Mask 外交集、铜槽互补、双向包含、连续运动、船壳、入口、材质或最终外观；E1 连续精度仍 unknown。表示差界没有被用作物理接触许可，也未对顶点焊接、吸附或移动。B38 候选仍未获整体放行，A2135/C2136 对 B50 悬盘与楔台外观的退回结论仍有效；本报告不授权 correction3。

## 固定范围与独立方法

- 输入来自 B49 `data/fixed_handoff.json`，SHA-256 `6262cd61f724f3b7c9c7052761a5922561b7849573aa957d53e70894e2bcd399`。B49 固定包 45 个 files、486 个 project inputs、1 个 runtime input，共 532 项，在 C 执行前后分别重哈希，全数一致。
- C 的真实运行请求为 `data/registration_request_r2.json`，SHA-256 `0ad99ac2ab0e093cb5431831527dee98367452e1c8024dbb6bb0e6d8a16799eb`。R1 保留且真实执行 0 次；R2 经 P30 登记后真实执行**一次**，无重试。运行时选取的 14 项输入、脚本和 Python 绑定前后全数一致。
- C 自写 `scripts/geom_core.py`，不 import 或重跑 B49 几何 kernel。对 JSON 读取的 binary64 数值统一乘以 2 的幂，保留每个坐标的精确有理值；逐网格查重复坐标、原三角索引、退化面、重复面、边的双侧反向关联、顶点 link 环、连通分量和有向体积。每个网格访问全部 `i<j` 三角对，以严格 AABB 分离后，对可能相交的配对用精确线段与三角裁剪分类。共边或共点只按**原索引**许可，不按距离近似。12 项合成几何控制通过。
- 原 10 条许可逐字段逐序与 G0 映射中的 `original_license` 一致。两条原本缺 frame 的 yoke/trim 许可仅保持派生 `shared yaw only`，其余八条参考保持 `Y*Q*D`；符号框架和 B38 parent 静态核对通过。此项不曾执行姿态变换或 Mask。

## 数值账与资源

| 项目 | C 独算结果 |
|---|---:|
| 网格 / 正体积分量 | 26 / 26 |
| 顶点 / 原三角 | 4,122 / 8,216 |
| 全部 `i<j` 配对 | 2,023,284 |
| 严格 AABB 分离 | 1,938,993 |
| 窄相配对 | 84,291 |
| 窄相精确分离 / 合法共边 / 合法共点 | 34,315 / 12,324 / 37,652 |
| 非法或未分类相交 / 未做网格 | 0 / 0 |

每个网格的顶点、面、边、分量、分量有向体积、配对总数及三个窄相类别，与 B49 `neutral_result.json` 逐项相同；四个参考最大差值亦相同。C 的 `global_cells_used=8216` 只计保留的输入三角，不构造交集 arrangement 单元；B49 的 70,516 使用另一计数口径，不作为逐项相等字段。C 的 8,216 单元与 84,291 窄相都低于登记的 100,000 / 2,000,000 上限。

唯一实际运行的 supervisor 退出 0，`completed=true`，总耗时 **3.031360 秒**，worker 观测 **2.993888 秒**，采样 11 次的 supervisor 加 worker 进程组峰值 RSS **184,795,136 字节**；未触发 300 秒、worker 270 秒或 3 GiB 门。R2 终态门包含前后哈希、最终 worker 写入后的时钟核验、监督最终 300 秒核验和 supervisor 自身 RSS。八个合成终态故障控制、三个清理预留时间边界控制及 supervisor 加 worker RSS 合成控制通过。

## 证据与已处理错误

- 独立逐项结果：`data/independent_result.json`；监督、14 项绑定：`data/independent_supervisor_result_r2.json`、`data/independent_input_integrity_r2.json`；逐项比较：`data/independent_comparison.json`，`mismatches=[]`。
- 许可和派生框架：`data/license_frame_check.json`；B49 固定包前后全哈希：`data/B49_packet_audit.json`、`data/B49_packet_after_audit.json`。
- 真实运行日志：`logs/08_actual_independent_supervisor_r2.log` 和 `logs/09_independent_worker_r2.log`；比较日志 `logs/10_compare_independent_results.log`；全包后验 `logs/13_full_packet_after.log`。所有新验证经 `tools/project_journal.py run`。
- `logs/11_license_frame_check.log` 的首版静态脚本把布尔 `changed_original_mask_fields=false` 误认为空列表，在进入许可核对前失败；脚本只修正该 schema 断言，`logs/12_license_frame_check_fixed.log` 全部通过。原失败保留并登记错误。此修正不涉及真实几何复跑或改验收阈值。

C 未启动 Blender、未写模型、未渲染，未做 Mask、跨对象实体关系或连续计算。P 可将此限定中立结果和既有外观退回证据合并到支承修正规划。
