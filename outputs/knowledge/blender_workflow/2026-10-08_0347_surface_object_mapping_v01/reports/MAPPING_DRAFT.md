# 下一模型合同的对象映射草案

角色B_SURFACE；阶段仅补元数据。P于本聊天要求补草案，既有B27固定包不改；C正式数值报告/P模型合同尚待收齐。未打开Blender、未改模型、剩余最后一次修正1次。

选定保留R3两个目标物理对象及原asset_id；不新建四个板对象或十二个脚对象。网格内以FACE整数属性和外部映射识别逻辑板、支撑脚及面用途。B26/B27的名字是逻辑区域ID，不冒充已存在的Blender物件。

| 原对象名与asset_id（保留） | 逻辑板ID | rh_part_id | 逻辑脚ID与rh_foot_id |
|---|---|---:|---|
| B14.shield.root.1 | B26.root.1 | 1 | B26.root.1.foot.1至.4，对应1–4 |
| B14.shield.inner.1 | B26.inner.1 | 1 | B26.inner.1.foot.1至.4，对应1–4 |
| B14.shield.inner.1 | B26.inner.2 | 2 | B26.inner.2.foot.1至.2，对应1–2 |
| B14.shield.inner.1 | B26.inner.3 | 3 | B26.inner.3.foot.1至.2，对应1–2 |

脚ID以“对象+part_code+foot_code”唯一定位；脚外板体为foot_code=0。rh_surface_role分别标记板顶、非承力板底、外缘侧墙、承力脚底、脚壁；rh_bridge_domain=1限定B27.inner1.bridge上下表面，仍是主板本体面。实际建模后需导出求值面到逻辑ID的清单，不能仅凭标签宣称连接或接触通过。

根板对象预期一个连接实体（板与4脚）；内板对象预期三个有意分离的封闭实体（每块板与各自脚连通），对应认可分缝。内1主板跨接与原本体共享顶点边，不能成为第四实体、重叠盖条或内部墙。12脚与板体连接处消除内部重复面，保留冻结承力底域和接口。检查实体数时不能把内板认可的三块误判成模型意外断开。

两目标保留parent=null、R3单位matrix/basis、hide状态、module=armor、原collection成员关系及单槽B14.ceramic_violet；只替换其授权网格并增加上述网格域属性。所有材料节点参数和世界/相机/灯光均不改，不新增/复制材质；其他对象不改父子、几何、变换、材质或属性。

唯一从R3新增的Blender对象是v06恢复22个原对象，精确清单及逐对象原始记录在data/mapping.json的restore_only_new_objects与restored_source_records。四组ext.rcs.{-1,1}.{0,1}各含body/flange/mount/nozzle/throat共20个，再加ext.repair_skin.lower/upper。各组body/flange/nozzle/throat父级为同组mount；四mount与两repair_skin无父级。恢复原几何、变换、属性、修改器/数据和材质绑定，原材料复用；不允许附带依赖多导入对象或复制材料。恢复对象可直接链接当前scene主集合，不改变任何已有对象的collection成员关系；不新建Empty父节点或模型辅助物件。

预期全场景对象总数1959 = R3非目标1935（逐对象完整保留）+原位编辑目标2+v06恢复22。新增建模对象清单为空；允许恢复对象列表恰好22，既不增也不减。1672受保护源集合与1935及恢复22重叠，不重复累加；同时独立核对其与v06逐对象一致。1935、1672和22的完整ID清单已写入mapping.json，供P/C逐对象校验。全局3600对象/400000求值三角预算继续有效，实际三角数仍待正式建模验证。

输入证据：冻结v20的R3/v06实际提取清单及恢复清单哈希已核对；B27完整112引用仍一致。这里仅核对已有提取记录，未新重开Blender，也不代表已经完成实体或视觉检查。所有物理实现由另发模型合同启动，B27不变。
