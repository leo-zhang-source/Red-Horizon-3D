#!/bin/zsh
B="${0:A:h}/.."
P="${0:A:h}"
while [[ "$P" != "/" && ! -f "$P/AGENTS.md" ]]; do P="${P:h}"; done
REF="$P/outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/renders/final/03_Player_v08.png"
TMP="$B/temp"; mkdir -p "$TMP"
RESULT="$B/data/tuning_sweep_refine.csv"
echo "energy_k,fill,ambient,mean_abs_error" > "$RESULT"
for K in 0.0035 0.005; do
for F in 0.0 0.05 0.10; do
for A in 0.16 0.50 1.00; do
  python3 "$B/scripts/build_godot_scene.py" --energy-k $K --fill $F --ambient $A --gi none >/dev/null
  SHOT="$TMP/r_k${K}_f${F}_a${A}.png"
  "$B/scripts/capture.sh" "$SHOT" >/dev/null 2>&1
  [[ -f "$SHOT" ]] && E=$(python3 "$B/scripts/score.py" "$REF" "$SHOT") || E=999
  echo "$K,$F,$A,$E" | tee -a "$RESULT"
done; done; done
echo "--- best ---"
tail -n +2 "$RESULT" | sort -t, -k4 -g | head -5
