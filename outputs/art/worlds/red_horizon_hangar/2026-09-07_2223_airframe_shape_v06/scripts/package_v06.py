from pathlib import Path
import json,hashlib,struct,shutil
B=Path(__file__).resolve().parents[1];r=json.loads((B/'data/change_manifest.json').read_text());v=json.loads((B/'data/validation.json').read_text());assert v['passed']
titles={'01_Front_Quarter':'整体前侧视角','02_Nose_Close':'机头截面与座舱衔接','03_Tail_Quarter':'机尾收束与尾翼根部','04_Rear_Profile':'后视轮廓','05_Player':'原玩家视角 · 1.75 m','06_Overview':'原高处总览'}
lines=['# ARES-07 v06：机头与机尾形体调整','','## 输入与输出','',f"输入：`{r['source']}`",'',f"输出：`{r['output']}`",'',
'## 形体修改','',
'- 重建主机身的纵向截面。机头由少量截面组成的直线楔体，调整为分段凸起、逐渐收窄的装甲鼻部；保留原来的最前端位置。',
'- 重新贴合机头顶部检修盖和后缘接缝，增加两侧肩部折面及鼻罩连接缝。',
'- 中央机尾从后段逐步收束，末端宽度由约 1.8 m 缩至约 0.48 m，形成紧凑的尾端结构。',
'- 调整 6 根尾翼根部连接梁，增加左右成对的渐变根部整流装甲，以及跟随机尾斜面的检修蒙皮。',
'- 重建机腹下部截面，整理截面上下倒角交叠，并与抬升的尾部底面接合。',
'- 保留双发动机和双垂尾布局、原翼面、v05 喷口与炮管、玻璃和电线；现有材质及灯光未改变。',
f"- 修改 {len(r['modified'])} 个已有对象；新建 7 个可编辑网格、4 个局部检查相机。未删除原对象。",'',
'## 验证','',
f"- 飞机评估外包尺寸：翼展 {v['aircraft_bounds']['dimensions'][0]:.4f} m、长度 {v['aircraft_bounds']['dimensions'][1]:.4f} m、高度 {v['aircraft_bounds']['dimensions'][2]:.4f} m；三轴外包尺寸相对输入差值均为 0。",
f"- {len(v['mesh_quality'])} 个修改或新增网格通过闭合边、非零体积和退化面检查。",
f"- 机头与尾部配对网格左右对称。主机身布尔与倒角后的最大镜像表面偏差约 {max(v['mirror_errors'].values())*1000:.2f} mm。",
f"- 座舱保留原开口边界与约 {v['cockpit_floor_z']:.2f} m 内部底面，没有新机身表面封堵玻璃下方空间。",
f"- {r['protected_count']} 个非目标原对象的几何、变换、材质分配等记录属性保持一致。",
'- 门体零件与 13×7 m 中央净空的包围范围相交数量为 0。机库布局、楼梯、门、相机与灯光不变。',
'- 原始 v05 文件 SHA-256 未改变，输出独立 v06 批次。',
'- 6 张正式图均为 Cycles、1600×1000、64 samples、降噪；另外提供 4 张相同局部角度的 v05 修改前预览。','',
'## 实际修改对象','']
lines += ['- `'+n+'`' for n in r['modified']]
lines += ['','## 新建对象','']+['- `'+n+'`' for n in r['created']]
lines += ['','## 正式图路径','']
lines += [f"- {title}：`{B/'renders/final'/(key+'_v06.png')}`" for key,title in titles.items()]
lines += ['','## 验证范围','',
'本轮重点为机头、机尾和相关连接结构。保留低多边形折面，不采用整体细分平滑。自动检查覆盖本轮网格质量、外包尺寸、对称、座舱开口和门净空；不代表全场景逐三角形物理接触仿真。结构连接允许小范围安装嵌接，视觉效果通过局部及主镜头复核。']
(B/'reports/Revision_v06.md').write_text('\n'.join(lines)+'\n')
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ARES-07 v06 形体对照</title><style>body{background:#171a1d;color:#e1e5e7;font:16px/1.6 system-ui;max-width:1300px;padding:24px;margin:auto}h1{color:#d69777}h2{font-size:20px}a{color:#9fcbd5}.compare{position:relative;aspect-ratio:1.6;overflow:hidden}.compare img{position:absolute;width:100%;height:100%;object-fit:cover}.after{clip-path:inset(0 0 0 50%)}input{width:100%;accent-color:#bf805c}section{margin:36px 0}.labels{display:flex;justify-content:space-between;color:#abb5bd}.wide{width:100%}</style><h1>ARES-07 · v06 形体调整</h1><p>机头增加渐变截面，机尾收束；保留现有翼展、机长、机高与场景布局。</p><p><a href="../models/Red_Horizon_ARES07_Aircraft_v06.blend">Blender 工程</a> · <a href="../reports/Revision_v06.md">修改与检查报告</a></p><p>拖动滑块比较同角度的修改前后。左侧 v05 为低采样预览，右侧 v06 为正式渲染。</p>'''
for key,title in titles.items():
 if key[:2] in ['05','06']:
  page+=f'<section><h2>{title}</h2><a href="../renders/final/{key}_v06.png"><img class="wide" src="../renders/final/{key}_v06.png"></a></section>';continue
 page+=f'<section><h2>{title}</h2><div class="compare"><img src="../renders/preview/{key}_before_v05.png"><img class="after" src="../renders/final/{key}_v06.png"></div><input aria-label="修改前后对照位置" type="range" min="0" max="100" value="50" oninput="this.previousElementSibling.lastElementChild.style.clipPath=\'inset(0 0 0 \'+this.value+\'% )\'"><div class="labels"><span>v05 · 修改前</span><a href="../renders/final/{key}_v06.png">v06 · 修改后原图</a></div></section>'
page+='</html>';(B/'previews/Comparison_v06.html').write_text(page)
for p in (B/'models').glob('*.blend[0-9]'):shutil.move(str(p),str(B/'backups'/p.name))
print('REPORT_READY')
