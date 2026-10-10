# C 核心单 carrier 源面前置复核规格

任务 ID：C_P03_CARRIER_SOURCE_METHOD_REVIEW。项目仍为已授权粗模；P03 是只读源探测，`DRAFT_SINGLE_CARRIER_TASK.md` 未释放。C 仅审真实固定测量证据与下一方法门槛，不建模、不装配、不推广其他 carrier。

输入：B22 `data/fixed_handoff.json`、v18 a4 失败候选 SHA-256 `44cdea121e1513a8f996003796221b91357bc4a8217681fe622a25edf7307dfb`，P03 `reports/TASK_CONTRACT.md`，P 未释放草案，C a4 失败报告。输入批次只读；脚本依 `AGENTS.md` 定位根目录。固定包字节 SHA 及实际复核见 `data/audit.json`。

允许修改：本 C 批次脚本、数据、报告、日志。禁止修改 v18/v22 模型、源脚本/数据、control、母场景、其他模块和游戏。C 不替 P 发布模型任务。

硬指标：独立核对固定包全文件 SHA、输入模型 SHA、scene before/after；用独立多边形并集重算8个名义单元的源上表面与背衬覆盖、正面积重叠、最薄拟议厚度和旧 carrier 投影差；逐648点重算五模式误差、原长射线完全复现与命中源面ID。原 `source_feasible=false` 与25超差必须保留。仅基于已固定源几何JSON，非C Blender重开。

视觉指标：本批无新模型或图像，不发生视觉放行。后续单件若获派，需本体与整核多视角真图和 C 实际场景检查。

非目标回归：B22声称1943对象、材质/世界/相机灯光不变；C核对序列化 `scene_before/after` 相等与源模型哈希，尚未独立场景遍历。下一建模任务应保护其余1942对象及当前 carrier 非网格属性。

交付：`reports/CARRIER_SOURCE_REVIEW.md`、`data/audit.json`、脚本及 journal 日志。当前结果：只读前置证据足以支持P考虑单件受控方法试验；无模型通过，下一步待P正式派工及未来C实际检查。
