# ARES-07 v05 尾部喷口与机炮外观细化

按两张截图定位尾部喷口和侧面炮管；沿用 v04 的飞机轮廓、机库布局与低多边形工业材质。

## 文件

输入：`/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-07_1342_local_connections_v04/models/Red_Horizon_ARES07_Aircraft_v04.blend`

输出：`/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-07_1826_exhaust_cannon_detail_v05/models/Red_Horizon_ARES07_Aircraft_v05.blend`

## 本轮修改

- 双侧喷口：将后部实心遮挡改为真正环形结构；增加内收喉道、分瓣隔热衬片、中心锥支撑、固定环和外缘紧固件。保留原喷口外圈与发动机外轮廓。
- 双侧炮管：增加真实内孔、炮口磨损环、带开槽的外护套、两端固定环、机匣接口及小型检修盖、紧固件和识别标记。保持原纵向长度。
- 使用现有金属、深灰、铜锈和少量警示黄材质；没有增加发光效果或修改场景灯光。
- 修改 12 个原对象，新增 110 个可编辑网格对象及 3 个检查相机；没有删除原有对象。

## 检查结果

- 2116 个非目标原对象的记录属性与几何指纹保持一致；原相机、门、楼梯、玻璃和电线未修改。
- 122 个本轮修改或新增网格通过闭合边及非零体积检查。
- 新增左右配对零件的评估表面最大镜像偏差 0.607 mm（包含倒角计算）。
- 双侧射线检查：喷口从前缘至背板约 0.805 m；中心锥位于开口内部；炮口内孔可见深度约 0.351 m。
- 门体对象与 X±6.5 m、Y=-32 至 -20 m、Z=0 至 7 m 净空的包围范围相交数量为 0。
- 输入 v04 的 SHA-256 未改变。
- 三个相同角度分别输出 v04 对照图及 v05 Cycles 渲染；正式图为 1600×1000、64 samples、降噪。

## 原对象修改清单

- `Aircraft_EngineBand.003`
- `Aircraft_EngineBand.004`
- `Aircraft_EngineBand.008`
- `Aircraft_EngineBand.009`
- `Aircraft_EngineCore`
- `Aircraft_EngineCore.001`
- `Aircraft_ExhaustInner`
- `Aircraft_ExhaustInner.001`
- `Aircraft_ExhaustRecess`
- `Aircraft_ExhaustRecess.001`
- `Aircraft_GunBarrel`
- `Aircraft_GunBarrel.001`

## 渲染

- `/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-07_1826_exhaust_cannon_detail_v05/renders/final/01_Exhaust_Close_v05.png`
- `/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-07_1826_exhaust_cannon_detail_v05/renders/final/02_Cannon_Close_v05.png`
- `/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-07_1826_exhaust_cannon_detail_v05/renders/final/03_Rear_Pair_v05.png`

## 验证范围与限制

本轮是可编辑游戏场景的局部外观细化，不是可制造机械设计。自动检查覆盖本轮网格闭合、对称、孔腔深度与门净空；不等同于全场景精确接触仿真。部件安装处保留必要的嵌接，视觉接缝以三个局部渲染复核。

完整新建对象列表位于 `data/change_manifest.json`，数值检查位于 `data/validation.json`。
