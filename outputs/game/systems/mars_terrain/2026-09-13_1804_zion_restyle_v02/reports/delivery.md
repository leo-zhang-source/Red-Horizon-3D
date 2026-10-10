# 交付：火星地表 v02（Zion / Bryce 风格）

用户 2026-09-13 18:04 对计划批次 `2026-09-13_1637_zion_restyle_plan_v01` 回复“按推荐执行”：
1. 配色 R+：照片里的岩石色当本色，岩层之间色差加大 35%；
2. 接受“比照片暗一档、偏橙”：天空、太阳、机库灯光（main.tscn）不动；
3. 砂岩只留交错层理细纹，去掉裂缝。

## 改了什么

只改 `godot_project/场景/火星地表/`（改前备份在 `backups/`，输入哈希在 `data/inputs_before.json`）：

| 文件 | 改动 |
|---|---|
| `mars_terrain_generator.gd` | 重写：侵蚀土丘与冲沟、砂岩穹丘、台地、U 形干河床、平底峡谷、少量淡化陨石坑；删除 90 m 锯齿沙丘和山脉；岩层色带、碎屑、砂岩上下色、按 LOD 归一的凹凸明暗；碎石改为小而浅的碎石。公开接口（`height_at`、`build_chunk`、`craters_near`、`zone_distance` 等）不变；保留旧沙地模式（`replace_hangar_patch = false`） |
| `mars_terrain.gdshader` | 重写：砂岩交错层理细纹（拉伸噪声等值线、两组方向）、低对比色调与颗粒、更通透的近处雾；无裂缝 |
| `mars_rock.gdshader` | 新增：碎石与地面共用雾 |
| `mars_terrain_settings.gd` | 删除 `dune_height`、`dune_wavelength`、`wind_direction_deg`、`mountain_height`、`mountain_coverage`、`mesa_step_height` 和 v01 五色；新增“地形形状”“岩层颜色”“空气与细纹”三组参数，默认值即 R+ |
| `mars_terrain_streamer.gd` | 碎石材质改为 `mars_rock.gdshader`；雾参数、`haze_scale`、`haze_sky_mix`、`stripe_strength` 同步到材质 |
| `README.md` | 参数表与说明更新 |

`default_mars_terrain.tres`、`mars_terrain.tscn`、`mars_rock_meshes.gd` 未改。`main.tscn`、`hangar_intro_3d.tscn`、飞行脚本、机库外观均未改（`data/protected_files_after.json`）。

## 验证

见 [test_report.md](test_report.md)。要点：
- 地表自检：单元 22/22、流式 17/17。
- 飞行会话全部回归通过；机库集成检查 2 项、validate_flight 1 项失败，在 v01 地形副本里 A/B 同样失败，原因分别是机库外观新停机坪和 v12 关闭距离限制后的过时期望，与地形无关。
- 二维重复度 v01 0.48–0.49 → v02 0.21–0.25。
- 实现与已批准的 R+ 原型逐位一致（3 张 1 km 高度图最大差 0 m）；地面平均色每通道差 ≤ 0.011。
- 机库室内不看室外的机位逐像素不变；只有门洞和墙顶板缝里看到的室外地形变了。
- 帧时间：机库附近 ±0.4 ms；野外低空 +1.1–1.3 ms（3420×2146，仍在 8 ms 内）。
- 前后对比：`previews/before_after_v02.jpg`。

## 怎么看

在 Godot 里按 F5，从机库门口往外看，或按 E 登机后按住 W 出库、自由飞行出去。参数在 `default_mars_terrain.tres` 的 Inspector 里调（说明见 `场景/火星地表/README.md`）。
