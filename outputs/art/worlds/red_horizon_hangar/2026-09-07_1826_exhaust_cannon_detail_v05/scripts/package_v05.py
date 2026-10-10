from pathlib import Path
import json,html,hashlib,shutil
B=Path(__file__).resolve().parents[1]
r=json.loads((B/'data/change_manifest.json').read_text())
v=json.loads((B/'data/validation.json').read_text())
assert v['passed']
report=['# ARES-07 v05 尾部喷口与机炮外观细化','',
'按两张截图定位尾部喷口和侧面炮管；沿用 v04 的飞机轮廓、机库布局与低多边形工业材质。',
'','## 文件','',f"输入：`{r['source']}`",'',f"输出：`{r['output']}`",'',
'## 本轮修改','',
'- 双侧喷口：将后部实心遮挡改为真正环形结构；增加内收喉道、分瓣隔热衬片、中心锥支撑、固定环和外缘紧固件。保留原喷口外圈与发动机外轮廓。',
'- 双侧炮管：增加真实内孔、炮口磨损环、带开槽的外护套、两端固定环、机匣接口及小型检修盖、紧固件和识别标记。保持原纵向长度。',
'- 使用现有金属、深灰、铜锈和少量警示黄材质；没有增加发光效果或修改场景灯光。',
f"- 修改 {len(r['modified'])} 个原对象，新增 110 个可编辑网格对象及 3 个检查相机；没有删除原有对象。",'',
'## 检查结果','',
f"- {r['protected_count']} 个非目标原对象的记录属性与几何指纹保持一致；原相机、门、楼梯、玻璃和电线未修改。",
f"- {len(v['mesh_quality'])} 个本轮修改或新增网格通过闭合边及非零体积检查。",
f"- 新增左右配对零件的评估表面最大镜像偏差 {max(v['mirror_errors'].values())*1000:.3f} mm（包含倒角计算）。",
'- 双侧射线检查：喷口从前缘至背板约 0.805 m；中心锥位于开口内部；炮口内孔可见深度约 0.351 m。',
'- 门体对象与 X±6.5 m、Y=-32 至 -20 m、Z=0 至 7 m 净空的包围范围相交数量为 0。',
'- 输入 v04 的 SHA-256 未改变。',
'- 三个相同角度分别输出 v04 对照图及 v05 Cycles 渲染；正式图为 1600×1000、64 samples、降噪。','',
'## 原对象修改清单','']
report += ['- `'+n+'`' for n in r['modified']]
report += ['','## 渲染','']
for key,*_ in r['jobs']:report += [f"- `{B/'renders/final'/(key+'_v05.png')}`"]
report += ['','## 验证范围与限制','',
'本轮是可编辑游戏场景的局部外观细化，不是可制造机械设计。自动检查覆盖本轮网格闭合、对称、孔腔深度与门净空；不等同于全场景精确接触仿真。部件安装处保留必要的嵌接，视觉接缝以三个局部渲染复核。','',
'完整新建对象列表位于 `data/change_manifest.json`，数值检查位于 `data/validation.json`。']
(B/'reports/Revision_v05.md').write_text('\n'.join(report)+'\n')
sections=[]
for key,title in [('01_Exhaust_Close','尾部喷口'),('02_Cannon_Close','炮管与机匣'),('03_Rear_Pair','双侧尾部整体')]:
 sections.append(f'<section><h2>{title}</h2><div class="pair"><figure><img src="../renders/preview/{key}_before_v04.png"><figcaption>v04 · 修改前</figcaption></figure><figure><a href="../renders/final/{key}_v05.png"><img src="../renders/final/{key}_v05.png"></a><figcaption>v05 · 修改后（点击原图）</figcaption></figure></div></section>')
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>ARES-07 v05 对照</title><style>body{background:#171a1c;color:#dde2e5;font:16px/1.6 system-ui;margin:32px auto;max-width:1600px;padding:0 24px}h1{color:#d99069}h2{font-size:20px}a{color:#9ac7d1}.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}figure{margin:0}img{width:100%;display:block}figcaption{padding:8px;background:#252a2d}section{margin:32px 0}@media(max-width:700px){.pair{grid-template-columns:1fr}}</style><h1>ARES-07 · v05</h1><p>尾部喷口与炮管外观细化。相同相机位置、现有灯光；修改前为低采样预览，修改后为正式 Cycles 渲染。</p><p><a href="../models/Red_Horizon_ARES07_Aircraft_v05.blend">Blender 工程</a> · <a href="../reports/Revision_v05.md">修改与检查报告</a></p>'''+''.join(sections)+'</html>'
(B/'previews/Comparison_v05.html').write_text(page)
for p in (B/'models').glob('*.blend[0-9]'):shutil.move(str(p),str(B/'backups'/p.name))
print('REPORT_AND_COMPARISON_READY')
