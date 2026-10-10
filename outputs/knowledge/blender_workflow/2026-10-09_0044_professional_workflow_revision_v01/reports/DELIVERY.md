# 现有建模流程改进交付

本次已直接修订项目正在使用的流程文件，不只是提出建议。授权为“使用你的得到的信息，现在去把这个现有的流程改进一下”。生产仍暂停；没有新建D、启动Blender、派工或更改运行权限。

## 实际改变

| 原流程容易出现的问题 | 已落实的改变 | 写入位置 |
|---|---|---|
| 写了早检查，但主链仍像做完再验 | 每模块先出可评候选，A/C早反馈，指定B早试装，修正后才发布阶段检查点；多个模块可并行短循环 | 建模计划“主流程”“制作、单件检查与装配” |
| 技术检查很多，形体错误发现晚 | 第一份真实图就对照设计；明显大形失败直接退回，无需先完成无关昂贵检查；阶段通过仍需全部适用要求 | 建模计划三个检查时点；C检查指导 |
| 候选一失败就不敢试，或者未经检查就被当正式成果 | 区分候选、阶段通过、最终交付；允许获派范围内修正和诊断试装，禁止将失败候选当合格依赖 | 配套规则第3节 |
| 工具研发不断追加协议，交付总等“准备好” | 制作/验证/维护研究分列且累计总预算，非必要研究不挡制作，预警和失败出口写入同一任务单 | 配套规则第3、4节；AGENTS任务单 |
| 多聊天反复交接、意见不具体 | P维护唯一当前摘要和等待责任；C写清版本、部位、预期/实际、证据及复验条件 | 配套规则第6节；C检查指导 |
| 规则越加越多，D也可能空转 | 三层规则分清底线/阶段要求/实现方法；沿用D有界试验、P交叉复核与两轮复盘，不新增逐件审批 | 配套规则第1、5节 |
| 证据输出本身耗尽预算 | 来源固定存一次并引用；逐样本保留必要测量，改格式须等价且按合同权限；不丢失败证据、不把缩日志当模型通过 | 配套规则第4节 |

已有的独立检查、用户关键审阅、保护项、严格精度合同、三轮修正上限及更严格的既有额度继续有效。两轮无进展是在第三轮前复盘，不产生新的重试额度。

## 来源怎样落到项目

以下是做法适配，不是声称专业工作室采用同样的A/P/B/C/D聊天体系。完整来源可靠性和访问限制见[上轮专业对照报告](../../2026-10-09_0031_professional_workflow_review_v01/reports/专业建模流程对照报告.md)。

| 专业材料 | 本次采用的原则 | 没有照搬的部分 |
|---|---|---|
| [Bethesda作者的Skyrim模块化案例](https://www.gamedeveloper.com/design/skyrim-s-modular-approach-to-level-design) | 先验证代表件、粗模和上下文使用，再扩大制作 | 不把建筑网格套给曲面母舰，不把样件等同全模块证明 |
| [Blender Studio资产管线](https://studio.blender.org/tools/addons/asset_pipeline) | 数据有明确归属，试验与正式发布分开 | 不安装或迁移管线；该页直接读取受限，依据上轮可核实的公开检索正文 |
| [Disney Layout](https://www.disneyanimation.com/process/layout/)与[Modeling](https://www.disneyanimation.com/process/modeling/) | 临时成果服务早期整体判断，造型对照设计 | 不因此授权A/C改模，不改受保护灯光掩盖问题 |
| [Epic资产检查文档](https://dev.epicgames.com/documentation/en-us/unreal-engine/data-validation-in-unreal-engine) | 按对象、依赖和范围选择适用检查 | 不迁移引擎，不用程序检查替代审美验收 |
| [Autodesk审阅流程](https://help.autodesk.com/cloudhelp/ENU/SG-Supervisor-Artist/files/sa-review-approval/SG_Supervisor_Artist_sa_review_approval_sa_review_workflow_html.html) | 版本绑定、具体可执行的图像反馈 | 不引进新的审片系统或固定冗长模板 |
| [Disney制作管理](https://www.disneyanimation.com/process/production-management/)与[DNEG Pipeline TD职责](https://jobs.jobvite.com/double-negative-visual-effects/job/oc1Yyfwt) | 管理者负责交付与等待，工具改进服务制作 | 不据职位说明证明AI能自治；D仍受权限、预算与交叉复核约束 |

## 这次怎样核对

- 用输入SHA和文件备份保留修改前状态；完整差异见 `workflow_changes.diff`。
- 核对五份现行文档的本地链接、非建模AGENTS段落，以及控制文件、journal、命令守卫和调研证据未改。
- 对照技能 `blender-modular-workflow/SKILL.md`：其已说明方法阶段不决定外层顺序、允许当前任务复用适用证据，因此本次不改共享技能，也不新建执行系统。
- 文档修订成功不代表实际提效成功。尚未执行模型先导、性能测试或视觉复验，相关收益待恢复后的获派任务验证。

## 下一次恢复怎样用

用户明确恢复后，P先核清旧成果、额度和阻塞，选择一个依赖就绪且额度有效的代表任务，把首次看图/试装节点、当前必检、累计预算和失败出口填入现有任务单。A核对设计，P正常派B并同步C。用已有日志和真实图比较出成果时间、等待、返工和偏差，不另建庞大指标工程；D未启用不成为等待理由。

节点报告沿用已有每小时只读安排，有新节点才报告进展、问题、修复、效率和下一步。本次未重新创建或改变该自动化。
