from pathlib import Path
import json,hashlib,html
from PIL import Image,ImageDraw,ImageFont
B=Path(__file__).resolve().parents[1]
m=json.loads((B/'data/build_manifest.json').read_text());v=json.loads((B/'data/validation.json').read_text())
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',26)
for key in ['01_Robot','02_Aircraft']:
 before=Image.open(B/'renders/preview'/f'{key}_Before.png').convert('RGB').resize((960,600))
 after=Image.open(B/'renders/final'/f'{key}_v08.png').convert('RGB').resize((960,600))
 after.save(B/'renders/preview'/f'{key}_After.png')
 c=Image.new('RGB',(1920,650),'#191e21');c.paste(before,(0,50));c.paste(after,(960,50));d=ImageDraw.Draw(c);d.text((24,12),'V07 / BEFORE',font=font,fill='#b7bec2');d.text((984,12),'V08 / METAL + ARTICULATION',font=font,fill='#ebba6b');c.save(B/'renders/final'/f'{key}_Comparison.png')
Image.open(B/'renders/final/04_Robot_Joints_v08.png').resize((960,600)).save(B/'renders/preview/04_Robot_Joints_After.png')
rows='\n'.join(f"| `{x['name']}` | `{x['parent'] or '—'}` | {x['axis']} | {x['note']} |" for x in m['controls'])
report=f'''# ARES-07 v08 — 金属质感与机械活动结构

输入：`{m['source']}`。以 v07 材质修复结果为基础，保留 v06 飞机形体。

输出：`{m['output']}`。依照项目 AGENTS.md 使用独立批次，未覆盖来源文件。

## 本轮完成

- 飞机涂装、检修板、承力结构、发动机和裸露金属采用独立材质变体，收紧粗糙度和反射层次。机械臂黄色涂装与深色铸造外壳、机加工钢、液压杆分别处理。原机库共享材质、灯光、玻璃与轮胎保持原样。
- 机械臂新增 {len(m['new_detail_objects'])} 个独立结构细节对象：四组关节壳与轴承盖、固定螺栓、连接侧板、检修盖、底座法兰与锚栓、两组液压筒/活塞杆/耳环/销轴/支座、夹爪滑轨与滑座。螺栓、销轴等接触处采用安装所需的嵌合，不将机械安装接触误作全部分离的悬空装饰。
- 保留原机械臂各段网格独立性，建立底座 → 基部俯仰 → 肩 → 肘 → 腕 → 工具 → 两只夹爪的刚性父子层级。外壳固定端与输出端分别挂到对应关节。
- 飞机起落架、六只机轮及轮毂、座舱活动部分、机背检修盖；吊车桥架、小车、吊钩、卷筒、行走轮；六段门板及端部滚轮；维修平台脚轮和后部人员门均分别设置装配/活动节点。没有合并整机网格。
- `Animation_Controls` 集合共 {len(m['controls'])} 个 Empty 节点。节点记录运动轴与用途，并锁定无关的编辑轴。原来的实体 Collections 保留。
- 两组液压驱动使用独立端点与朝向约束，吊车两根既有钢缆使用端点距离驱动长度。没有循环依赖。新增两个机械臂检查相机，原相机保留。

## 检查结果

- 原有 {v['original_objects_preserved']} 个对象全部保留；原网格世界包围盒最大变化 {v['rest_bounds_max_deviation_m']:.9f} 米，属于浮点误差。
- 原相机和灯具变换无变化，非飞机/机械臂对象的材质分配无变化。
- 肩部、底座、座舱和机背盖板做过小角度跟随测试；夹爪、吊车桥架、小车和吊钩做过平移测试，全部恢复静止姿态。没有保存动画关键帧。
- 液压朝向在肩部 ±0.1 弧度测试中保持指向正确端点；吊钩提升 0.12 米时，两根钢缆端点误差均为 0 米（当前数值精度）。
- 门板最低点 {v['door_min_z_m']:.6f} 米；门体对象对 X±6.5 / Y[-32,-20] / Z[0,7] 的包围盒检测无交集。门板保持失效开启锁定。
- 无 ScaleHuman 人物。来源文件 SHA-256 复核通过。
- 已目视检查机械臂全貌、关节近景、飞机材质及玩家视角。第一轮发现的轴承盖朝向和支座伸出距离问题已修正，最终图为修正后结果。

## 后续骨架与动画接入

本版是**可编辑的刚性活动结构准备**，不是完成蒙皮与整套 IK 的动画成品。可将每段控制节点对应到刚性骨骼，所属网格整件绑定，避免跨关节混合权重。

机械臂当前使用 FK；软管随所属臂段移动，尚未建立跨关节软管变形或碰撞系统。完整大幅度作业动画仍需关节限位、IK、液压行程与周边碰撞校验。起落架已准备主轴和独立机轮，但未制作收放连杆求解与收纳舱。门板分段已整理，安全锁仍处于锁定状态，不能直接当作已完成的开关门动画。整块固定机翼、尾翼和静态箱体未为了动画准备而任意切开。

## 交付图

- `renders/final/01_Robot_v08.png`：机械臂结构与材料。
- `renders/final/02_Aircraft_v08.png`：飞机材质。
- `renders/final/03_Player_v08.png`：原玩家相机。
- `renders/final/04_Robot_Joints_v08.png`：关节与液压近景。
- `renders/final/01_Robot_Comparison.png`、`02_Aircraft_Comparison.png`：同相机、同灯光前后对照。来源预览为 32 样本，本版正式图为 96 样本；所有正式单图均为 Cycles 1600×1000。

完整对象及材质清单见 `data/build_manifest.json`，数值验证见 `data/validation.json`。

## 控制节点清单

| 控制节点 | 父节点 | 轴向 | 用途 |
|---|---|---|---|
{rows}
'''
(B/'reports/mechanical_articulation_v08.md').write_text(report)
page='''<!doctype html><html lang="zh"><meta charset="utf-8"><title>ARES-07 · v08</title><style>body{margin:40px auto;max-width:1200px;background:#181d20;color:#ddd;font:16px/1.6 system-ui}h1{color:#e4b66e}img{width:100%;margin:12px 0 32px}a{color:#e4b66e}p{max-width:850px}</style><h1>ARES-07 / v08</h1><p>机械臂结构细化与金属质感。保留静止姿态、机库布局和灯光，活动部件采用独立对象与控制节点。</p><p><a href="../models/Red_Horizon_ARES07_Aircraft_v08.blend">Blender 工程</a> · <a href="../reports/mechanical_articulation_v08.md">检查与绑定说明</a></p><img src="../renders/final/01_Robot_Comparison.png"><img src="../renders/final/02_Aircraft_Comparison.png"><img src="../renders/final/04_Robot_Joints_v08.png"><img src="../renders/final/03_Player_v08.png"></html>'''
(B/'previews/index.html').write_text(page)
for d in ['backups']:
 p=B/d
 if p.exists() and not any(p.iterdir()):p.rmdir()
(B/'data/delivery.json').write_text(json.dumps({'model':m['output'],'sha256':hashlib.sha256(Path(m['output']).read_bytes()).hexdigest(),'final_images':[str(p) for p in sorted((B/'renders/final').glob('*.png'))]},indent=2))
print('PACKAGE_COMPLETE')
