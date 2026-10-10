#!/bin/zsh
B="${0:A:h}/.."
P="${0:A:h}"
while [[ "$P" != "/" && ! -f "$P/AGENTS.md" ]]; do P="${P:h}"; done
REF="$P/outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/renders/final/03_Player_v08.png"
TMP="$B/temp"; mkdir -p "$TMP"
R="$B/data/tuning_sweep_final.csv"; echo "warm,mean_abs_error" > "$R"
for W in 0.20 0.40 0.60; do
  python3 "$B/scripts/build_godot_scene.py" --energy-k 0.005 --fill 0.10 --ambient 1.0 --warm $W --glow 0.10 --gi none >/dev/null
  S="$TMP/f_w${W}.png"; "$B/scripts/capture.sh" "$S" >/dev/null 2>&1
  [[ -f "$S" ]] && E=$(python3 "$B/scripts/score.py" "$REF" "$S") || E=999
  echo "$W,$E" | tee -a "$R"
done
echo "--- best ---"; tail -n +2 "$R" | sort -t, -k2 -g | head -3
