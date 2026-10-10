# P22 资源、依赖与停机登记

一重数值worker、一个轻量supervisor。全程30分钟/8GiB进程树RSS，worker1680秒，supervisor1740秒/6GiB提前停。0.1秒目标采样间隔加ps实际开销；ps失败/格式错误/找不到supervisor立即停。child退出竞态记录alive_before/child_observed，未采到child峰值记null，绝不记0或内核峰值。SIGTERM给已拥有的新进程组，2秒未退出再SIGKILL，仅作用于该组。

固定上限：逻辑/证明三角100000；事件200000；映射200000；边段200000；有限面20000/顶点15000；持久精确有理数分子分母≤2048位；每种pair node/leaf类别2000000；Bernstein最多8层（本实现仿射情形只用1阶证书，无细分参数重试）；文件256MiB、总证据2GiB。单条证据另设4MiB缓冲提前限，避免先序列化巨大记录；总证据预留4MiB给停止元数据。禁止稠密全对矩阵。

原输入库存有固定大小。动态凸域/事件每次split前预登记容量；最终映射/面/节点/边在追加前计数；Fraction谓词中间表达式由Python精确算术计算，回写域/证据时马上核2048位，持续wall/RSS监控，中间算术瞬态峰值仍受采样局限。未声称操作系统硬限制；若这部分让实际RSS超出采样可观察范围，必须在结论说明。对内存列表按结构数量限制，JSONL证据边写边flush。长表单文件到256MiB即resource-stop，不静默截断。

计数口径：proof_triangles包括安排存活分解容量以及最终外壳/内部Q追加，偏保守；events包括域细分/差集片新增；mapping_records外壳与内部合计；pair_*分别为highest、boundary、partition、reference、K_self、K_source、containment、physical、distance，node/leaf各≤2000000。完整积树用exact AABB排除，排除节点保留完整ID集合；自配对仅验i<j但全矩阵中的对角/反向排除也可复算。距离表使用准确bbox下界与当前已证最小值排除，不能用无交替代距离证明。

依赖：仅本批Python代码、固定输入、当前python可执行及登记的标准库，ps=/bin/ps。无Blender、shapely、numpy、pip、网络依赖；登记记录解释器版本/路径、平台和所用stdlib文件哈希。所有生产代码归入registration scripts；runtime文件逐项绑定。argv和P授权receipt固定，运行前后哈希核对。

10–25分钟/0.8–3GiB仅沿用未测估计。精确安排可能快速触及容量/证据界，得出resource-stop而非可行性判否；整数膨胀、原域退化、无法完整triangulate或证明的情况报PROOF_INCOMPLETE/RESOURCE_STOP，不改变物理域补洞。首个失败保存精确点/域/字段与上下文；外部终止导致未写完块保留真实日志，不能伪造已闭合证书。
