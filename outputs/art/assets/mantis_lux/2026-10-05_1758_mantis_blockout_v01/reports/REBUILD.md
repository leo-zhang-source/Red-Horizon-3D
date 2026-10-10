# 重建与后续编辑

在当前项目根目录执行；下列R为本批次相对路径。脚本自身从__file__向上寻找AGENTS.md，不依赖用户名或固定层级。继续新一轮时先建立新批次并登记输入哈希，不直接覆盖本检查点。

```sh
R=outputs/art/assets/mantis_lux/2026-10-05_1758_mantis_blockout_v01
python3 tools/project_journal.py run --log "$R/logs/rebuild_新的编号.log" -- /Applications/Blender.app/Contents/MacOS/Blender -b --python "$R/scripts/build.py"
python3 tools/project_journal.py run --log "$R/logs/check_新的编号.log" -- /Applications/Blender.app/Contents/MacOS/Blender -b "$R/workfiles/mantis_blockout_review.blend" --python "$R/scripts/check_scene.py" -- 新的检查结果.json
```

渲染脚本render_views.py可在`--`之后传hero、top、rear、cutaway、entry、hangar、walk、core、intel；修改输出子目录后再重渲，勿覆盖已登记图像。导出用export_asset.py，回读用check_export.py。

Blender中查看内部：隐藏hull_upper、hull_armor、weapons、interior_roofs、walk_roofs集合。各模块/支点有稳定asset_id。默认视图为外观相机。所有单位为米；GLB自动转换为Y向上。预览里的字、比例飞机/人物、相机和灯光不进入GLB。

本轮骨架为模块与支点预留，不是完整动画绑定。未来应针对门袋、活动装甲、炮台运动包络做动态穿插检查，并按目标游戏镜头/碰撞/性能决定精建预算。
