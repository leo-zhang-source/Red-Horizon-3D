#!/usr/bin/env bash
# v02 implementation batch runner. bash, not zsh (zsh does not word-split "$J" / "set -- $x"); every path
# argument is quoted because the project root contains a space ("red horizon 3D").
# Usage: TAG=r1 bash run_v02.sh <step>...
#   steps: copy checkonly unit stream hangar flight heightmaps capture_after capture_before compare
set -u
ROOT="$(cd "$(dirname "$0")" && while [ ! -f AGENTS.md ]; do cd ..; done; pwd)"
cd "$ROOT"
B=outputs/game/systems/mars_terrain/2026-09-13_1804_zion_restyle_v02
PLAN=outputs/game/systems/mars_terrain/2026-09-13_1637_zion_restyle_plan_v01
C=$B/temp/godot_copy
G=/Applications/Godot.app/Contents/MacOS/godot
J=(python3 tools/project_journal.py)
V11=outputs/game/levels/red_horizon_hangar/intro/2026-09-12_2356_free_flight_v11/scripts
V12=outputs/game/levels/red_horizon_hangar/intro/2026-09-13_1459_distance_limit_off_v12/scripts
TAG=${TAG:-r1}

headless() { # <log name> <timeout> <script abs path> [args...]
  local log=$1 to=$2 script=$3; shift 3
  "${J[@]}" run --log "$B/logs/${log}_${TAG}.log" --timeout "$to" -- "$G" --headless --path "$C" --script "$script" -- "$@"
  echo "$log exit=$?"
}

for step in "$@"; do
  echo "=== $step"
  case $step in
    copy)
      # Update in place (no deletion); the copy is renamed so runs never write to the real user:// logs.
      rsync -a --exclude '.godot/editor' --exclude '.godot/shader_cache' godot_project/ "$C/"
      sed -i '' 's/^config\/name=.*/config\/name="Red Horizon 3D zion v02 copy"/' "$C/project.godot"
      grep -n 'config/name' "$C/project.godot"
      python3 - "$B" <<'PY'
import hashlib, json, pathlib, sys
B = pathlib.Path(sys.argv[1]); C = B / 'temp/godot_copy'
out = {}
for p in sorted(pathlib.Path('godot_project/场景/火星地表').iterdir()):
    if p.is_file():
        a = hashlib.sha256(p.read_bytes()).hexdigest(); b = hashlib.sha256((C / '场景/火星地表' / p.name).read_bytes()).hexdigest()
        out[p.name] = {'real': a, 'copy': b, 'same': a == b}
(B / 'data/copy_terrain_hashes.json').write_text(json.dumps(out, indent=1))
print('terrain files identical in copy:', all(v['same'] for v in out.values()), len(out))
PY
      ;;
    checkonly)
      for s in mars_terrain_settings mars_terrain_generator mars_terrain_streamer mars_rock_meshes; do
        "${J[@]}" run --log "$B/logs/check_only_${s}_${TAG}.log" --timeout 120 -- "$G" --headless --path "$C" --check-only --script "res://场景/火星地表/$s.gd"
        grep -hE 'SCRIPT ERROR|Parse Error|ERROR:' "$B/logs/check_only_${s}_${TAG}.log" && echo "CHECK-ONLY FAILED: $s"
      done
      for s in validate_terrain_unit_v02 export_heightmaps_v02 capture_v02; do
        "${J[@]}" run --log "$B/logs/check_only_${s}_${TAG}.log" --timeout 120 -- "$G" --headless --path "$C" --check-only --script "$ROOT/$B/scripts/$s.gd"
        grep -hE 'SCRIPT ERROR|Parse Error|ERROR:' "$B/logs/check_only_${s}_${TAG}.log" && echo "CHECK-ONLY FAILED: $s"
      done
      echo "checkonly done" ;;
    unit)
      headless unit 600 "$ROOT/$B/scripts/validate_terrain_unit_v02.gd" "$ROOT/$B/data/unit_${TAG}.json"
      grep -h 'UNIT_RESULT\|CHECK FAILED' "$B/logs/unit_${TAG}.log" ;;
    stream)
      headless stream 400 "$ROOT/$B/scripts/validate_terrain_stream.gd" "$ROOT/$B/data/stream_${TAG}.json"
      grep -h 'STREAM_RESULT\|CHECK FAILED' "$B/logs/stream_${TAG}.log" ;;
    hangar)
      headless hangar_terrain 400 "$ROOT/$B/scripts/validate_hangar_terrain.gd" "$ROOT/$B/data/hangar_terrain_${TAG}.json"
      grep -h 'HANGAR_TERRAIN_RESULT\|CHECK FAILED' "$B/logs/hangar_terrain_${TAG}.log" ;;
    flight)
      F="$ROOT/$B/data/flight_${TAG}"
      mkdir -p "$F"/{ground,preflight,interruptions,launch,launch_input,validate,input}
      for name in ground preflight interruptions launch launch_input; do
        "${J[@]}" run --log "$B/logs/regression_${name}_${TAG}.log" --timeout 300 -- "$G" --headless --fixed-fps 60 --path "$C" --script "$ROOT/$V11/regression_${name}.gd" -- "$F/$name"
        echo "regression_$name exit=$?"
      done
      "${J[@]}" run --log "$B/logs/validate_flight_${TAG}.log" --timeout 900 -- "$G" --headless --fixed-fps 60 --path "$C" --script "$ROOT/$V11/validate_flight.gd" -- "$F/validate"
      echo "validate_flight exit=$?"
      "${J[@]}" run --log "$B/logs/validate_flight_input_${TAG}.log" --timeout 300 -- "$G" --headless --fixed-fps 60 --path "$C" --script "$ROOT/$V11/validate_flight_input.gd" -- "$F/input"
      echo "validate_flight_input exit=$?"
      "${J[@]}" run --log "$B/logs/check_distance_${TAG}.log" --timeout 300 -- "$G" --headless --fixed-fps 60 --path "$C" --script "$ROOT/$V12/check_distance.gd" -- "$F/check_distance.json"
      echo "check_distance exit=$?" ;;
    heightmaps)
      H="$ROOT/$B/data/heightmaps"
      mkdir -p "$H"
      cp -p "$PLAN/data/heightmaps/old_dune_site.f32" "$PLAN/data/heightmaps/old_badland_site.f32" "$H/"
      headless export_heightmaps 400 "$ROOT/$B/scripts/export_heightmaps_v02.gd" "$H"
      "${J[@]}" run --log "$B/logs/spectral_${TAG}.log" -- python3 "$B/scripts/spectral_repetition.py" "$B" v02
      grep -E '"(old|new)_|second_peak"' "$B/logs/spectral_${TAG}.log" ;;
    capture_after)
      caffeinate -du "${J[@]}" run --log "$B/logs/capture_v02_${TAG}.log" --timeout 800 -- "$G" --path "$C" --windowed --resolution 1280x720 --script "$ROOT/$B/scripts/capture_v02.gd" -- --out="$ROOT/$B" --mode="v02_${TAG}" --spots="$ROOT/$PLAN/data/capture_zion_r4Rp.json" --on-top
      echo "after: done=$(grep -c VIEW_DONE "$B/logs/capture_v02_${TAG}.log") stale=$(grep -c VIEW_STALE "$B/logs/capture_v02_${TAG}.log")"
      grep -E 'SCRIPT ERROR|ERROR:|CAPTURE_DONE|WATCHDOG' "$B/logs/capture_v02_${TAG}.log" | head ;;
    capture_before)
      # Same script in the plan batch's copy (v01 terrain, hooks unset) = interior baseline at this resolution.
      caffeinate -du "${J[@]}" run --log "$B/logs/capture_v01_${TAG}.log" --timeout 800 -- "$G" --path "$ROOT/$PLAN/temp/godot_copy" --windowed --resolution 1280x720 --script "$ROOT/$B/scripts/capture_v02.gd" -- --out="$ROOT/$B" --mode="v01_${TAG}" --spots="$ROOT/$PLAN/data/capture_zion_r4Rp.json" --on-top
      echo "before: done=$(grep -c VIEW_DONE "$B/logs/capture_v01_${TAG}.log") stale=$(grep -c VIEW_STALE "$B/logs/capture_v01_${TAG}.log")"
      grep -E 'SCRIPT ERROR|ERROR:|CAPTURE_DONE|WATCHDOG' "$B/logs/capture_v01_${TAG}.log" | head ;;
    compare)
      "${J[@]}" run --log "$B/logs/compare_${TAG}.log" -- python3 "$B/scripts/compare_v02.py" "$B" "$TAG"
      cat "$B/logs/compare_${TAG}.log" ;;
  esac
done
echo "=== run_v02 $TAG finished"
