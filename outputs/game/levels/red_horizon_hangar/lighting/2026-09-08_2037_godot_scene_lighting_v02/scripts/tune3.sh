#!/bin/zsh
B="${0:A:h}/.."
P="${0:A:h}"
while [[ "$P" != "/" && ! -f "$P/AGENTS.md" ]]; do P="${P:h}"; done
REF="$P/outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/renders/final/03_Player_v08.png"
TMP="$B/temp"; mkdir -p "$TMP"
RESULT="$B/data/tuning_sweep_warm.csv"
echo "energy_k,fill,ambient,warm,mean_abs_error" > "$RESULT"
for K in 0.0035 0.005 0.007; do
for W in 0.20 0.35 0.55 0.80; do
  python3 "$B/scripts/build_godot_scene.py" --energy-k $K --fill 0.10 --ambient 1.0 --warm $W --gi none >/dev/null
  SHOT="$TMP/w_k${K}_w${W}.png"
  "$B/scripts/capture.sh" "$SHOT" >/dev/null 2>&1
  [[ -f "$SHOT" ]] && E=$(python3 "$B/scripts/score.py" "$REF" "$SHOT") || E=999
  echo "$K,0.10,1.0,$W,$E" | tee -a "$RESULT"
done; done
echo "--- best ---"
tail -n +2 "$RESULT" | sort -t, -k5 -g | head -5
