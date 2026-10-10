# EP1.1：有界顺序、解析与marker分界

## scope连续流

六个树表按SCOPES的独立期望调用次序，每scope连续写`begin→零或多条原DFS preorder节点→end`；一个scope在该表关闭后永不重开。所有节点的scope引用同一个描述符SHA。begin/end写有界catalog，主行文件只写六键row，不通过额外行种类混改旧payload。begin绑定当前文件偏移/下一seq，end绑定最后完整偏移/seq/末hash/完整性状态；下一begin紧接上一个end的偏移和seq。空scope也必须有begin/end且字节区间为空。跨不同逻辑表可按原worker调度交错，**同一表不得交错scope**；数据行指已结束scope、跳过期望scope、孤儿scope、乱序或重开立即首败。

非六树表仅一个NONPAIR_ALL scope；所有旧emit事件仍按独立原发射次序进入，不按variant另起无限scope。文件已打开并不意味着整表完成；结尾必须全表EOF与独立事件流EOF一致。原stage可分布在不同表，按注册29阶段的数学门全部齐套后才有总体complete。

检查一张树表时只保留一个当前scope及它的DFS frontier；一次只消费一个子树。preorder要求收到的节点必须是栈顶期望path，split先push右再push左，故O(depth) frontier而不是O(所有节点)。保留原完整left/right可用当前root的磁盘有界视图与分片offset，不必在每层复制两列；任何独立数组拷贝均先预占。原depth≤42是容量派生的宽松树界，不是一般JSON嵌套深度。

## 跨表/前向引用与独立期望流

独立义务图的结果/alias及跨引用必须有有限索引，不用无限Python set。统一按(namespace, owner_context, canonical target_key, declaration_event_key)排序，外部归并：内存chunk最多4MiB（来自原record量），先生成有界run文件；归并最多两路、每路≤256KiB buffer；每个run/index/待解析ref记录及临时副本在写前计入**引用所在表**的256MiB和全包2GiB。共享namespace的声明索引放其唯一owner表；同一物理字节只记一次，但复制/临时文件另记，不通过硬链接假装复制免费。

具体索引条目为typed `[namespace,owner_context,key,event_key,row_locator_or_input_locator,value_sha]`，最长受4MiB逻辑记录剩余量；ref条目再含source(row_sha,pointer)，每个map规则匹配元素必须有一条且总量与expected解析项相等。不得只留hash无法恢复key。完整origin paths与sidecar在同一逻辑record合计≤4MiB；有重复原id时event_key仍唯一。keys无界长或一个record超过限额，预占拒绝；不截断key，不忽略长source列表。

最终声明流与引用流做有序merge join：每条ref恰好一个完整匹配声明、值域/形状/基数相符，重复声明或同name不同context不得任意选择。原key不唯一但event_key不同的情况由独立scope/caller选择确切event，不作为可选候选集。所有未解析引用在结束前清零；内存cache不足可丢缓存重新读已封存有界索引，但重新读/hash时间也占原1680/1740/1800秒。没有独立计时/计数豁免。

应有scope/非pair emit流自身按I0–I5确定枚举；父对象写入上述owner索引前先过独立完整性门。拓扑义务图使用有界外部索引及active-path标记；入边来自注册规则和输入/调用上下文，不接受作者提供任意DAG。循环、未证明父、同义务重复/自引用立即失败。枚举/存储预测超过记录/metadata/table/total/RSS任一限制就RESOURCE_STOP，不能“验证全部”后再报内存无限。

## 预算影响

保留R=4MiB、M=4MiB、F=256MiB、T=2GiB。每表M仍只从本表F切出给descriptor/catalog/seal；原全局收尾M不变。row+reference-sidecar作为一个逻辑record共同占R，所有index及merge scratch额外占本表剩余F和T。单次归并临时量按“全部仍存活输入run + 新output上界”预占；旧run不永久删除，本任务原文件只读，未来临时run生命周期可在专用未交付缓存按已授权安全规则处理；在没有可安全释放规则时保守累计总量直到触限，不能把必要释放假定已获授权。

66表主记录独立最坏需求仍为B53的107,545,641,353,216字节，因为R现在包住sidecar，不另增R。索引可能使总请求更大：每一个≤R逻辑record的总JSON节点数粗界≤R，origin/ref索引最坏每节点一个≤R条目；未来自主行的scope/期望/alias声明必须计入该owner表M，不得成为无限免费域，因此另有至多M个语法节点。两套声明/引用及一次归并输出保守乘3，表总请求上界可取`M + N×R + 3R×(N×R + M)`。这是宽松可拒绝上界，不会真的按它分配；也不保证各项同时可达。machine budget给公式与大整数结果。任何较紧值必须由该实际record形状安全推出，不能由220140行前缀外推。

预留metadata共281,018,368字节仍不变，行/sidecar/索引/临时共同分享余1,866,465,280。最坏全部放入仍不保证；EP1.1不扩大限额、不拆表重置、不删见证。

## marker之前与之后

PRECHECK只准：解析**注册/授权/预算/身份控制元数据**，确认argv及文件清单；对固定输入（可以是几何文件）只读、定长chunk、原始字节SHA/大小/身份核对，不进行JSON几何解析、mesh载入、投影/计算/构造或生产checker。因此marker先于“生产解释”，不是先于所有原始字节读取。原B53这一处措辞由本节明确替代。

预核不符时可写只读诊断后退出，尚未创建marker则生产额度未消费，**但不会自动修文件/重试生产**；未来启动仍需固定授权与P登记，不可从cache推出授权。所有预核时长仍在外层J总钟内。

预核通过→在唯一共享路径O_CREAT|O_EXCL创建marker→完整写入注册/授权/输入/脚本/runtime/invocation SHA→fsync文件及目录→记录DURABLE。一旦创建（即使空/损坏/写盘失败）即消费；未持久则失败且不启动解释。只有DURABLE状态才可解析生产几何/构造/求解。加载时再次核实际解释的字节与固定SHA一致（同文件句柄+解析过程绑定，或先受控读取并再hash）；premarker哈希不豁免TOCTOU。之后输入变更、解释失败或Popen失败都已消费，禁止重跑。

progress里的not_issued/used=0完全不参与门；既有marker无论是否可解析都拒绝第二次创建，marker缺失但已存在任何授权调用/receipt/历史消费证据则indeterminate_spent交P，不能默认为零。旧B48/B41文件不倒改，本B55只有literal marker状态，没有真实生产marker或argv。

J/S/W的同域计时、收尾计入、外层真实exit作为最后证据、监控不确定即失败等B53已明确条款继续有效。本轮仍不实现三进程生产监督或真实OS故障注入。
