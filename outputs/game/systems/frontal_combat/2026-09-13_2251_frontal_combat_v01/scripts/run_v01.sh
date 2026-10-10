#!/usr/bin/env bash
# Stage 6 frontal combat v01 runner. bash (not zsh); all paths quoted because the root contains a space.
# Usage: TAG=r1 bash run_v01.sh <step>...
#   steps: copy probe
set -u
ROOT="$(cd "$(dirname "$0")" && while [ ! -f AGENTS.md ]; do cd ..; done; pwd)"
cd "$ROOT"
B=outputs/game/systems/frontal_combat/2026-09-13_2251_frontal_combat_v01
C=$B/temp/godot_copy
G=/Applications/Godot.app/Contents/MacOS/godot
J=(python3 tools/project_journal.py)
TAG=${TAG:-r1}

for step in "$@"; do
  echo "=== $step"
  case $step in
    copy)
      # Update in place; renamed so headless runs never write to the real game's user:// logs.
      rsync -a --exclude '.godot/editor' --exclude '.godot/shader_cache' godot_project/ "$C/"
      sed -i '' 's/^config\/name=.*/config\/name="Red Horizon 3D combat v01 copy"/' "$C/project.godot"
      grep -n 'config/name' "$C/project.godot"
      # rsync brings the real project's class cache, which predates the new class_name scripts
      # (smoke r2 failed on exactly this). Always rebuild it in the copy right after syncing.
      "${J[@]}" run --log "$B/logs/import_after_copy_${TAG}.log" --timeout 600 -- "$G" --headless --path "$C" --import > /dev/null
      echo "copy import exit=$? combat classes=$(grep -c 'Combat\|GapWallPattern\|Ares07Visual\|BulletField3D' "$C/.godot/global_script_class_cache.cfg")" ;;
    logic)
      "${J[@]}" run --log "$B/logs/logic_${TAG}.log" --timeout 300 -- "$G" --headless --path "$C" --script "$ROOT/$B/scripts/validate_logic.gd" -- "$ROOT/$B/data/logic_${TAG}.json"
      echo "logic exit=$?"
      grep -hE 'LOGIC_RESULT|CHECK FAILED|SCRIPT ERROR|ERROR:' "$B/logs/logic_${TAG}.log" | head -30 ;;
    version)
      "$G" --version ;;
    import)
      # New class_name scripts are only registered after an editor scan of the copy.
      "${J[@]}" run --log "$B/logs/import_${TAG}.log" --timeout 600 -- "$G" --headless --path "$C" --import
      echo "import exit=$?"
      grep -c 'class_name\|Combat' "$C/.godot/global_script_class_cache.cfg" ;;
    checkonly)
      for s in 战斗/combat_space 战斗/combat_input 战斗/combat_dash 战斗/ares07_visual 战斗/combat_player_3d 战斗/combat_camera_3d 战斗/combat_gun_3d 战斗/bullet_field_3d 场景/正面弹幕测试/enemy_gunship_3d 场景/正面弹幕测试/gap_wall_pattern 场景/正面弹幕测试/combat_hud 场景/正面弹幕测试/arena_dressing 场景/正面弹幕测试/frontal_combat_test; do
        n=$(basename "$s")
        "${J[@]}" run --log "$B/logs/check_only_${n}_${TAG}.log" --timeout 120 -- "$G" --headless --path "$C" --check-only --script "res://$s.gd" > /dev/null
        grep -hE 'SCRIPT ERROR|Parse Error|ERROR:' "$B/logs/check_only_${n}_${TAG}.log" && echo "CHECK-ONLY FAILED: $n"
      done
      echo "checkonly done" ;;
    match)
      "${J[@]}" run --log "$B/logs/match_${TAG}.log" --timeout 400 -- "$G" --headless --path "$C" --script "$ROOT/$B/scripts/validate_match.gd" -- "$ROOT/$B/data/match_${TAG}.json"
      echo "match exit=$?"
      grep -hE 'MATCH_RESULT|CHECK FAILED|SCRIPT ERROR|ERROR:' "$B/logs/match_${TAG}.log" | head -30 ;;
    bot)
      "${J[@]}" run --log "$B/logs/bot_${TAG}.log" --timeout 400 -- "$G" --headless --path "$C" --script "$ROOT/$B/scripts/validate_bot.gd" -- "$ROOT/$B/data/bot_${TAG}.json"
      echo "bot exit=$?"
      grep -hE 'BOT_RESULT|MATCH |CHECK FAILED|SCRIPT ERROR|ERROR:' "$B/logs/bot_${TAG}.log" | head -30 ;;
    capture)
      mkdir -p "$B/renders/preview"
      caffeinate -du "${J[@]}" run --log "$B/logs/capture_framing_${TAG}.log" --timeout 480 -- "$G" --path "$C" --windowed --resolution 1280x720 --script "$ROOT/$B/scripts/capture_framing.gd" -- --out="$ROOT/$B" --tag="$TAG" --on-top
      echo "capture exit=$? views=$(grep -c VIEW_DONE "$B/logs/capture_framing_${TAG}.log")"
      grep -hE 'VIEW_DONE|CAPTURE_DONE|SCRIPT ERROR|ERROR:|WATCHDOG' "$B/logs/capture_framing_${TAG}.log" | head -20 ;;
    hashes)
      # A10: the protected F5 inputs recorded at M0 must be byte-identical now.
      "${J[@]}" run --log "$B/logs/baseline_hashes_${TAG}.log" -- python3 - "$B" <<'PY'
import hashlib, json, pathlib, sys
B = pathlib.Path(sys.argv[1])
base = json.loads((B / "data/baseline_manifest.json").read_text())
changed = [e["path"] for e in base["inputs"] if hashlib.sha256(pathlib.Path(e["path"]).read_bytes()).hexdigest() != e["sha256"]]
main = [l.split("=", 1)[1].strip().strip('"') for l in open("godot_project/project.godot", encoding="utf-8") if l.startswith("run/main_scene")][0]
out = {"checked": len(base["inputs"]), "changed": changed, "f5_main_scene": main, "f5_unchanged": main == base["f5_main_scene"]}
(B / "data/baseline_compare.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print("HASHES checked=%d changed=%d f5=%s" % (out["checked"], len(changed), main))
if changed or not out["f5_unchanged"]:
    print("ERROR: protected inputs changed:", changed)
    sys.exit(1)
PY
      ;;
    regress)
      # A10: existing hangar/cruise regressions on the copy (which now also contains the combat files).
      V11=outputs/game/levels/red_horizon_hangar/intro/2026-09-12_2356_free_flight_v11/scripts
      V12=outputs/game/levels/red_horizon_hangar/intro/2026-09-13_1459_distance_limit_off_v12/scripts
      F="$ROOT/$B/data/regress_${TAG}"
      mkdir -p "$F"/{ground,preflight,interruptions,launch,launch_input,validate,input}
      for name in ground preflight interruptions launch launch_input; do
        "${J[@]}" run --log "$B/logs/regression_${name}_${TAG}.log" --timeout 300 -- "$G" --headless --fixed-fps 60 --path "$C" --script "$ROOT/$V11/regression_${name}.gd" -- "$F/$name" > /dev/null
        echo "regression_$name exit=$?"
      done
      "${J[@]}" run --log "$B/logs/validate_flight_input_${TAG}.log" --timeout 300 -- "$G" --headless --fixed-fps 60 --path "$C" --script "$ROOT/$V11/validate_flight_input.gd" -- "$F/input" > /dev/null
      echo "validate_flight_input exit=$?"
      "${J[@]}" run --log "$B/logs/check_distance_${TAG}.log" --timeout 300 -- "$G" --headless --fixed-fps 60 --path "$C" --script "$ROOT/$V12/check_distance.gd" -- "$F/check_distance.json" > /dev/null
      echo "check_distance exit=$?"
      "${J[@]}" run --log "$B/logs/validate_flight_${TAG}.log" --timeout 900 -- "$G" --headless --fixed-fps 60 --path "$C" --script "$ROOT/$V11/validate_flight.gd" -- "$F/validate" > /dev/null
      echo "validate_flight exit=$? (v11 800 m soft-boundary item is expected to fail since v12, see ERROR_LOG 3c8d36745586)"
      grep -hE 'CHECK FAILED|FAILED|SCRIPT ERROR' "$B"/logs/regression_*_${TAG}.log "$B/logs/validate_flight_input_${TAG}.log" "$B/logs/check_distance_${TAG}.log" "$B/logs/validate_flight_${TAG}.log" | sort | uniq -c | head -20 ;;
    smoke)
      "${J[@]}" run --log "$B/logs/smoke_${TAG}.log" --timeout 300 -- "$G" --headless --path "$C" --script "$ROOT/$B/scripts/validate_smoke.gd" -- "$ROOT/$B/data/smoke_${TAG}.json"
      echo "smoke exit=$?"
      grep -hE 'SMOKE_RESULT|CHECK FAILED|SCRIPT ERROR|ERROR:' "$B/logs/smoke_${TAG}.log" | head -20 ;;
    probe)
      "${J[@]}" run --log "$B/logs/probe_aircraft_${TAG}.log" --timeout 300 -- "$G" --headless --path "$C" --script "$ROOT/$B/scripts/probe_aircraft.gd" -- "$ROOT/$B/data/probe_aircraft_${TAG}.json"
      echo "probe exit=$?"
      grep -h 'PROBE_RESULT\|SCRIPT ERROR\|ERROR:' "$B/logs/probe_aircraft_${TAG}.log" | head ;;
  esac
done
echo "=== run_v01 $TAG finished"
