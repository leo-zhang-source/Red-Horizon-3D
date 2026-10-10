# v07 材质、表面、平滑与倒角修复

## 文件与来源

按最后指示，以 2026-09-07_2223_airframe_shape_v06 为唯一源工程；不采用早先文本指定的 v03。交付版本顺延为 v07，保留 v06 的全部形体及细节修复。

源文件：`/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-07_2223_airframe_shape_v06/models/Red_Horizon_ARES07_Aircraft_v06.blend`

最终模型：`/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-08_0759_material_surface_refinement_v07/models/Red_Horizon_ARES07_Aircraft_v07.blend`

v06 SHA-256：`fbd9ca5e9d197bd2521ca354ea7601266ed966b8e168f635ae1c9773e723bd54`

v07 SHA-256：`ba61121f209e0f9043b9c6485efffc28eda8242d5e88980ea10f6f3ae564277e`

## 实施结果

- 原对象 2252 个，输出 2252 个，未新增或删除场景对象。
- 主机身、机翼、机头、机尾、座舱玻璃、电线、楼梯、门体的原始顶点和拓扑均保持不变。
- 仅 52 个经名字与集合核对的圆形对象设置曲面平滑，共 1228 个侧壁面；端盖和装甲保持硬边，35°锐边分隔。没有全局平滑、细分或 Weighted Normal。
- 25 个薄片目标重新审查，仅 12 个仍过大的倒角被缩小；v06 已修复的小倒角保留。保持 2 段、30°角度限制及 Clamp Overlap。
- 368 个材质槽分配变更，完整清单见下文。
- 主装甲材质的 11 个用户均已核实为飞机表面，包括 v06 新增机鼻肩部装甲及进气框上的装甲材质槽；因此本次允许在该已核实的材质内部调整节点。
- 没有修改通用 carbon black、aged graphite、原 rusted copper、原安全黄、通用 oxblood、玻璃、machined rims 或混凝土地面的节点。
- 轮胎采用细微橡胶颗粒，不使用密集裂地纹理；没有添加新的油迹、掉漆片或随机道具。

## 实际材质参数

以下为线性材质数值；粗糙度与颜色范围通过节点连接控制。完整节点、连接、ColorRamp 端点记录在 data/material_changes_v07.json 的 actual_nodes。

### Aircraft | main oxblood armor（修改已有）

```json
{
  "base_color": [
    0.27,
    0.065,
    0.037
  ],
  "metallic": 0.65,
  "roughness_range": [
    0.5,
    0.62
  ],
  "color_variation_fraction": 0.11,
  "coordinate": "Object / local metres",
  "color_noise_scale": 1.15,
  "fine_noise_scale": 18,
  "bump_strength": 0.09,
  "bump_distance_m": 0.01
}
```

### Aircraft | dark engine gunmetal（复制新建）

```json
{
  "base_color": [
    0.042,
    0.052,
    0.06
  ],
  "metallic": 0.72,
  "roughness_range": [
    0.44,
    0.52
  ],
  "color_variation_fraction": 0.07,
  "coordinate": "Object / local metres",
  "color_noise_scale": 1.8,
  "fine_noise_scale": 25,
  "bump_strength": 0.07,
  "bump_distance_m": 0.004
}
```

### Rubber | cracked tyre（修改已有）

```json
{
  "base_color": [
    0.018,
    0.022,
    0.024
  ],
  "metallic": 0.01,
  "roughness_range": [
    0.78,
    0.94
  ],
  "color_variation_fraction": 0.08,
  "coordinate": "Object / local metres",
  "color_noise_scale": 5,
  "fine_noise_scale": 80,
  "bump_strength": 0.1,
  "bump_distance_m": 0.0018
}
```

### Floor | dried hydraulic oil（复制新建）

```json
{
  "metallic": 0,
  "center_color": [
    0.02,
    0.014,
    0.011
  ],
  "edge_color": [
    0.045,
    0.032,
    0.022
  ],
  "roughness_center": [
    0.345,
    0.415
  ],
  "roughness_edge": [
    0.695,
    0.765
  ],
  "mask": "footprint radius with restrained Object noise; no displacement"
}
```

### Door | oxidised oxblood（复制新建）

```json
{
  "base_color": [
    0.27,
    0.065,
    0.037
  ],
  "metallic": 0.6,
  "roughness_range": [
    0.56,
    0.66
  ],
  "color_variation_fraction": 0.07,
  "coordinate": "Object / local metres",
  "color_noise_scale": 1,
  "fine_noise_scale": 16,
  "bump_strength": 0.075,
  "bump_distance_m": 0.008
}
```

### Paint | safety ochre metal（复制新建）

```json
{
  "base_color": [
    0.7,
    0.43,
    0.095
  ],
  "metallic": 0.06,
  "roughness_range": [
    0.58,
    0.72
  ],
  "color_variation_fraction": 0.07,
  "coordinate": "Object / local metres",
  "color_noise_scale": 1.4,
  "fine_noise_scale": 25,
  "bump_strength": 0.07,
  "bump_distance_m": 0.0025
}
```

### Markings | safety ochre floor（复制新建）

```json
{
  "base_color": [
    0.7,
    0.43,
    0.095
  ],
  "metallic": 0,
  "roughness_range": [
    0.72,
    0.88
  ],
  "color_variation_fraction": 0.06,
  "coordinate": "Object / local metres",
  "color_noise_scale": 1.4,
  "fine_noise_scale": 30,
  "bump_strength": 0.05,
  "bump_distance_m": 0.001
}
```

### Damage | light contact oxidation（复制新建）

```json
{
  "bare_metallic": 0.8,
  "oxide_metallic": 0.1,
  "bare_roughness": 0.43,
  "oxide_roughness": 0.87,
  "bare_color": [
    0.16,
    0.145,
    0.12
  ],
  "oxide_color": [
    0.23,
    0.085,
    0.031
  ],
  "bump_distance_m": 0.002,
  "mask": "area-calibrated physical joint/end bands, local AO, then secondary grain",
  "estimated_coverage_target": 0.1
}
```

### Damage | localized fracture rust（复制新建）

```json
{
  "bare_metallic": 0.8,
  "oxide_metallic": 0.1,
  "bare_roughness": 0.43,
  "oxide_roughness": 0.87,
  "bare_color": [
    0.14,
    0.125,
    0.105
  ],
  "oxide_color": [
    0.23,
    0.085,
    0.031
  ],
  "bump_distance_m": 0.004,
  "mask": "area-calibrated physical joint/end bands, local AO, then secondary grain",
  "estimated_coverage_target": 0.22
}
```

## 局部锈蚀与黄色分类

- 100 个柱连接件、管夹、门柱安装座使用轻度氧化；37 个已有损坏目标使用局部重度锈蚀。
- 遮罩由物体真实局部轴上的端部/接触带产生，局部 AO 强化这些区域，噪声仅用于打散。以原始三角形面积采样校准混合覆盖，轻度目标约 10%、重度约 22%。这些是含平均噪声/AO假设的有效混合覆盖估计，不是逐像素实测锈层面积。
- 已查看发动机、近景柱连接件及损坏门导轨检查图。v06 新增喷口隔热片的既有热氧化材质保留，不将它们自动纳入重度破损名单。
- 黄色候选通过对象名与 Collection 联合分类：160 个金属结构、32 个地面标线/文字。机械臂、门锁止件和钢缆卡耳已按现有结构核实；轮挡的基材身份不明确，保留原分配。其余 44 个候选含轮挡及不属本轮类别的标签等，均保留。完整决策在 selection_review.json。

## 验证结果

- 门体最低点：修改前 7.4912877 m；修改后 7.4912877 m。
- X=-6.5 至 +6.5、Y=-32 至 -20、Z=0 至 7 的门体净空检查无相交。
- 所有原对象的世界矩阵、集合、可渲染性、原始网格几何、相机参数、灯光参数、World、AgX、曝光 -0.15 与原场景输出设置验证一致。
- 允许范围外的材质分配、平滑或修改器变更：0。原共享材质中仅经用户清单核实的主装甲与轮胎材质发生节点修改。
- 0 个对象的评估边界因获准的薄片倒角修正产生微小变化；最大 0.000 mm，原顶点均未移动。详细变化见 validation_v07.json。
- 最终对比图前后使用完全相同的相机矩阵、焦距、灯光、AgX、曝光、1600×1000 单幅分辨率、Cycles 64 samples、随机种子 17 与降噪配置，参数 JSON 已逐项比对。
- 仅 3 张正式左右对比图，每张 3200×1060（含 60 像素标题条）。第一张包含同角度发动机插图；第三张主画面保留原门口机位，另附原维修区油迹插图。两侧插图也使用相同参数。审查框与尺寸文字在渲染进程中隐藏，不改写工程设置。

## 正式对比图

- `/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-08_0759_material_surface_refinement_v07/renders/comparison/01_Aircraft_Material_BeforeAfter.png`
- `/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-08_0759_material_surface_refinement_v07/renders/comparison/02_Hangar_Overall_BeforeAfter.png`
- `/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-08_0759_material_surface_refinement_v07/renders/comparison/03_Door_Floor_BeforeAfter.png`

## 平滑对象及面数

| 对象 | 原平滑面 | 修改后平滑面 | 总面数 |
|---|---:|---:|---:|
| Aircraft_EngineBand | 0 | 24 | 26 |
| Aircraft_EngineBand.001 | 0 | 24 | 26 |
| Aircraft_EngineBand.002 | 0 | 24 | 26 |
| Aircraft_EngineBand.003 | 0 | 48 | 96 |
| Aircraft_EngineBand.004 | 0 | 48 | 96 |
| Aircraft_EngineBand.005 | 0 | 24 | 26 |
| Aircraft_EngineBand.006 | 0 | 24 | 26 |
| Aircraft_EngineBand.007 | 0 | 24 | 26 |
| Aircraft_EngineBand.008 | 0 | 48 | 96 |
| Aircraft_EngineBand.009 | 0 | 48 | 96 |
| Aircraft_EngineCore | 0 | 96 | 160 |
| Aircraft_EngineCore.001 | 0 | 96 | 160 |
| Aircraft_ExhaustInner | 0 | 32 | 34 |
| Aircraft_ExhaustInner.001 | 0 | 32 | 34 |
| Aircraft_ExhaustRim | 0 | 48 | 96 |
| Aircraft_ExhaustRim.001 | 0 | 48 | 96 |
| Aircraft_Nose_GearPiston | 0 | 16 | 18 |
| Aircraft_Nose_Tyre | 0 | 20 | 22 |
| Aircraft_Nose_Tyre.001 | 0 | 20 | 22 |
| Aircraft_Nose_WheelHub | 0 | 16 | 18 |
| Aircraft_Nose_WheelHub.001 | 0 | 16 | 18 |
| Aircraft_Port_GearPiston | 0 | 16 | 18 |
| Aircraft_Port_Tyre | 0 | 20 | 22 |
| Aircraft_Port_Tyre.001 | 0 | 20 | 22 |
| Aircraft_Port_WheelHub | 0 | 16 | 18 |
| Aircraft_Port_WheelHub.001 | 0 | 16 | 18 |
| Aircraft_Starboard_GearPiston | 0 | 16 | 18 |
| Aircraft_Starboard_Tyre | 0 | 20 | 22 |
| Aircraft_Starboard_Tyre.001 | 0 | 20 | 22 |
| Aircraft_Starboard_WheelHub | 0 | 16 | 18 |
| Aircraft_Starboard_WheelHub.001 | 0 | 16 | 18 |
| Door_DetachedRoller_Axle | 0 | 12 | 14 |
| Door_DetachedRoller_Rim | 0 | 12 | 14 |
| Door_DetachedRoller_Tyre | 0 | 12 | 14 |
| Door_HydraulicCylinder | 0 | 16 | 18 |
| Door_HydraulicPiston | 0 | 16 | 18 |
| Door_Telescopic_01_EndRoller_East | 0 | 12 | 14 |
| Door_Telescopic_01_EndRoller_West | 0 | 12 | 14 |
| Door_Telescopic_02_EndRoller_East | 0 | 12 | 14 |
| Door_Telescopic_02_EndRoller_West | 0 | 12 | 14 |
| Door_Telescopic_03_EndRoller_East | 0 | 12 | 14 |
| Door_Telescopic_03_EndRoller_West | 0 | 12 | 14 |
| Door_Telescopic_04_EndRoller_East | 0 | 12 | 14 |
| Door_Telescopic_04_EndRoller_West | 0 | 12 | 14 |
| Door_Telescopic_05_EndRoller_East | 0 | 12 | 14 |
| Door_Telescopic_05_EndRoller_West | 0 | 12 | 14 |
| Door_Telescopic_06_EndRoller_East | 0 | 12 | 14 |
| Door_Telescopic_06_EndRoller_West | 0 | 12 | 14 |
| MaintenancePlatform_Caster | 0 | 16 | 18 |
| MaintenancePlatform_Caster.001 | 0 | 16 | 18 |
| MaintenancePlatform_Caster.002 | 0 | 16 | 18 |
| MaintenancePlatform_Caster.003 | 0 | 16 | 18 |

## 倒角实际变化

| 对象 | 修改前 m | 修改后 m |
|---|---:|---:|
| Aircraft_EngineBand | 0.035000 | 0.012000 |
| Aircraft_EngineBand.001 | 0.035000 | 0.012000 |
| Aircraft_EngineBand.002 | 0.035000 | 0.012000 |
| Aircraft_EngineBand.005 | 0.035000 | 0.012000 |
| Aircraft_EngineBand.006 | 0.035000 | 0.012000 |
| Aircraft_EngineBand.007 | 0.035000 | 0.012000 |
| Aircraft_Nose_WheelHub | 0.014400 | 0.003000 |
| Aircraft_Nose_WheelHub.001 | 0.014400 | 0.003000 |
| Aircraft_Port_WheelHub | 0.014400 | 0.003000 |
| Aircraft_Port_WheelHub.001 | 0.014400 | 0.003000 |
| Aircraft_Starboard_WheelHub | 0.014400 | 0.003000 |
| Aircraft_Starboard_WheelHub.001 | 0.014400 | 0.003000 |

## 材质槽分配变化

| 对象 | 集合 | 槽 | 原材质 | 新材质 |
|---|---|---:|---|---|
| Aircraft_BellyKeel | Aircraft | 0 | Aircraft ／ load-bearing gunmetal | Aircraft ／ dark engine gunmetal |
| Aircraft_EngineCore | Aircraft | 0 | Mechanisms ／ carbon black | Aircraft ／ dark engine gunmetal |
| Aircraft_EngineCore | Aircraft | 1 | Aircraft ／ rubber seals and recesses | Aircraft ／ dark engine gunmetal |
| Aircraft_EngineCore.001 | Aircraft | 0 | Mechanisms ／ carbon black | Aircraft ／ dark engine gunmetal |
| Aircraft_EngineCore.001 | Aircraft | 1 | Aircraft ／ rubber seals and recesses | Aircraft ／ dark engine gunmetal |
| Aircraft_ExhaustRecess | Aircraft | 0 | Aircraft ／ rubber seals and recesses | Aircraft ／ dark engine gunmetal |
| Aircraft_ExhaustRecess.001 | Aircraft | 0 | Aircraft ／ rubber seals and recesses | Aircraft ／ dark engine gunmetal |
| Aircraft_IntakeDark | Aircraft | 0 | Aircraft ／ rubber seals and recesses | Aircraft ／ dark engine gunmetal |
| Aircraft_IntakeDark.001 | Aircraft | 0 | Aircraft ／ rubber seals and recesses | Aircraft ／ dark engine gunmetal |
| Floor_OilStain | Environment | 0 | Mechanisms ／ carbon black | Floor ／ dried hydraulic oil |
| Floor_OilStain.001 | Environment | 0 | Mechanisms ／ carbon black | Floor ／ dried hydraulic oil |
| Floor_OilStain.002 | Environment | 0 | Mechanisms ／ carbon black | Floor ／ dried hydraulic oil |
| Floor_OilStain.003 | Environment | 0 | Mechanisms ／ carbon black | Floor ／ dried hydraulic oil |
| Floor_OilStain.004 | Environment | 0 | Mechanisms ／ carbon black | Floor ／ dried hydraulic oil |
| Floor_OilStain.005 | Environment | 0 | Mechanisms ／ carbon black | Floor ／ dried hydraulic oil |
| Door_Telescopic_01_Armor_01 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_01_Armor_02 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_01_Armor_03 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_01_Armor_04 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_02_Armor_01 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_02_Armor_02 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_02_Armor_03 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_02_Armor_04 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_03_Armor_01 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_03_Armor_02 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_03_Armor_03 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_03_Armor_04 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_04_Armor_01 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_04_Armor_02 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_04_Armor_03 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_04_Armor_04 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_05_Armor_01 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_05_Armor_02 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_05_Armor_03 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_05_Armor_04 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_06_Armor_01 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_06_Armor_02 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_06_Armor_03 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Door_Telescopic_06_Armor_04 | Machinery | 0 | Armor ／ oxidised oxblood | Door ／ oxidised oxblood |
| Apron_EdgeStripe | Environment | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| Apron_EdgeStripe.001 | Environment | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.001 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.002 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.003 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.004 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.005 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.006 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.007 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.008 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.009 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.010 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.011 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.012 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.013 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.014 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.015 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.016 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.017 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.018 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.019 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.020 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.021 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.022 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| BayCorner_HazardStripe.023 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| Catwalk_InnerGuard_North_Post_00 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_North_Post_01 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_North_Post_02 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_North_Post_03 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_North_Post_04 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_North_Post_05 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_North_Post_06 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_North_Rail | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_North_Rail.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_South_Post_00 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_South_Post_01 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_South_Post_02 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_South_Post_03 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_South_Post_04 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_South_Post_05 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_South_Post_06 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_South_Rail | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_InnerGuard_South_Rail.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_NorthEnd_Post_00 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_NorthEnd_Post_01 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_NorthEnd_Post_02 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_NorthEnd_Rail | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_NorthEnd_Rail.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_OuterGuard_Post_00 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_OuterGuard_Post_01 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_OuterGuard_Post_02 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_OuterGuard_Post_03 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_OuterGuard_Post_04 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_OuterGuard_Post_05 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_OuterGuard_Post_06 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_OuterGuard_Post_07 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_OuterGuard_Post_08 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_OuterGuard_Post_09 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_OuterGuard_Post_10 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_OuterGuard_Post_11 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_OuterGuard_Post_12 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_OuterGuard_Rail | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_OuterGuard_Rail.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_WalkingStrip | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_WalkingStrip.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_WalkingStrip.002 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_WalkingStrip.003 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Catwalk_WalkingStrip.004 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.002 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.003 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.004 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.005 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.006 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.007 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.008 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.009 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.010 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.011 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.012 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.013 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.014 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.015 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.016 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.017 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.018 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.019 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.020 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_SafetySleeve.021 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Cover_EngineCradleUpright | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Cover_EngineCradleUpright.001 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Crane_BridgeGirder | Overhead_Crane | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Crane_BridgeGirder.001 | Overhead_Crane | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Crane_HookBlock | Overhead_Crane | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Door_SafetyCable_PanelClevis | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Door_SafetyCable_WallClevis | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Door_SafetyPawl_Heel_East | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Door_SafetyPawl_Heel_West | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Door_SafetyPawl_Toe_East | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Door_SafetyPawl_Toe_West | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Lower_Handrail | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Lower_Handrail.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Lower_MidRail | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Lower_MidRail.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Lower_RailPost | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Lower_RailPost.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Lower_RailPost.002 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Lower_RailPost.003 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Lower_RailPost.004 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Lower_RailPost.005 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Lower_RailPost.006 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Lower_RailPost.007 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Lower_YellowNosing | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Upper_Handrail | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Upper_Handrail.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Upper_MidRail | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Upper_MidRail.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Upper_RailPost | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Upper_RailPost.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Upper_RailPost.002 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Upper_RailPost.003 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Upper_RailPost.004 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Upper_RailPost.005 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Upper_RailPost.006 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Upper_RailPost.007 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EastStair_Upper_YellowNosing | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EnginePanelCradle_Support | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| EnginePanelCradle_Support.001 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Floor_MaintenanceDesignation | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| Floor_StoresDesignation | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| MaintenanceBay_EndEdge | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| MaintenanceBay_EndEdge.001 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| MaintenanceBay_LongEdge | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| MaintenanceBay_LongEdge.001 | Architecture | 0 | Markings ／ faded safety ochre | Markings ／ safety ochre floor |
| MaintenancePlatform_Access_Handrail | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_Access_Handrail.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_Access_MidRail | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_Access_MidRail.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_Access_RailPost | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_Access_RailPost.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_Access_RailPost.002 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_Access_RailPost.003 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_Access_RailPost.004 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_Access_RailPost.005 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_Access_TopTerminalPost_L | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_Access_TopTerminalPost_R | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_Access_YellowNosing | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_PortOuter_Post_00 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_PortOuter_Post_01 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_PortOuter_Post_02 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_PortOuter_Post_03 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_PortOuter_Post_04 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_PortOuter_Rail | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_PortOuter_Rail.001 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_PortRear_Post_00 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_PortRear_Post_01 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_PortRear_Post_02 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_PortRear_Rail | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MaintenancePlatform_PortRear_Rail.001 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MidLanding_Guard_Post_00 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MidLanding_Guard_Post_00.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MidLanding_Guard_Post_01 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MidLanding_Guard_Post_01.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MidLanding_Guard_Post_02 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MidLanding_Guard_Post_02.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MidLanding_Guard_Rail | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MidLanding_Guard_Rail.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MidLanding_Guard_Rail.002 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| MidLanding_Guard_Rail.003 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Robot_ArmSegment_0 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Robot_ArmSegment_1 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Robot_ArmSegment_2 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Robot_ArmSegment_3 | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Robot_ServiceBase | Machinery | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| StorageRack_ShelfLip | Props | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| StorageRack_ShelfLip.001 | Props | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| StorageRack_ShelfLip.002 | Props | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| StorageRack_ShelfLip.003 | Props | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| StorageRack_ShelfLip.004 | Props | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| StorageRack_ShelfLip.005 | Props | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| TopLanding_InnerGuard_Post_00 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| TopLanding_InnerGuard_Post_01 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| TopLanding_InnerGuard_Post_02 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| TopLanding_InnerGuard_Rail | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| TopLanding_InnerGuard_Rail.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| TopLanding_OuterGuard_Post_00 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| TopLanding_OuterGuard_Post_01 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| TopLanding_OuterGuard_Post_02 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| TopLanding_OuterGuard_Rail | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| TopLanding_OuterGuard_Rail.001 | Structural | 0 | Markings ／ faded safety ochre | Paint ／ safety ochre metal |
| Column_BoltedJoint | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.001 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.002 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.003 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.004 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.005 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.006 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.007 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.008 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.009 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.010 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.011 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.012 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.013 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.014 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.015 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.016 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.017 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.018 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.019 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.020 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.021 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.022 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.023 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.024 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.025 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.026 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.027 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.028 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.029 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.030 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.031 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.032 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.033 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.034 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.035 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.036 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.037 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.038 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.039 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.040 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.041 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.042 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.043 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.044 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.045 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.046 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.047 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.048 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.049 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.050 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.051 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.052 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.053 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.054 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.055 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.056 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.057 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.058 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.059 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.060 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.061 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.062 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.063 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.064 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Column_BoltedJoint.065 | Structural | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Door_TrackAnchor | Architecture | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Door_TrackAnchor.001 | Architecture | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.001 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.002 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.003 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.004 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.005 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.006 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.007 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.008 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.009 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.010 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.011 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.012 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.013 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.014 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.015 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.016 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.017 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.018 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.019 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.020 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.021 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.022 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.023 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.024 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.025 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.026 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.027 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.028 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.029 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.030 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| West_PipeClamp.031 | Machinery | 0 | Damage ／ rusted copper | Damage ／ light contact oxidation |
| Aircraft_ExposedEngineRib | Aircraft | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Aircraft_ExposedEngineRib.001 | Aircraft | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Aircraft_ExposedEngineRib.002 | Aircraft | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Aircraft_ExposedEngineRib.003 | Aircraft | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Aircraft_ExposedEngineRib.004 | Aircraft | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_BuckledWallStud | Structural | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_BuckledWallStudReturn | Structural | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_LiftScissorA | Machinery | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_LiftScissorB | Machinery | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_00 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_01 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_02 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_03 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_04 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_05 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_06 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_07 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_08 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_09 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_10 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_11 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_12 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_13 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_14 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_15 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_MetalDebris_16 | Props | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Damage_TornWallPanel | Architecture | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Door_GroundedFragment_02 | Machinery | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Door_GroundedFragment_03 | Machinery | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Door_GroundedFragment_05 | Machinery | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Door_GroundedFragment_06 | Machinery | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Door_GroundedFragment_08 | Machinery | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Door_GroundedFragment_09 | Machinery | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Door_RollerScrape_0 | Machinery | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Door_RollerScrape_1 | Machinery | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Door_RollerScrape_2 | Machinery | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |
| Door_TornBracket_WallHalf | Machinery | 0 | Damage ／ rusted copper | Damage ／ localized fracture rust |

## 原材质节点变化的直接用户

- Aircraft | main oxblood armor：Aircraft_CantedTailFin, Aircraft_CantedTailFin.001, Aircraft_EngineArmor, Aircraft_EngineArmor.001, Aircraft_IntakeSurround, Aircraft_IntakeSurround.001, Aircraft_Main, Aircraft_Port_NoseShoulderChine, Aircraft_Port_SweptWing, Aircraft_Starboard_NoseShoulderChine, Aircraft_Starboard_SweptWing
- Rubber | cracked tyre：Aircraft_Nose_Tyre, Aircraft_Nose_Tyre.001, Aircraft_Port_Tyre, Aircraft_Port_Tyre.001, Aircraft_Starboard_Tyre, Aircraft_Starboard_Tyre.001, MaintenancePlatform_Caster, MaintenancePlatform_Caster.001, MaintenancePlatform_Caster.002, MaintenancePlatform_Caster.003

## 未执行项目及原因

- Aircraft_DorsalAccessPlate: v06 bevel already restrained; retained 0.01 m
- Aircraft_EngineBand.003: v06 bevel already restrained; retained 0.002 m
- Aircraft_EngineBand.004: v06 bevel already restrained; retained 0.002 m
- Aircraft_EngineBand.008: v06 bevel already restrained; retained 0.002 m
- Aircraft_EngineBand.009: v06 bevel already restrained; retained 0.002 m
- Aircraft_ExhaustInner: v06 bevel already restrained; retained 0.003 m
- Aircraft_ExhaustInner.001: v06 bevel already restrained; retained 0.003 m
- Aircraft_ExhaustRecess: v06 bevel already restrained; retained 0.004 m
- Aircraft_ExhaustRecess.001: v06 bevel already restrained; retained 0.004 m
- Aircraft_WingLeadingWear: v06 bevel already restrained; retained 0.003 m
- Aircraft_WingLeadingWear.001: v06 bevel already restrained; retained 0.003 m
- Aircraft_WingServicePanel: v06 bevel already restrained; retained 0.003 m
- Aircraft_WingServicePanel.001: v06 bevel already restrained; retained 0.003 m
- Wheel chocks retain original material: ambiguous substrate; reviewed metal arms / safety pawls use metal paint.
- No new radial segments: preserve v06 silhouette; inspect selectively smoothed existing 20–24 segment wheels/rims.
- v06 centre exhaust cones are graphite, not the old rust discs; preserved that assignment.
- No uniform paint chips added; existing leading edges and door LowerWearEdge retained.

## 范围说明

本轮不修复源工程中新的建模或结构问题，不改变 v06 的形体设计。检查覆盖本轮表面修改与原场景保持性，不等同于全场景物理碰撞仿真。还原时重新打开未改写的 v06 即可。
