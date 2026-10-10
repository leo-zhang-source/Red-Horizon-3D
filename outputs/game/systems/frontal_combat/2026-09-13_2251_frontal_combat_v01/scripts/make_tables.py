#!/usr/bin/env python3
"""Stage 6 v01 delivery tables.

1. reports/parameters.md from the parameter dump inside data/logic_<tag>.json (the values the
   validated build actually used, read from the scripts' @export defaults and scene overrides).
2. data/changed_files.json: every game file this batch added, with SHA-256 and size.

Usage: python3 make_tables.py <logic tag, e.g. r6>
"""
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve()
ROOT = next(p for p in HERE.parents if (p / "AGENTS.md").exists())
BATCH = HERE.parents[1]

LABELS = {
    "scene": ("场景根节点 FrontalCombatTest", {
        "arena": "战场（整机外廓必须在内）", "spawn": "出生点（机体原点）", "ridge": "石脊（可撞地形）",
        "pillars": "石柱（挡炮口/挡弹）", "enemy_home": "靶舰基准位置", "wall_form_z": "弹墙成形深度 z",
        "wall_speed": "弹墙速度 m/s", "wall_telegraph": "弹墙成形预警 s", "wall_interval": "弹墙间隔 s",
        "wall_interval_late": "靶舰半血后间隔 s", "first_wall_delay": "开局首道弹墙延迟 s",
        "round_radius": "敌弹半径 m（显示=判定）", "wall_spacing": "弹墙六角间距 m", "gap_size": "缺口安全区 宽×高 m"}),
    "player": ("玩家 Player", {
        "lateral_speed": "左右速度 m/s", "vertical_speed": "升降速度 m/s", "depth_speed": "前后速度 m/s",
        "acceleration": "加速度 m/s²", "deceleration": "刹车减速度 m/s²", "dash_distance": "冲刺距离 m",
        "dash_duration": "冲刺时长 s", "dash_invuln_start": "无敌开始 s", "dash_invuln_end": "无敌结束 s",
        "dash_recharge": "冲刺充能恢复 s", "max_hp": "血量", "hurt_protection": "受伤保护 s",
        "core_offset": "受击核心位置（机体坐标）", "core_radius": "受击核心半径 m", "bank_degrees": "横移侧倾（仅视觉）°",
        "pitch_degrees": "升降俯仰（仅视觉）°", "attitude_response": "姿态平滑"}),
    "camera": ("镜头 CombatCamera", {
        "back_distance": "后退距离 m", "height": "高度 m", "look_ahead": "前视距离 m", "look_height": "前视点高度 m",
        "follow_fraction": "跟随比例（左右, 上下, 前后）", "follow_response": "跟随平滑", "combat_fov": "FOV（垂直）°"}),
    "gun": ("主炮 Gun", {
        "fire_rate": "射速 发/s", "round_speed": "弹速 m/s", "round_range": "射程 m", "round_radius": "炮弹半径 m",
        "hit_tolerance": "命中容错 m", "damage": "每发伤害", "fire_arc_degrees": "射界半角 °",
        "assist_pixels": "辅助选中半径 px@720p", "assist_release_pixels": "辅助释放半径 px@720p", "capacity": "己弹上限"}),
    "enemy": ("靶舰 Enemy", {
        "max_hp": "血量", "sweep_amplitude": "横移幅度 m", "sweep_period": "横移周期 s",
        "auto_static_time": "自动模式静止时长 s", "altitude_offset": "高度跟随偏移 m", "altitude_min": "最低高度 m",
        "altitude_max": "最高高度 m", "altitude_response": "高度跟随平滑"}),
    "enemy_rounds": ("敌弹 EnemyRounds", {
        "capacity": "敌弹上限", "kill_z": "回收深度 z", "max_life": "最长寿命 s", "grow_time": "出现时长大 s",
        "trail_length": "拖尾长度 m", "spent_fade": "越过核心后淡出 s"}),
}


def parameters(tag: str) -> str:
    logic = json.loads((BATCH / f"data/logic_{tag}.json").read_text(encoding="utf-8"))
    table = json.loads(logic["results"]["parameters"]["detail"])
    lines = ["# 阶段6 v01 实际参数表", "",
             f"来源：`data/logic_{tag}.json` 中逻辑检查运行时读出的脚本默认值（即本次验证所用的数值）。"
             "这些是调试起点，手感尚未经用户试玩确认。修改位置见 `mac_run_guide.md`。", ""]
    for key, (title, names) in LABELS.items():
        values = table.get(key, {})
        lines += [f"## {title}", "", "| 参数 | 含义 | 值 |", "| --- | --- | --- |"]
        for name, meaning in names.items():
            if name in values:
                lines.append(f"| `{name}` | {meaning} | `{values[name]}` |")
        lines.append("")
    lines += ["## 机体", "", f"ARES-07 外廓（机体坐标，+Z 向前）：`{table.get('hull')}`，取自 v11 GLB 实测（probe r2）。", ""]
    return "\n".join(lines)


def changed_files() -> dict:
    files = []
    for folder in ["godot_project/战斗", "godot_project/场景/正面弹幕测试"]:
        for p in sorted((ROOT / folder).rglob("*")):
            if p.is_file() and p.name != ".DS_Store":
                files.append({"path": str(p.relative_to(ROOT)), "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "bytes": p.stat().st_size})
    return {"added": files, "modified_existing_game_files": [], "note": "No existing game file was modified; see data/baseline_compare.json."}


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "r6"
    (BATCH / "reports/parameters.md").write_text(parameters(tag), encoding="utf-8")
    manifest = changed_files()
    (BATCH / "data/changed_files.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print("TABLES parameters.md written; added files:", len(manifest["added"]))
