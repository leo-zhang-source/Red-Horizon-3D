#!/bin/zsh
# With VoxelGI supplying bounce, re-balance direct light and see if the GI stand-in
# fills (which were over-lighting the crane girder) are still needed at all.
B="${0:A:h}/.."
P="${0:A:h}"
while [[ "$P" != "/" && ! -f "$P/AGENTS.md" ]]; do P="${P:h}"; done
REF="$P/outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/renders/final/03_Player_v08.png"
TMP="$B/temp"; mkdir -p "$TMP"
R="$B/data/tuning_sweep_voxelgi_fixed.csv"; echo "energy_k,fill,warm,mean_abs_error" > "$R"
for K in 0.004 0.005 0.006; do
for F in 0.05 0.10 0.15; do
  python3 "$B/scripts/build_godot_scene.py" --energy-k $K --fill $F --ambient 1.0 --warm 0.40 \
    --glow 0.10 --gi voxel --out "$P/godot_project" --glb Red_Horizon_ARES07_Godot_v02.glb \
    --viewport 1280x720 --name "Red Horizon 3D" >/dev/null
  python3 "$B/scripts/make_shots.py" "$TMP/shots.json" >/dev/null
  cp "$B/scripts/_capture.gd" "$P/godot_project/_capture.gd"
  cat > "$P/godot_project/_capture.tscn" <<'TSCN'
[gd_scene load_steps=3 format=3]
[ext_resource type="PackedScene" path="res://main.tscn" id="1_main"]
[ext_resource type="Script" path="res://_capture.gd" id="2_cap"]
[node name="Capture" type="Node"]
script = ExtResource("2_cap")
[node name="Main" parent="." instance=ExtResource("1_main")]
TSCN
  S="$TMP/v_k${K}_f${F}.png"
  RH_CAMS="$TMP/shots.json" RH_SHOT="$S" /Applications/Godot.app/Contents/MacOS/Godot --path "$P/godot_project" \
    --resolution 1600x1000 --position 40,40 res://_capture.tscn >/dev/null 2>&1
  rm -f "$P/godot_project/_capture.gd" "$P/godot_project/_capture.tscn" "$P/godot_project/_capture.gd.uid"
  [[ -f "$S" ]] && E=$(python3 "$B/scripts/score.py" "$REF" "$S") || E=999
  echo "$K,$F,0.40,$E" | tee -a "$R"
done; done
echo "--- best ---"; tail -n +2 "$R" | sort -t, -k4 -g | head -4
