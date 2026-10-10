class_name MarsTerrainSettings
extends Resource
## 火星无限地表的全部参数（v02：Zion / Bryce 风格）。同一个种子 + 同一组参数 = 同一个世界。
## 改完保存，重新运行场景生效（运行中改动不会重建已生成的地块）。

@export_group("世界")
## 世界种子：同一个种子永远生成同一片地形。
@export var world_seed: int = 20260912
## 每次启动随机一个新种子。默认关：每次进游戏门外都是同一片地。
@export var random_seed_each_run := false

@export_group("地块与视距")
## 地块边长（米）。
@export var chunk_size: float = 128.0
## 最远生成距离（米）。打开 match_camera_far 时再与当前相机的可视距离取较小值。
@export var view_distance: float = 1100.0
@export var match_camera_far := true
## 精度切换距离（米）：离镜头小于第 1 个值用最细一档，依此类推，其余用最粗一档。
@export var lod_distances := PackedFloat32Array([200.0, 450.0, 800.0])
## 每档每块的格数。64 = 每 2 米一个点，8 = 每 16 米一个点。
@export var lod_resolutions := PackedInt32Array([64, 32, 16, 8])
## 换档迟滞（米），防止在分界线附近来回切换。
@export var lod_hysteresis: float = 12.0
## 离镜头小于这个距离（米）的最细地块生成碰撞，玩家可以在上面走。
@export var collision_distance: float = 150.0
## 同时在后台生成的地块数。0 = 自动（CPU 核数 - 2）。
@export_range(0, 32) var max_parallel_jobs: int = 0
## 主线程每帧最多装入几块、最多用几毫秒。
@export_range(1, 16) var max_chunk_applies_per_frame: int = 4
@export var frame_budget_ms: float = 3.0
## 地形自己投射阴影。默认关：在机库里会让阴影开销明显增加；地形照样接收机库和石块的影子。
@export var terrain_casts_shadows := false

@export_group("地形形状")
## 大尺度起伏的高度（米，上下各这么多）和波长（米）。
@export var hill_height: float = 36.0
@export var hill_wavelength: float = 2500.0
## 侵蚀土丘区与砂岩穹丘区各自连片的大小（米）。
@export var landform_region_size: float = 4200.0
## 同一种地貌在不同地方的起伏倍数范围：有的地方低缓，有的地方高耸。
@export var relief_min: float = 0.35
@export var relief_max: float = 1.15
## 侵蚀土丘最大一层的高度（米）；中、小两层按比例跟随（约 1/3、1/12）。
@export var badland_height: float = 20.0
## 砂岩穹丘的最高高度（米）。
@export var dome_height: float = 55.0
## 台地和峡谷分布区的大小（米）：越大，同一种地貌连片越广。
@export var region_size: float = 6500.0
## 台地出现比例，和每级台阶高度的范围（米）。
@export_range(0.0, 1.0) var mesa_coverage: float = 0.28
@export var mesa_step_min: float = 22.0
@export var mesa_step_max: float = 40.0
## 干河床切到区域基准面以下多少米。
@export var wash_depth: float = 2.0
## 峡谷深度（米）和出现比例。
@export var canyon_depth: float = 45.0
@export_range(0.0, 1.0) var canyon_coverage: float = 0.35
## 陨石坑数量倍数（1.0 约为每平方公里 1.7 个）、最大半径（米）、深度系数（坑深约为半径乘这个数）。
@export_range(0.0, 3.0) var crater_density: float = 1.0
@export var crater_max_radius: float = 180.0
@export_range(0.0, 0.5) var crater_depth: float = 0.12
## 小起伏（米）。
@export var detail_height: float = 1.5
## 机库周围这个半径（米）内压低起伏，台地和峡谷不出现，让基地坐落在平缓的盆地里。
@export var home_calm_radius: float = 900.0

@export_group("岩层颜色")
## 五种岩层色。由照片取色，照片色直接当岩石本色、层间色差加大 35%（方案 R+），在机库原灯光下验证过。
@export var band_colors := PackedColorArray([Color(0.7437, 0.4734, 0.3033), Color(0.8232, 0.6149, 0.4557), Color(0.8498, 0.5907, 0.4337), Color(0.9296, 0.5917, 0.3792), Color(0.9821, 0.8409, 0.666)])
## 岩层分界（0–1，四个值）：层坐标的噪声值落在哪一段就用哪种颜色。
@export var band_edges := PackedFloat32Array([0.30, 0.43, 0.55, 0.66])
## 岩层平均厚度（米）：越小，色带越密。
@export var band_thickness: float = 6.5
## 平地、谷底、干河床和坑底的浅色碎屑。
@export var debris_color := Color(0.9102, 0.7543, 0.6191)
## 砂岩下部和穹顶的颜色。
@export var slick_low_color := Color(0.8188, 0.611, 0.4671)
@export var slick_high_color := Color(0.8726, 0.7243, 0.6126)
## 陡的凹壁（冲沟壁）的颜色。
@export var gully_color := Color(0.6159, 0.465, 0.3746)
## 碎石颜色。
@export var rock_color := Color(0.674, 0.5544, 0.454)
## 凹凸明暗强度：谷底偏碎屑色、陡凹壁偏冲沟色、凸处略提亮。地形不投射阴影，这些明暗是算进颜色里的。
@export_range(0.0, 2.0) var cavity_strength: float = 1.0
## 相邻区域的冷暖偏移幅度。
@export_range(0.0, 0.3) var region_tint: float = 0.06

@export_group("空气与细纹")
## 地形近处雾的浓度，相对环境雾的倍数。越小越通透；视距边缘照样融进天空。
@export_range(0.0, 1.0) var haze_scale: float = 0.45
## 近处雾色往天空色靠的程度。
@export_range(0.0, 1.0) var haze_sky_mix: float = 0.55
## 砂岩交错层理细纹的深浅；0 = 不画。只在近处（约 260 米内）看得见。
@export_range(0.0, 1.0) var stripe_strength: float = 0.22

@export_group("岩石")
## 碎石数量倍数；0 = 不撒碎石。
@export_range(0.0, 3.0) var rock_density: float = 1.0
## 碎石尺寸上限的参考值（米）：普通碎石最大约为它的 0.45 倍，偶尔会出现 3 倍大的石块。
@export var rock_max_size: float = 3.0

@export_group("机库衔接")
## 打开：隐藏门外旧沙地平板和尖山（连同碰撞），由新地形接管。
@export var replace_hangar_patch := true
## 这些矩形内地形保持平坦（x、z、宽、深，单位米）：机库和混凝土坪一圈，以及门前 80 × 200 米的起飞平地。
@export var flat_zones: Array[Rect2] = [Rect2(-45.0, -57.0, 90.0, 117.0), Rect2(-40.0, 46.0, 80.0, 200.0)]
## 平地高度（米），与原沙地顶面一致。
@export var flat_height: float = -0.2
## 平地外的过渡带宽度（米）。
@export var blend_distance: float = 90.0
## 保留旧沙地时（replace_hangar_patch 关闭），旧沙地平板的范围和顶面高度。
@export var old_patch_zone := Rect2(-130.0, 25.0, 260.0, 150.0)
@export var old_patch_top: float = -0.2
## 要替换的旧沙地节点名，和尖山节点名前缀。
@export var patch_node_names := PackedStringArray(["Mars_DesertBase"])
@export var patch_node_prefix: String = "Mars_Ridge_"
