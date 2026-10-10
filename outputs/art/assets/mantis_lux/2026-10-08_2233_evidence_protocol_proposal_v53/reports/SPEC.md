# B53 规格与阶段

任务 P34_EVIDENCE_PROTOCOL_REVISION；B_SURFACE 01a11a29-9f49-7192-bd0a-cb0fe370a73c。P34合同及20来源见 `data/dispatch.json`，合同SHA ffb4988c22b5b793db5e23b950f643872af364a0e0019569c29711a46633ec3a。A已授权直接形成纯方案；P派工，B制定具体协议/合成自检，C待固定包后独检，A随后决定未来范围。方法阶段 M1/M2，外层仍按 P34，不推进模型阶段。

本轮交付文字、机器清单、隔离协议原型和合成证据。写入仅B53；旧B48/C/B41只读；不写共享control、registry、index、current或Godot。没有模型对象清单需要更新；`data/scene_manifest.json`明确0模型对象和保护输入。尺寸/坐标/材质不变也未重测；无新资产、模型格式或视觉验收。本轮数值生产/model/Blender/render均0，B48和B41各1/1已耗尽。

保持原方法、全域/全树/真实折面/拓扑/接触/源3863/四实体/12足、20µm几何+80µm存储≤100µm，Eeval未知。不实现或导入生产构造/检查器，不读实际几何，不重序列化真实全表。哈希固定文档及静态解析旧脚本文本已获准；不递归访问这些清单引用的几何文件。

具体方案为 canonical JSON ASCII 行封装、哈希表描述符、显式scope与逐行链，不压缩、不字典化left/right、不丢数学见证。详见PROPOSAL/SCHEMA/BUDGET/STATE_PROTOCOL。原型只在很小literal fixtures上验证操作语义，不是可直接注册的生产writer。

合成单命令≤300秒/1GiB进程树，fixture全批≤64MiB，边界用同构缩小限额或仅计数，不实际分配4MiB/256MiB大表。bounded_check以自身同进程monotonic观测子命令完整退出；285秒预停、TERM后2秒再KILL，只操作新建子进程组。采样0.05秒，为本轮合成监控；未来生产仍0.1秒。采样间峰值及OS不可中断I/O没有硬实时保证，未知不报通过。

验收：固定来源SHA相符；静态全部emit表登记；五字段重构等价；树/行篡改和断尾、容量预占、状态/时钟负例拒绝；逐表最坏需求与预算分开；资源及局限有记录；P/C/A未审状态真实。固定包后本批只读，P负责最终登记/sync/经验；没有未来生产命令或执行授权。
