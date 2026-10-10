# B47 / P28 E0审计规格与G0准备边界

任务P28_MAIN_EVIDENCE_AUDIT，B_WEAPONS实施，P登记/调度、C独立审，A仅处理真实设计/语义变更。P28合同SHA cd3eeb18cd814b8a57139847a6766d18d306db1ca79860b8e812416d516db1b7，7固定来源见dispatch。原B38候选fdd729…及B38/B42/B43/B45/C全部只读；25owned/1913保护/22参考/13pitch和全部灯光/材质/相机/world保留。模型0、渲染0、correction3未授权。

## E0一次捕获

仅在P审读登记后，使用原Blender5.2.1与B42相同background/factory-startup环境打开同一冻结候选一次。无root setter、无角度循环、无网格求解、无保存/另存/渲染。捕获原根与25对象通道/父逆、RNA属性元数据、运行build/编译字段、可执行身份、Python/OS格式信息、相关加载库路径/可读取磁盘SHA/loaded Mach-O UUID、sin/cos符号来源及当前fegetround原码。只解析已加载库元数据，不调用三角函数、不改变浮点环境；符号解析不证明Blender实际调用该符号。

加载库UUID读取限定Mach-O64头与最多1MiB load commands；无法匹配则unknown。dyld shared-cache中的库可能没有独立磁盘文件，保留loaded UUID/路径，不用另一个同名库代替。FMA/非正规数/ULP等没有证据就unknown。`fegetround`原码在没有匹配头文件/ABI之前不自行映射为某模式。

捕获前后读取完整中立快照，与B38 R3比较；这是只读数据/属性身份核验，不是重新跑几何/拓扑/全域验证。脚本不改变任何通道。原候选SHA与所有绑定输入、实际Blender二进制及监督Python二进制SHA在监督器运行前后逐条核验。外部可执行SHA记录在单独runtime_inputs和项目内runtime_bindings，不塞入只允许项目内文件的守卫inputs；监督器仍实际检查它们。

仅扫描Blender.app/Contents/Resources中四类C/C++入口名及直接矩阵助手，最多30000目录项，捕获总40秒时停止该可选扫描，记录cap_reached。没有匹配源码不是捕获失败，而是具体unknown。无网络/全盘检索/安装/升级/编译；随后静态来源审阅累计不超过30分钟，限四类入口及直接依赖。

## 监督与注册

单工作进程组60秒/3GiB，250ms采样RSS；严格ps三列解析，监督异常/TERM/INT都finally回收自身start_new_session组，TERM3秒后KILL。外层journal timeout90秒留出输入哈希、退出与日志时间。外层Python argv和内层Blender argv均绑定同一P任务；监督器核任务完全相同，并显式调用原blender_workflow_guard对内层命令preflight，避免嵌套journal锁。原始Blender日志转录到journal日志，独立start排它禁止自动重跑。未知来源与技术捕获失败分开；失败保留原证据，后续修复由P再登记。

## G0只准备

基于B31原world参考、原10许可证、B34原平移定义、B38中立父级，建立符号reference→neutral→yaw/pitch与signed-X映射表。仅复制字段/父级并写表达式，不将矩阵应用到真实顶点，不计算实际交集/拓扑/体积。尤其两条yoke/trim缺frame：原参考/中立的parent均为yaw，原exact_region也写shared yaw及applicable pitch；拟明确其参考仅随yaw，signed-X在去除shared yaw后的中立world-X测量，交P/C核唯一性。此准备不改变原薄层或从当前交叠反造Mask。

实际G0须独立登记，先坐标语义/拓扑预检，后Mask体积；未就绪不跑。原预算≤300秒/3GiB/100000单元/2000000窄相对，首失败/不完备即unknown，不推成连续结论。开放壳与真实-Y入口另分，2610×1800不是入口尺寸。

## 交付

E0注册材料、实际捕获/资源/前后SHA、逐节点matched/unknown表及有限来源审阅；G0静态映射与未就绪清单分开。来源身份匹配不等于舍入/数学库精度证明；缺关键依据时E1继续unknown，不归因模型。无装配/current/导出/Godot或旧2D修改。
