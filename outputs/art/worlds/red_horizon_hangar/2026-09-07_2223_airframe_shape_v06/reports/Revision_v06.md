# ARES-07 v06：机头与机尾形体调整

## 输入与输出

输入：`/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-07_1826_exhaust_cannon_detail_v05/models/Red_Horizon_ARES07_Aircraft_v05.blend`

输出：`/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-07_2223_airframe_shape_v06/models/Red_Horizon_ARES07_Aircraft_v06.blend`

## 形体修改

- 重建主机身的纵向截面。机头由少量截面组成的直线楔体，调整为分段凸起、逐渐收窄的装甲鼻部；保留原来的最前端位置。
- 重新贴合机头顶部检修盖和后缘接缝，增加两侧肩部折面及鼻罩连接缝。
- 中央机尾从后段逐步收束，末端宽度由约 1.8 m 缩至约 0.48 m，形成紧凑的尾端结构。
- 调整 6 根尾翼根部连接梁，增加左右成对的渐变根部整流装甲，以及跟随机尾斜面的检修蒙皮。
- 重建机腹下部截面，整理截面上下倒角交叠，并与抬升的尾部底面接合。
- 保留双发动机和双垂尾布局、原翼面、v05 喷口与炮管、玻璃和电线；现有材质及灯光未改变。
- 修改 10 个已有对象；新建 7 个可编辑网格、4 个局部检查相机。未删除原对象。

## 验证

- 飞机评估外包尺寸：翼展 10.7806 m、长度 11.5000 m、高度 4.6454 m；三轴外包尺寸相对输入差值均为 0。
- 17 个修改或新增网格通过闭合边、非零体积和退化面检查。
- 机头与尾部配对网格左右对称。主机身布尔与倒角后的最大镜像表面偏差约 3.08 mm。
- 座舱保留原开口边界与约 2.18 m 内部底面，没有新机身表面封堵玻璃下方空间。
- 2231 个非目标原对象的几何、变换、材质分配等记录属性保持一致。
- 门体零件与 13×7 m 中央净空的包围范围相交数量为 0。机库布局、楼梯、门、相机与灯光不变。
- 原始 v05 文件 SHA-256 未改变，输出独立 v06 批次。
- 6 张正式图均为 Cycles、1600×1000、64 samples、降噪；另外提供 4 张相同局部角度的 v05 修改前预览。

## 实际修改对象

- `Aircraft_BellyKeel`
- `Aircraft_Main`
- `Aircraft_NoseAccessRearSeam`
- `Aircraft_NoseDorsalAccess`
- `Aircraft_Port_TailRootBridge_0`
- `Aircraft_Port_TailRootBridge_1`
- `Aircraft_Port_TailRootBridge_2`
- `Aircraft_Starboard_TailRootBridge_0`
- `Aircraft_Starboard_TailRootBridge_1`
- `Aircraft_Starboard_TailRootBridge_2`

## 新建对象

- `Aircraft_Nose_RadomeJoint`
- `Aircraft_Port_NoseShoulderChine`
- `Aircraft_Port_TailRootFairing`
- `Aircraft_Starboard_NoseShoulderChine`
- `Aircraft_Starboard_TailRootFairing`
- `Aircraft_Tail_DorsalServiceSkin`
- `Aircraft_Tail_TerminalBulkhead`
- `Camera_v06_01_Front_Quarter`
- `Camera_v06_02_Nose_Close`
- `Camera_v06_03_Tail_Quarter`
- `Camera_v06_04_Rear_Profile`

## 正式图路径

- 整体前侧视角：`/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-07_2223_airframe_shape_v06/renders/final/01_Front_Quarter_v06.png`
- 机头截面与座舱衔接：`/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-07_2223_airframe_shape_v06/renders/final/02_Nose_Close_v06.png`
- 机尾收束与尾翼根部：`/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-07_2223_airframe_shape_v06/renders/final/03_Tail_Quarter_v06.png`
- 后视轮廓：`/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-07_2223_airframe_shape_v06/renders/final/04_Rear_Profile_v06.png`
- 原玩家视角 · 1.75 m：`/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-07_2223_airframe_shape_v06/renders/final/05_Player_v06.png`
- 原高处总览：`/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-07_2223_airframe_shape_v06/renders/final/06_Overview_v06.png`

## 验证范围

本轮重点为机头、机尾和相关连接结构。保留低多边形折面，不采用整体细分平滑。自动检查覆盖本轮网格质量、外包尺寸、对称、座舱开口和门净空；不代表全场景逐三角形物理接触仿真。结构连接允许小范围安装嵌接，视觉效果通过局部及主镜头复核。
