#!/bin/zsh
# Drop a capture harness into the live project, grab the frames, clean up again.
set -e
B="${0:A:h}/.."
P="${0:A:h}"
while [[ "$P" != "/" && ! -f "$P/AGENTS.md" ]]; do P="${P:h}"; done
PROJ="${2:-$P/godot_project}"
OUT="$1"
GODOT=/Applications/Godot.app/Contents/MacOS/Godot
mkdir -p "$OUT"
cp "$B/scripts/_shots.gd" "$PROJ/_shots.gd"
cat > "$PROJ/_shots.tscn" <<'TSCN'
[gd_scene load_steps=3 format=3]
[ext_resource type="PackedScene" path="res://main.tscn" id="1_main"]
[ext_resource type="Script" path="res://_shots.gd" id="2_shots"]
[node name="Shots" type="Node"]
script = ExtResource("2_shots")
[node name="Main" parent="." instance=ExtResource("1_main")]
TSCN
RH_OUTDIR="$OUT" "$GODOT" --path "$PROJ" --resolution 1120x630 --position 40,40 res://_shots.tscn 2>&1 \
  | grep -E "SHOT |SHOTS_DONE|ERROR|SCRIPT ERROR" || true
rm -f "$PROJ/_shots.gd" "$PROJ/_shots.tscn" "$PROJ/_shots.gd.uid"
