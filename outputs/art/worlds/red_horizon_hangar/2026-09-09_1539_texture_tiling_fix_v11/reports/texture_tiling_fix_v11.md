# v11 贴图平铺修正：去掉"墙纸感"与麻点

**输入批次**：`outputs/art/worlds/red_horizon_hangar/2026-09-08_2308_hangar_detail_aging_v10`
（脚本从 v10 复制后修改；v10 的模型、贴图、渲染图一律只读）

**正式输出**
| 文件 | 说明 |
|---|---|
| `models/Red_Horizon_ARES07_v11.blend` | v11 主工程 |
| `textures/*.png` | 重做的 10 类程序化贴图，29 张，9.3 MB |
| `godot_project/assets/Red_Horizon_ARES07_Godot_v11.glb` | 40.0 MB，已同步到根目录 `godot_project/` |
| `renders/concept/01_wall_tiling_before_after.png` | 侧墙与柱子，上=v10 下=v11 |
| `renders/concept/02_rearwall_before_after.png` | 后墙，上=v10 下=v11 |
| `renders/final/`、`renders/godot/` | 11 张 Cycles 交付图与引擎内实拍，机位一一对应 |

## 反馈与诊断

两条反馈：墙面、柱子的老化纹理**太多太规则，像墙纸**；表面的**小黑点**要减少或去掉。

这不是"老化程度"的问题，是**世界空间平铺**的固有问题：贴图每 N 米原样重复一次，只要贴图里有**中频、高对比、有辨识度的斑纹**，它就会在一面 36 米长的墙上形成完美的网格，眼睛立刻锁定。v10 的 `wallpanel` 里那些下流的锈痕正好是这种斑纹，每 3 米复现一次；小黑点是 `speckle()` 的蚀坑层，同样每格重复，而且还带法线凹凸，所以看起来像规则排布的麻点。

单纯"把老化调淡"救不了——淡的网格还是网格。

## 改动

**1. 去掉麻点。** `paintedmetal`、`baremetal`、`rubber`、`wallpanel` 四类的 `speckle` 层整层删除（albedo 和高度图都删），`concrete` 的骨料点减到原来约 1/3、对比降到 0.05，`rustymetal` 的锈蚀坑减 60%，`marsdust` 的砾石减 40%（这两处的颗粒感是材质本身该有的）。

**2. 重做 `wallpanel`。** 原来靠下流锈痕 + 发丝裂纹 + 斑块撑细节，全部删掉。新版只保留两样东西：
- **低频色调**（特征尺寸接近整个平铺格），读起来是大片污渍；
- **亚厘米颗粒**（太细，形不成图案）。

中间频段——也就是 2 cm 到 50 cm 这一档——**一点不留**，因为那正是眼睛用来识别重复的尺度。

**3. 其余类的斑纹改成更大、更少、更软。** `paintedmetal` 的掉漆遮罩频率 res 13→6、软化 0.06→0.18，锈晕 13→5、软化 0.20→0.30；`baremetal` 锈斑 11→5、软化→0.32；划痕数量减半；下流锈痕从 9/12 条减到 3/4 条并加宽。

**4. 平铺尺度按物件大小自适应。** 建筑类的基础平铺放大（墙 3→8 m，柱子用的 `Damage | light contact` 1→3 m，`Metal | aged graphite` 1.8→4 m，`exposed edges` 1.2→3 m，安全黄漆 1.5→3.4 m），同时加一条上限：
```
tile = min(类平铺, 物件最大跨度 × 0.8)
```
只放大平铺会让 1.5 米的货箱只采到半格平滑区域、变成一块死板的纯色（中途实测到这个副作用，见提交记录）。加了这条上限后，货箱按自己的尺寸拿到约一格细节，而**比一格还小的物件本来就不可能显出重复**。

**5. 每个物件一个独立 UV 相位。** 不属于连续浇筑面的物件，UV 按物件名的 crc32 做偏移。这样 176 根柱子不再是同一张图的复制品，相邻墙板之间也断开了。地面板和地面标线**排除在外**——它们边对边拼接，错相位会露出缝。

**6. 顺手修掉一个不确定性 bug。** 原来用 `abs(hash(ob.name))` 做 UV 偏移和积灰噪声的种子。Python 的 str hash **每个进程都加不同的盐**，同一份源码两次构建会得到不同的贴图分布。改成 `zlib.crc32`。

**7. 老化整体再降一档。** 墙面 val 0.90→0.94、暖偏移 0.14→0.11；混凝土裂纹条数和对比也再减。


## 第二轮：放大平铺带来的副作用

第一轮把墙纸网格消掉了，但你截图里看到的还是不对——**放大平铺格子的时候，遮罩的特征也跟着放大了**。遮罩频率是按 UV 定义的（res N = 每格 N 个特征），格子从 1 m 放大到 3 m，特征就从 0.2 m 变成 0.6 m：

- 柱子上那团**巨大的深灰污斑**：`baremetal` 的油污遮罩，原本 0.2 m 的小块变成 0.6 m 的一大坨，看着像烟熏；
- 柱子上的**长条斜划痕**：划痕长度上限从 0.3 m 变成 0.9 m，成了刀疤；
- 地面**大片棕色云斑**：同理。

等于拿小尺度的网格换来了大尺度的污块，没变好。

第二轮把**所有非细颗粒图层的对比度砍掉一半以上**——风化应该读作"色调"，不该读作"斑纹"：

| 图层 | 之前 | 现在 |
|---|---|---|
| `baremetal` 油污压暗 | 0.20 | 0.07 |
| `baremetal` 划痕提亮 / 条数 | 0.18 / 55 | 0.07 / 22 |
| `baremetal` 锈斑染色 | 0.55 | 0.32 |
| `paintedmetal` 掉漆压暗 | 0.20 | 0.10 |
| `paintedmetal` 锈晕染色 | 0.45 | 0.26 |
| `concrete` 油渍压暗 / 尘染 | 0.20 / 0.45 | 0.10 / 0.24 |
| `wallpanel` 尘染 / 锈染 | 0.28 / 0.14 | 0.18 / 0.09 |

同时把**顶点积灰**也压下去了。原来竖面下方 1.3 m 内压暗 22%，结果每个柜子、每个货箱都是"下深上浅"的两段色，像泡过水：

| 顶点积灰项 | 之前 | 现在 |
|---|---|---|
| 大尺度斑驳 | 0.16 | 0.07 |
| 朝下面压暗 | 0.16 | 0.09 |
| 地面扬尘（下 1.3 m） | 0.22 | 0.10 |
| 屋顶烟熏 | 0.07 | 0.04 |
| 暖色偏移上限 | 0.75 | 0.45 |
| 压暗下限 | 0.45 | 0.70 |

验收图：`renders/godot_hi/14_wallflat.png`（正对柱子和墙，最苛刻的角度）、`12_westwall.png`（玩家视角看整条西墙）、`renders/concept/_crop_wall_hi.png`、`_crop_cabinet.png`。均为 1920x1080 引擎内实拍。

## 验收

| 项 | 结果 |
|---|---|
| 墙纸感 | 消除。对照见 `renders/concept/01_`、`02_`：v10 的规则网格在 v11 中完全不存在，只剩不规则的大片污渍 |
| 麻点 | 消除。`renders/concept/_crop_crate.png` 对应用户截图的位置，点全部没有了 |
| 大尺度污块 | 第二轮消除。柱子上的深灰烟熏团、长刀疤划痕、地面棕色云斑降到几乎看不见，见 `renders/godot_hi/14_wallflat.png` |
| 物件两段色 | 消除。顶点积灰的地面扬尘项 22% → 10%，柜子和货箱不再是下深上浅 |
| 小物件仍有细节 | 货箱、工具车在近景仍有局部掉漆（自适应平铺上限的作用） |
| GLB 内容 | 2451 mesh / 2530 primitive / 54 材质 / 29 张贴图；`POSITION NORMAL TEXCOORD_0 COLOR_0` |
| 贴图到位 | 50/54 有 baseColorTexture + metallicRoughnessTexture，48 有法线（缺的 4 个是自发光灯管和屏幕） |
| 碰撞重烘 | 307,444 三角面，包围盒 `(-130,-1,-30.575)…(130,15.24,175)`，与既有断言一致 |
| 构建可重现 | 同一份源码两次构建现在产出一致（crc32 替换掉进程内随机的 `hash()`） |

## 显示模式：改成全屏

`project.godot` 的 `display/window/size/mode` 从 0（窗口）改为 **3（全屏）**，由 `build_godot_scene.py --window-mode 3` 生成，没有手改配置文件。

实测这台机器全屏是 **3420x2146**（屏幕 3420x2224，留出菜单栏条），像素量是原来 1280x720 窗口的 **8 倍**。四档画质在全屏下的实测帧率：

| 画质档 | 3D 渲染分辨率 | 帧率 |
|---|---|---|
| 低 (scale 0.45) | 1539x966 | 46.7 fps |
| 中 (scale 0.60) | 2052x1288 | 31.4 fps |
| 高 (scale 0.80) | 2736x1717 | 18.6 fps |
| 原始 (scale 1.00) | 3420x2146 | 12.9 fps |

原来的默认档是「原始」，全屏下只有 13 fps，不能玩。所以给生成脚本加了 `--quality-preset` 开关，本次用 `--quality-preset 1` 把默认档设为**「中」**，实测全屏 **30.6 fps**。运行时按 **F1** 仍可循环四档，想要原生分辨率按到「原始」即可；F2 收起左上角读数。

注意 `player/quality.gd` 顶部那段注释说「每档都是 ~145 fps」是**旧数据**，那是加贴图之前、并且不是全屏时测的，不要照着它判断。

想改回窗口模式，重跑生成命令时把 `--window-mode 3` 换成 `--window-mode 0`（或 `2` 最大化），`--quality-preset` 一并去掉即可恢复原始档默认。

## 已知限制

- **墙面现在偏素**。中频细节是墙纸感的来源，去掉之后大墙靠结构件（柱、腰带、标识、灯具）和低频污渍撑画面。想再加细节，正确的做法是加**几何或贴花**（局部锈斑、补丁板、渗漏痕），而不是把中频斑纹放回平铺贴图里。
- 单 UV 集 + Godot 标准材质的前提下，平铺重复只能靠"放大格子 + 去掉可识别特征 + 每物件错相位"来压制，做不到真正的随机化（那需要自定义 shader 做 stochastic/hex tiling）。
- 帧率：1280x720 窗口下引擎内读数 45~145 fps（视机位而定）；全屏 3420x2146 下见上面的画质表。这些读数期间机器上可能还有你自己开的 Godot 编辑器实例，不是受控对比。
- v10 的其他已知限制（动件碰撞是静态的、材质是程序化材质的拍平近似）本轮未改动，仍然适用。

## 复现

```bash
BL=/Applications/Blender.app/Contents/MacOS/blender
GD=/Applications/Godot.app/Contents/MacOS/Godot
cd "/Users/leozhang/Desktop/red horizon 3D"
V08=outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08
V11=outputs/art/worlds/red_horizon_hangar/2026-09-09_1539_texture_tiling_fix_v11

python3 $V11/scripts/make_textures.py --out $V11/textures
"$BL" -b $V08/models/Red_Horizon_ARES07_Aircraft_v08.blend \
  --python $V11/scripts/build_v11.py -- --out $V11/models/Red_Horizon_ARES07_v11.blend --batch $V11 --stage all
"$BL" -b $V11/models/Red_Horizon_ARES07_v11.blend --python $V11/scripts/export_godot_v11.py -- \
  --batch "$PWD/$V11" --glb "$PWD/$V11/godot_project/assets/Red_Horizon_ARES07_Godot_v11.glb"

cp $V11/godot_project/assets/Red_Horizon_ARES07_Godot_v11.glb godot_project/assets/
"$GD" --headless --path godot_project --import
cp $V11/scripts/bake_collision.gd godot_project/ && "$GD" --headless --path godot_project --script res://bake_collision.gd
rm -f godot_project/bake_collision.gd*

python3 $V11/scripts/build_godot_scene.py \
  --energy-k 0.005 --fill 0.10 --ambient 1.0 --warm 0.40 --glow 0.10 --gi none \
  --player --input-map $V11/data/input_map.cfg \
  --out godot_project --glb Red_Horizon_ARES07_Godot_v11.glb \
  --viewport 1280x720 --name "Red Horizon 3D" \
  --window-mode 3 --quality-preset 1
```

`--window-mode`：0 窗口 / 2 最大化 / 3 全屏。`--quality-preset`：0 低 / 1 中 / 2 高 / 3 原始，省略则用 `quality.gd` 自己的默认（3）。
