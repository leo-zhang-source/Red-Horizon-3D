# 玩家控制器 v01

在 `godot_project/` 里加入可行走的第一人称玩家：房间与玩家都有实体、不穿模、能上下楼梯、WASD 移动 + 鼠标自由视角。

## 输入

- `godot_project/`（本项目正式 Godot 工程，灯光来自 `2026-09-08_2037_godot_scene_lighting_v02`）
- `godot_project/assets/Red_Horizon_ARES07_Godot_v02.glb`（无动画场景）

## 新增内容

| 文件 | 说明 |
|---|---|
| `godot_project/collision/hangar_collision.res` | 整个机库的碰撞体，2.4 MB，299,044 三角面 |
| `godot_project/player/player.tscn` | CharacterBody3D + 胶囊碰撞 + 身体/头部网格 + 相机 |
| `godot_project/player/player.gd` | 移动、视角、重力、跳跃、台阶跨越 |
| `godot_project/project.godot` `[input]` | 6 个输入动作 |
| `main.tscn` | 新增 `WorldCollision`（StaticBody3D）与 `Player` 实例 |

## 碰撞：为什么要烘焙

Godot 的 glTF 导入**不生成任何碰撞体**，所以在此之前整个机库是可以穿过去的。常见做法是运行时对每个 `MeshInstance3D` 调 `create_trimesh_collision()`，但这里有 2235 个网格，每次启动都做一遍不合理。

改为一次性烘焙：`scripts/bake_collision.gd` 遍历全部网格，把三角面变换到世界空间后合并成一个 `ConcavePolygonShape3D` 存成资源，`main.tscn` 里用一个 `StaticBody3D` 引用它。烘焙耗时 **398 ms**。

跳过了 **56 个厚度小于 4 mm 的贴地薄片**（地面标线、机身编号、门牌等）。它们与地面共面，参与碰撞只会让胶囊卡在无物之处。

碰撞层：世界在第 1 层，玩家在第 2 层且只检测第 1 层。

### 踩过的坑

前两次烘焙都失败，而且**没有报错、只产出了错误结果**：

1. 第一次直接读 `mi.global_transform` —— 实例化出来的场景没有加进场景树，`global_transform` 返回单位矩阵，整个机库被压塌在原点。
2. 第二次改成先 `get_root().add_child(root)` —— 在 `SceneTree._initialize()` 里加子节点仍然太早，同样报 `!is_inside_tree()`。

最终改为**手动沿层级累乘 `Node3D.transform`**，不依赖场景树。并加了包围盒断言：烘出来必须是 `(-130,-1,-30.6)…(130,15.2,175)`，塌到原点会立刻暴露。

## 玩家

`CharacterBody3D`，胶囊半径 0.32 m、高 1.75 m，眼高 1.62 m。身体是红色胶囊 + 深色面罩球体 —— 基础形体，不是角色模型。

头部放在**渲染层 2**，玩家自己的相机 `cull_mask` 排除该层。这样第一人称不会看到自己头部内壁，第三人称/影子里身体仍然完整。（先前用 `cast_shadow = SHADOWS_ONLY` 会让所有其它视角看到一个无头身体。）

### 操作

| 键 | 动作 |
|---|---|
| `W` `A` `S` `D` / 方向键 | 前后左右移动（相对视角朝向） |
| 鼠标 | 自由视角，俯仰限制 ±83° |
| `Shift` | 加速跑 |
| `空格` | 跳跃 |
| `Esc` | 释放/重新捕获鼠标 |

可在 Inspector 里调的 `@export` 参数（`player.gd`）：

| 参数 | 默认 | 作用 |
|---|---:|---|
| `walk_speed` | 3.4 | 步行速度 m/s；调大移动更快，太大容易冲过台阶 |
| `sprint_speed` | 6.2 | 按住 Shift 的速度 |
| `jump_velocity` | 4.0 | 起跳初速；约对应 0.8 m 跳跃高度 |
| `mouse_sensitivity` | 0.0022 | 视角灵敏度 |
| `ground_accel` | 14.0 | 地面加减速；调小手感更"滑" |
| `air_accel` | 2.5 | 空中操控力度 |
| `max_step_height` | 0.40 | 能跨上的最大台阶高度。机库楼梯级高 0.165 m；调大到 0.6 以上玩家会爬上货箱 |
| `eye_height` | 1.62 | 相机高度 |

### 台阶跨越

`move_and_slide()` 遇到踏步立面会直接停住，Godot 没有内建的台阶跨越。`_try_step_up()` 在**被挡住且站在地面上**时做三步试探：向上抬 `max_step_height` → 向前推进本帧位移（至少 0.12 m，否则慢速行走永远上不去）→ 向下探。只有落点法线在 `floor_max_angle` 以内才接受，否则整体放弃。

下楼梯靠 `floor_snap_length = 0.5` 吸附，不会一级一级弹跳。

## 验收

`scripts/_playtest.gd` 通过真实输入动作驱动真实物理步，走的是和真人完全相同的代码路径。

| 测试 | 结果 | 实测 |
|---|---|---|
| 落地不穿地板 | PASS | `y=0.000`，`is_on_floor=true` |
| 能走上楼梯 | PASS | 8 个朝向各走 260 帧，朝向 0° 上升 **1.647 m**，终点 `(-6.8, 1.65, -2.55)`；10 级 × 0.165 m = 1.65 m |
| 撞墙不穿模 | PASS | 停在 `z=-29.686`，后墙在 `z=-30.44`，未穿透 |
| 能走下楼梯 | PASS | 1.65 m → 0.00 m，全程最低 `y=0.00`，离地 35/260 帧 |
| 飞机是实体 | PASS | 朝机身走 3.41 m 被挡住（无阻挡约 11 m） |

原始数据在 `data/playtest_results.json`。

### 一次假通过

撞墙测试第一版把朝向写成了 `rotation.y = PI`。Godot 里 `rotation.y = 0` 才是朝 `-Z`，`PI` 是朝 `+Z` —— 玩家背对墙往空地走了 13.6 m，测试照样 PASS。修正后才真正走到墙前 0.75 m 停住。下楼梯测试第一版起点没落在平台上（落到中间某级踏步，y=0.82），判据要求下降 1 m 因而 FAIL；起点改到爬楼测出的平台位置后通过。

## 已知限制

- 身体是胶囊 + 球体，**没有骨骼和行走动画**，第三人称看是滑行的。
- 碰撞是整块静态 trimesh。场景里的活动件（机库门、吊车、机械臂）**碰撞不会跟着动**；这些物件要能动需要各自拆出独立碰撞体。
- 没有做玩家与门/梯子的交互，没有音效、没有 HUD。
- 上下楼梯时视角有轻微上下起伏（未加相机平滑），下楼梯有 35/260 帧短暂离地。
- 生成 `main.tscn` 的脚本在灯光批次里（`2026-09-08_2037_godot_scene_lighting_v02/scripts/build_godot_scene.py`），本轮给它加了 `--player` 和 `--input-map` 两个开关。

## 复现

```bash
BL=/Applications/Blender.app/Contents/MacOS/blender
GD=/Applications/Godot.app/Contents/MacOS/Godot
cd "/Users/leozhang/Desktop/red horizon 3D"

cp outputs/game/systems/player_controller/2026-09-08_2210_player_controller_v01/scripts/bake_collision.gd godot_project/
"$GD" --headless --path godot_project --script res://bake_collision.gd
rm godot_project/bake_collision.gd*

python3 outputs/game/levels/red_horizon_hangar/lighting/2026-09-08_2037_godot_scene_lighting_v02/scripts/build_godot_scene.py \
  --energy-k 0.005 --fill 0.10 --ambient 1.0 --warm 0.40 --glow 0.10 --gi none \
  --player --input-map outputs/game/systems/player_controller/2026-09-08_2210_player_controller_v01/data/input_map.cfg \
  --out godot_project --glb Red_Horizon_ARES07_Godot_v02.glb \
  --viewport 1280x720 --name "Red Horizon 3D"
```

按 **F5** 运行主场景即可行走。

---

# 追加：更大的显示窗口

用户反馈 Godot 编辑器内嵌的 Game 面板里画面太小。原因是项目窗口设成 1280×720，在大得多的面板里居中显示，四周留大片空白。

## 改动

`project.godot`：

```
window/size/viewport_width=1920
window/size/viewport_height=1080
window/size/mode=2          ; 最大化
window/size/resizable=true
```

实测启动后窗口 **3420×1936**（该显示器可用区域 3420×2224），视口尺寸与窗口一致。相机竖直视场 47.52° 是按 16:9 算的，1920×1080 与 1280×720 同为 16:9，视场不变。

另新增 `player/quality.gd`（挂在 `main.tscn` 的 `Quality` CanvasLayer 上）：`F1` 循环四档画质，`F2` 隐藏读数。左上角显示当前档位、窗口/内部分辨率和帧率。

| 档位 | 3D 渲染比例 | SSAO | MSAA | 辉光 | 雾 | 阴影灯数 |
|---|---:|:--:|:--:|:--:|:--:|---:|
| 低 | 0.45 | 关 | 关 | 关 | 关 | 1 |
| 中 | 0.60 | 关 | 关 | 开 | 开 | 3 |
| 高 | 0.80 | 关 | 开 | 开 | 开 | 6 |
| **原始（默认）** | 1.00 | 开 | 开 | 开 | 开 | 6 |

## 更正：我先前的性能结论是错的

第一次测量报出 **9.3 fps**，据此我做了一连串优化推断：查阴影成本、查是像素瓶颈还是绘制调用瓶颈、逐项关后处理、烘 VoxelGI 再关掉……并把默认档位设成了「中」（0.6 缩放）。

**这些结论都建立在一次错误的测量上。** 采样开始于加载后第 40 帧，那时 Godot 还在编译 39 个材质在深度/阴影/主渲染各通道的着色器变体，帧时间被编译停顿主导。

加足预热后重测，并关闭垂直同步：

| 档位 | 帧率 | 帧时间 |
|---|---:|---:|
| 低 | 144.9 fps | 6.90 ms |
| 中 | 144.9 fps | 6.90 ms |
| 高 | 144.9 fps | 6.90 ms |
| 原始 | 144.9 fps | 6.90 ms |

四档完全相同，说明**全都撞在同一个约 145 Hz 的上限上**，连全分辨率 3420×1936 + SSAO + MSAA + 6 盏阴影灯都有余量。这个数字被上限锁住，因此无法测出真实余量有多少。

真实存在的问题是**首次加载的着色器编译停顿**：

- 帧时间稳定耗时 **3465 ms**
- 期间 **19 帧超过 50 ms**

任何画质档位都躲不掉这一段，因为编译的是材质本身的着色器。Godot 的着色器缓存会让后续启动变快。

因此默认档位改为**原始**，画质档位保留给更弱的硬件或更大的显示器。

被推翻的中间测量数据仍保留在 `data/perf_sweep.json`、`perf_scale.json`、`perf_fx.json`、`perf_shadow.json` 作为记录；有效数据是 `data/perf_truth.json` 和 `quality_perf.json`。

## 编辑器内嵌面板

如果仍想要更大的画面，除了上面的改动，还可以让游戏以独立窗口运行而不是嵌在编辑器里：Godot 的 **Game** 面板右上角 ⋮ 菜单里有内嵌相关选项，或在 Editor Settings → Run → Window Placement 里关闭内嵌。独立窗口会按上面的设置直接最大化。
