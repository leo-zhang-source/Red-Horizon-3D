#!/bin/zsh
# Sweep the three lighting knobs and score each capture against the Cycles reference.
B="${0:A:h}/.."
P="${0:A:h}"
while [[ "$P" != "/" && ! -f "$P/AGENTS.md" ]]; do P="${P:h}"; done
REF="$P/outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/renders/final/03_Player_v08.png"
TMP="$B/temp"; mkdir -p "$TMP"
RESULT="$B/data/tuning_sweep.csv"
echo "energy_k,fill,ambient,mean_abs_error" > "$RESULT"
for K in 0.002 0.0035 0.005; do
for F in 0.10 0.20 0.35; do
for A in 0.08 0.16; do
  python3 "$B/scripts/build_godot_scene.py" --energy-k $K --fill $F --ambient $A --gi none >/dev/null
  SHOT="$TMP/tune_k${K}_f${F}_a${A}.png"
  "$B/scripts/capture.sh" "$SHOT" >/dev/null 2>&1
  if [[ -f "$SHOT" ]]; then
    E=$(python3 "$B/scripts/score.py" "$REF" "$SHOT")
  else
    E=999
  fi
  echo "$K,$F,$A,$E" | tee -a "$RESULT"
done; done; done
echo "--- best ---"
tail -n +2 "$RESULT" | sort -t, -k4 -g | head -5
