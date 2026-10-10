# 机库外观（07 号机库）

在 v11 机库外面生成：拱形屋顶、波纹墙板和立柱、带警示条的门框和门头泛光灯、东侧车间、西侧人员气闸、门前停机坪（画线、蓝色边灯、两根泛光灯杆、风向袋）、07 和 RED HORIZON 大字，以及西侧风暴破口的临时修补（补板、篷布、绑带、沙袋、脚手架）。

v11 模型、室内、`main.tscn` 的灯光和环境都不改。F5 场景 `场景/机库开场3D/hangar_intro_3d.tscn` 里只多了一个 `HangarExterior` 节点。

## 怎么看

- 按 F5，走出大门回头看；或者登机出库后，在自由飞行里绕机库飞一圈。
- 外观是运行时生成的（约 0.1–0.2 秒），**在编辑器里打开场景看不到**，要按 F5 运行。

## 怎么改

停止游戏，在 `hangar_intro_3d.tscn` 里选中 `HangarExterior` 节点，在检查器里改，再按 F5。

| 分组 | 参数 | 默认 | 作用 |
|---|---|---|---|
| 屋顶 | `arch_rise` | 6.0 | 拱顶比旧平顶高出多少米；屋脊约为 15.3 + 这个值 |
| 屋顶 | `overhang_side` / `overhang_front` / `overhang_rear` | 0.8 / 1.0 / 0.6 | 屋檐伸出墙外的距离（米） |
| 颜色 | `cladding_color`、`roof_color`、`accent_color`、`steel_color` | 浅暖灰 / 灰 / ARES 橙红 / 深灰 | 墙板、屋面、拱框和腰线、钢构 |
| 颜色 | `number_color`、`tarp_color` | 奶白 / 褪色蓝 | 07 数字、修补篷布 |
| 开关 | `build_annex`、`build_airlock`、`build_apron` | 开 | 东侧车间、西侧气闸、门前停机坪那一套 |
| 开关 | `build_repair` | 开 | 风暴破口的临时修补；关掉则破口保持撕裂敞开 |
| 开关 | `show_lettering` | 开 | 07 和 RED HORIZON 大字 |
| 开关 | `repair_visible_inside` | 关 | 打开后，室内抬头看破口看到的是篷布，不再是天空 |
| 开关 | `hide_from_inside` | 开 | 见下一节；关掉会让室内透过缝隙看到新外壳 |
| 开关 | `collision_enabled` | 开 | 新屋顶、门框、车间、气闸、灯杆等的碰撞 |
| 灯 | `lights_enabled`、`flood_energy` | 开、4.5 | 门头 2 盏和灯杆 2 盏泛光灯（都不投影） |
| 灯 | `beacon_flashes_per_second` | 0.67 | 红色航空障碍灯每秒闪几次 |
| 灯 | `sign_font` | 空 | 大字字体；不设就用系统字体：数字 DIN Condensed，文字 Avenir Next Condensed |

## 室内为什么看不到新外壳

旧屋顶板之间有 6 厘米的缝，墙顶还有 3 厘米的缝，西侧还有风暴破口。新外壳盖在旧外壳外面，本来会从这些缝里和破口里被室内看到。所以镜头在机库室内范围时，只保留从大门能看到的部分（门框、门头、泛光灯、停机坪、灯杆、风向袋），其余外观先隐藏，也不投影；镜头一出大门就全部显示。

计划批次对比过：只藏底面、只藏屋顶层都还会漏；按这条规则，看不到大门的室内机位与改前逐像素相同。

## 碰撞

一个 `StaticBody3D`（层 1，与 v11 机库相同），地面玩家、出库扫掠、自由飞行和追尾镜头都会碰到它。停机坪可走的高度仍是 0，门口没有台阶。边灯、风向袋的布、大字没有碰撞。

## 文件

| 文件 | 作用 |
|---|---|
| `hangar_exterior.tscn` | 场景，根节点 `HangarExterior` |
| `hangar_exterior.gd` | 生成外观、碰撞和灯；参数就是上面的表 |
| `exterior_metal.gdshader` | 波纹金属板：波纹、板缝、尘痕、墙脚和屋顶积尘 |

贴图直接引用 `场景/机库开场3D/art/` 里 v11 的灰度污渍贴图，没有复制。

## 已知限制

- 编辑器里看不到外观（运行时生成）。
- 大字用 macOS 自带的系统字体：数字 DIN Condensed，文字 Avenir Next Condensed。DIN Condensed 的大写 N 在 TextMesh 里三角化失败（会少一个字母），所以文字不用它。没有这些字体的电脑会换成别的字体，字形会不一样。
- 自由飞行的离地保护只认地形、不认机库；屋脊比原来高约 6 米，低空撞机库会更早被挡停。
- 实现批次：`outputs/game/levels/red_horizon_hangar/exterior/2026-09-13_1341_exterior_v01/`。
