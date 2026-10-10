#!/usr/bin/env bash
# Plan batch round runner (bash, not zsh: zsh does not word-split "$J" or "set -- $run").
# Usage: bash run_round.sh <tag> [steps...]   steps: palette heightmaps chart views verify
set -u
ROOT="$(cd "$(dirname "$0")" && while [ ! -f AGENTS.md ]; do cd ..; done; pwd)"
cd "$ROOT"
B=outputs/game/systems/mars_terrain/2026-09-13_1637_zion_restyle_plan_v01
C=$B/temp/godot_copy
G=/Applications/Godot.app/Contents/MacOS/godot
J=(python3 tools/project_journal.py)
TAG=$1; shift
python3 $B/scripts/patch_copy_streamer.py $B
for s in zion_generator export_heightmaps capture_zion; do
  "${J[@]}" run --log $B/logs/check_only_${s}_${TAG}.log --timeout 120 -- $G --headless --path $C --check-only --script res://_plan/$s.gd
  grep -hE 'SCRIPT ERROR|Parse Error' $B/logs/check_only_${s}_${TAG}.log && { echo "check-only failed: $s"; exit 2; }
done
for step in "$@"; do
  echo "=== $step"
  case $step in
    palette) "${J[@]}" run --log $B/logs/photo_palette_${TAG}.log -- python3 $B/scripts/photo_palette.py $B; tail -n 4 $B/logs/photo_palette_${TAG}.log ;;
    heightmaps)
      "${J[@]}" run --log $B/logs/export_heightmaps_${TAG}.log --timeout 600 -- $G --headless --path $C --script res://_plan/export_heightmaps.gd -- "$ROOT/$B/data/heightmaps" $TAG
      "${J[@]}" run --log $B/logs/spectral_${TAG}.log -- python3 $B/scripts/spectral_repetition.py $B $TAG; cat $B/logs/spectral_${TAG}.log ;;
    chart)
      caffeinate -du "${J[@]}" run --log $B/logs/capture_chart_${TAG}.log --timeout 700 -- $G --path $C --windowed --resolution 1280x720 --script res://_plan/capture_zion.gd -- --out="$ROOT/$B" --mode=chart_${TAG} --variant=old --set=chart --on-top
      grep -E 'SCRIPT ERROR|ERROR:|CAPTURE_DONE|WATCHDOG|STALE' $B/logs/capture_chart_${TAG}.log | head
      "${J[@]}" run --log $B/logs/solve_chart_${TAG}.log -- python3 $B/scripts/solve_chart.py $B chart_${TAG}; cat $B/logs/solve_chart_${TAG}.log ;;
    verify)
      caffeinate -du "${J[@]}" run --log $B/logs/capture_verify_${TAG}.log --timeout 700 -- $G --path $C --windowed --resolution 1280x720 --script res://_plan/capture_zion.gd -- --out="$ROOT/$B" --mode=verify_${TAG} --variant=old --set=chart --swatches="$ROOT/$B/data/swatches_to_verify.json" --on-top
      "${J[@]}" run --log $B/logs/solve_verify_${TAG}.log -- python3 $B/scripts/solve_chart.py $B verify_${TAG} --verify; tail -n 8 $B/logs/solve_verify_${TAG}.log ;;
    palettes)
      "${J[@]}" run --log $B/logs/make_palettes_${TAG}.log -- python3 $B/scripts/make_palettes.py $B chart_r2; cat $B/logs/make_palettes_${TAG}.log ;;
    verifypal)
      caffeinate -du "${J[@]}" run --log $B/logs/capture_verifypal_${TAG}.log --timeout 700 -- $G --path $C --windowed --resolution 1280x720 --script res://_plan/capture_zion.gd -- --out="$ROOT/$B" --mode=verifypal_${TAG} --variant=old --set=chart --swatches="$ROOT/$B/data/swatches_to_verify.json" --on-top
      "${J[@]}" run --log $B/logs/verify_palettes_${TAG}.log -- python3 $B/scripts/make_palettes.py $B chart_r2 --verify verifypal_${TAG}; tail -n 3 $B/logs/verify_palettes_${TAG}.log ;;
    spectral_old)
      for t in r1 r2; do "${J[@]}" run --log $B/logs/spectral_${t}_autocorr_${TAG}.log -- python3 $B/scripts/spectral_repetition.py $B $t; grep -E '"(old|new)_|second_peak"' $B/logs/spectral_${t}_autocorr_${TAG}.log; done ;;
    views_old)
      caffeinate -du "${J[@]}" run --log $B/logs/capture_v01_${TAG}.log --timeout 700 -- $G --path $C --windowed --resolution 1280x720 --script res://_plan/capture_zion.gd -- --out="$ROOT/$B" --mode=v01_${TAG} --variant=old --set=views --on-top
      echo "views v01 done=$(grep -c VIEW_DONE $B/logs/capture_v01_${TAG}.log) stale=$(grep -c VIEW_STALE $B/logs/capture_v01_${TAG}.log)"
      grep -E 'SCRIPT ERROR|ERROR:|CAPTURE_DONE|WATCHDOG' $B/logs/capture_v01_${TAG}.log | head ;;
    probe)
      "${J[@]}" run --log $B/logs/probe_${TAG}.log --timeout 900 -- $G --headless --path $C --script res://_plan/probe_generators.gd -- "$ROOT/$B/data/probe_${TAG}.json"; tail -n 2 $B/logs/probe_${TAG}.log ;;
    views:*)
      PN=${step#views:}
      caffeinate -du "${J[@]}" run --log $B/logs/capture_zion_${TAG}${PN}.log --timeout 700 -- $G --path $C --windowed --resolution 1280x720 --script res://_plan/capture_zion.gd -- --out="$ROOT/$B" --mode=zion_${TAG}${PN} --variant=new --set=views --palette="$ROOT/$B/data/palette_${PN}.json" --on-top
      echo "views $PN done=$(grep -c VIEW_DONE $B/logs/capture_zion_${TAG}${PN}.log) stale=$(grep -c VIEW_STALE $B/logs/capture_zion_${TAG}${PN}.log)"
      grep -E 'SCRIPT ERROR|ERROR:|CAPTURE_DONE|WATCHDOG|SHADER' $B/logs/capture_zion_${TAG}${PN}.log | head -20 ;;
    views)
      caffeinate -du "${J[@]}" run --log $B/logs/capture_zion_${TAG}.log --timeout 700 -- $G --path $C --windowed --resolution 1280x720 --script res://_plan/capture_zion.gd -- --out="$ROOT/$B" --mode=zion_${TAG} --variant=new --set=views --on-top
      echo "views done=$(grep -c VIEW_DONE $B/logs/capture_zion_${TAG}.log) stale=$(grep -c VIEW_STALE $B/logs/capture_zion_${TAG}.log)"
      grep -E 'SCRIPT ERROR|ERROR:|CAPTURE_DONE|WATCHDOG|SHADER' $B/logs/capture_zion_${TAG}.log | head -20 ;;
  esac
done
echo "=== round $TAG finished"
