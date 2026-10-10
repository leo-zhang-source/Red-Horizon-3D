# v10 机库细节与做旧

**输入批次**：`outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/models/Red_Horizon_ARES07_Aircraft_v08.blend`
（灯光/场景生成沿用 `2026-09-08_2037_godot_scene_lighting_v02`，玩家与碰撞沿用 `2026-09-08_2210_player_controller_v01`）

**正式输出**
| 文件 | 说明 |
|---|---|
| `models/Red_Horizon_ARES07_v10.blend` | v10 主工程 |
| `textures/*.png` | 8 类程序化贴图，23 张，10 MB |
| `godot_project/assets/Red_Horizon_ARES07_Godot_v10.glb` | 导出的 GLB，39 MB（已同步到根目录 `godot_project/`） |
| `renders/final/` | 9 张 Cycles 交付图 |
| `renders/godot/` | 9 张引擎内实拍，机位与上面一一对应 |
| `renders/preview/v08/`、`v10/` | 同机位前后对照 |

原则：**只做加法**。没有移动任何原有网格的顶点，v08 的建筑、飞机、机械臂几何原样保留，所以碰撞和 Godot 场景结构继续有效。新增物件全部在 `Detail_v10` 集合下，可整组隐藏。

## 1. 工具架

原来的工具墙是 7 个完全一样的 T 形占位件（见 `renders/preview/v08/01_toolwall.png`）。

- 删掉 14 个占位件，换成 **20 件不同工具**：3 种规格梅花/开口扳手、管钳、圆头锤、胶锤、撬棍、活扳手、铁皮剪、钢锯、一字/十字螺丝刀、扭力扳手、卡尺、C 型夹、黄油枪、手电钻、套筒排、线圈、手套。挂两排，按各自真实宽度排布，长工具下方不再挂小工具。
- 工作台面加 11 件：台钳、开盖工具箱（带托盘和套筒）、油壶、五金罐、抹布、散螺栓、工作灯、写字板、拆下来的机架件，外加两件"随手放着没挂回去"的扳手和螺丝刀。
- 两台**带轮工具车**（机身旁 + 工作台旁），车顶有扳手和抹布。

工具尺寸按真实比例：梅花扳手 0.24 m、撬棍 0.75 m，而不是原来一律 0.53 m。

## 2. 储物架

v08 的 6 层货架塞满了 17 个一模一样的弹药箱。清掉其中 **6 个箱位**（两个架子、三层各取一处），补进 **17 件不同库存**：液压软管盘、润滑油桶、油壶、木箱、备用蒙皮堆、零件盘、电缆盘、滤芯排、水桶、起落架销架、闭合工具箱。空位由脚本按现有箱体的实际包围盒算出来，不是手填坐标。

## 3. 做旧

设定是刚重新启用的废弃机库，所以方向是**更暗、更脏、掉色**，不是加滤镜。

**贴图**（`scripts/texlib.py` + `make_textures.py`，纯 numpy，无外部依赖）
8 类可平铺贴图，每类含 albedo + 粗糙/金属打包图 + 法线：`concrete` `paintedmetal` `baremetal` `rustymetal` `wallpanel` `rubber` `marsdust` `glassgrime`。
51 个材质按名字映射到这 8 类，材质自己的颜色作为 `baseColorFactor` 保留，所以 8 张贴图能服务全部材质，GLB 里只有 23 张图。

风化按"**米级聚集、毫米级低对比**"做：先用一张粗噪声决定哪片区域脏，细节掩膜只决定脏的形状。第一版用圆形斑点叠加，出来是迷彩/麻子脸，换成噪声阈值化的有机岛屿后才对。

**UV**：世界空间盒状投影，平铺尺度按材质写死（地面 6.5 m、墙 3 m、工具 0.35 m），直接烘进 UV。不用 Mapping 节点——glTF/Godot 对纹理变换的支持不可靠。跨度小于 2 m 的物件加随机 UV 偏移，避免 20 个一样的箱子看起来是盖章盖出来的；建筑件不加偏移，否则相邻地板块会出现接缝。

**顶点色积灰**：每个面角烘一个 dust 项——朝上的面偏暖、朝下的面压暗、竖面下方 1.3 m 内加地面扬尘、屋顶附近加烟熏、再叠一层世界空间噪声。这是让 2400 个纯色盒子不再像一套积木的关键。走 glTF `COLOR_0`，Godot 自动开 `vertex_color_use_as_albedo`（实测 51 个材质里 48 个生效）。

**新增做旧物件**：27 处沿墙和门口的风积沙脊、119 块碎石瓦砾（按"贴墙 + 破损区加权、飞机通道扫干净"分布）、5 块掉落蒙皮、11 摊地面油渍、4 个油桶（含倾倒的）、7 根从桁架垂下的松脱线缆、9 个熄灭的灯管。散布位置用 0.5 m 占位栅格判空，不会插进箱子或起落架里。

**掉色**：饱和度砍 5–16%、明度砍 4–38%（标线砍最狠），再朝火星尘色做**保亮度**的色相偏移。

## 3b. 第二轮调整（地面污渍 / 飞机 / 机械臂）

第一轮交付后收到的反馈：地面污渍太夸张，飞机和机械臂希望看起来新一点。

**地面**——污渍原来有三层叠在一起，全都收了：
- 散布的污渍片从 11 个减到 5 个，半径 0.35–1.05 m → 0.26–0.58 m。
- 原来其中 5 片用的是 `Damage | rusted copper`（本来是锈蚀材质，不该当油渍用），其余用 `Floor | dried hydraulic oil`——后者反照率只有 0.033，配 0.11 的地面等于一个洞。新建 `Floor | old spill`（0.062）替代，只保留 1 片真正发黑的在机位下方。
- `concrete` 贴图自带的油污层：覆盖率 0.055 → 0.035，压暗 0.46 → 0.20，染色 0.9 → 0.55。这一层每 6.5 m 重复一次，是"整片地都是渍"的主因。

实测（04_player 一条纯地面带）：明显暗于地面的像素占比 12.7% → 8.8%，最暗的 5% 相对干净地面从 0.17 提到 0.38（污渍深度浅了一半以上）。

**飞机与机械臂**——它们是在役装备，不该和封存的机库一样脏：
- `paintedmetal` / `baremetal` 两个生成器加了 `wear` 和 `soft` 参数，派生出 `paintedmetal_clean`（wear 0.18）和 `baremetal_clean`（wear 0.22）两类，512 px。只缩放损伤层，底漆颜色和粗糙度族不变。
- 关键细节：**光把破损遮罩调淡不行**——淡的硬边斑块看起来像"起皮的漆"。必须同时把遮罩边缘调软（softness 0.06 → 0.26），才会变成柔和的表面变化。第一次只调 wear=0.30 时机身仍是一片片剥落感，见 `renders/preview/v10b/10_aircraft.png` 的迭代。
- 全部 `Aircraft | *`、`Robot | *`、以及名字带 `— v08 aircraft` 的 `Metal | exposed edges` 改路由到 clean 类。
- v08 在机身上手工放了 13 处 `Damage | *` 破损贴片，这两个材质同时被机库的碎石、墙面破损和门板共用（那些地方重锈是对的）。给机身单独复制出 `Damage | rusted copper — aircraft` 和 `Damage | localized fracture rust — aircraft`，走 clean 类，机库的锈不受影响。
- 顶点积灰改成按物件给系数，`Aircraft*` / `Robot*` 只吃 40%。
- 掉色也放松：飞机 sat 0.94→0.97 / val 0.95→0.98，机械臂 0.92→0.96 / 0.92→0.97。

材质 51 → 54，贴图 23 → 29 张，GLB 40.6 → 41.4 MB。

对照图：`renders/concept/02_stain_and_corrosion_cleanup.png`（左=第一轮，右=本轮）。

## 4. 导入 Godot

```bash
BL=/Applications/Blender.app/Contents/MacOS/blender
GD=/Applications/Godot.app/Contents/MacOS/Godot
B=outputs/art/worlds/red_horizon_hangar/2026-09-08_2308_hangar_detail_aging_v10
cd "/Users/leozhang/Desktop/red horizon 3D"

python3 $B/scripts/make_textures.py --out $B/textures
"$BL" -b outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/models/Red_Horizon_ARES07_Aircraft_v08.blend \
  --python $B/scripts/build_v10.py -- --out $B/models/Red_Horizon_ARES07_v10.blend --batch $B --stage all
"$BL" -b $B/models/Red_Horizon_ARES07_v10.blend --python $B/scripts/export_godot_v10.py -- \
  --batch "$PWD/$B" --glb "$PWD/$B/godot_project/assets/Red_Horizon_ARES07_Godot_v10.glb"

cp $B/godot_project/assets/Red_Horizon_ARES07_Godot_v10.glb godot_project/assets/
"$GD" --headless --path godot_project --import
cp $B/scripts/bake_collision.gd godot_project/ && "$GD" --headless --path godot_project --script res://bake_collision.gd
rm -f godot_project/bake_collision.gd*

python3 $B/scripts/build_godot_scene.py \
  --energy-k 0.005 --fill 0.10 --ambient 1.0 --warm 0.40 --glow 0.10 --gi none \
  --player --input-map $B/data/input_map.cfg \
  --out godot_project --glb Red_Horizon_ARES07_Godot_v10.glb \
  --viewport 1280x720 --name "Red Horizon 3D"
```

按 **F5** 进主场景即可行走。`build_godot_scene.py` 是从灯光 v02 批次原样复制过来的（脚本按 `__file__` 找同批次的 `data/`，所以复制而不是改旧批次），灯光参数与 v02/玩家批次完全一致，这轮没有动灯。

## 5. 验收

| 项 | 结果 |
|---|---|
| GLB 内容 | 2451 mesh / 2530 primitive / 54 材质 / 29 张贴图；顶点属性 `POSITION NORMAL TEXCOORD_0 COLOR_0` |
| 贴图到位 | 50/54 材质有 baseColorTexture + metallicRoughnessTexture，48 有法线（缺的 4 个是自发光灯管和屏幕，本来就不该有） |
| Godot 材质 | 51/54 `vertex_color_use_as_albedo=true`，50 有 albedo 贴图，粗糙度系数全部 ≤ 1.0 |
| 碰撞重烘 | 307,444 三角面，包围盒 `(-130,-1,-30.575)…(130,15.24,175)`，与既有断言一致（塌到原点会立刻暴露） |
| 帧率 | （第一轮数据，第二轮只多了 6 张 512 贴图，未重测——重测时机器上已有两个 Godot 编辑器在跑，数字不可比）同机位同分辨率 1280×720、交替跑三轮：v02 **25.6 / 24.7 / 25.1**，v10 **20.6 / 23.2 / 18.3**。均值 25.1 → 20.7 fps，即帧时间 39.8 ms → 48.8 ms，**多花约 23%**。显存 203 MB → 292 MB |
| 玩家仍可行走 | 沿用玩家批次的 `_playtest.gd` 打真实物理帧，5 项全 PASS（落地/上楼梯/撞墙/下楼梯/飞机是实体），日志在 `logs/playtest_v10.log` |
| 掉色实测 | 货架黄漆亮度 −22%、地面 −34%、后墙 −17%，色相保持（`scripts/sample_patch.py` 取样，不靠肉眼） |

### 顺手修掉的一个老问题

v08 的 `Review_Guides` 集合里有 6 条 `Route_*` 曲线，是做评审用的走位标注，`hide_render=True`，所以 Cycles 从来不渲染它们——但**glTF 导出器不看 `hide_render`**。它们从 v02 起就被烘进了游戏场景，就是之前截图里地上那几条发白光的弧线，同时还进了碰撞网格，等于地上有几道看不见的坎。本轮导出时按"隐藏且有几何"的条件剔除（66 个 `CTRL_*` 空物体保留，留给以后做动画），碰撞面数因此从 312,244 降到 307,444。

## 6. 已知限制

- **材质是拍平的近似**。v08 有 18 个材质的颜色由噪声驱动的 Color Ramp 控制，导出时只能取一个代表色（本轮改成沿 ramp 采 9 点平均，比 v02 的取中点略准）。飞机蒙皮因此比 Cycles 里偏亮一些，已把它的明度单独压到 0.86 补偿，但不可能完全一致。
- **有实测性能代价**：帧时间比 v02 多约 23%（25.1 → 20.7 fps），显存 +88 MB。两个来源：每个材质现在要采 albedo + 粗糙/金属 + 法线三张图；以及 **818 个共享网格被拆成了独立网格**（世界空间 UV 与网格共享天然冲突，GLB 因此从 19.8 MB 涨到 39 MB）。
  想换回帧率有两个直接的旋钮：把 5 张 1024 贴图降到 512（`make_textures.py` 里的 `CLASSES`，显存立刻减一半），或对远处材质不接法线贴图。项目里原有的画质切换（F1）也还在。
  另外 v10 的三轮读数波动明显比 v02 大（18.3–23.2 vs 24.7–25.6），像是显存带宽吃紧，换机器结论可能不同。
- **动件的碰撞仍是静态的**：机库门、吊车、机械臂动起来碰撞不跟随（v08 起的老限制，本轮没动）。
- 新增的工具、货架库存、碎石都进了整块静态碰撞，能挡住玩家但不能捡起、不能推。
- 工具墙两排之间仍有空位，是按真实宽度排布 + 限制最大间隔的结果，不是漏放。
