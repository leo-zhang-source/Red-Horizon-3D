#!/bin/zsh
# One Godot launch, every review camera. Args: output dir.
set -e
B="${0:A:h}/.."
PROJ="$B/godot_project"
OUT="${1:-$B/renders/final}"
mkdir -p "$OUT" "$B/temp"
python3 "$B/scripts/make_shots.py" "$B/temp/shots.json"
cp "$B/scripts/_multishot.gd" "$PROJ/_multishot.gd"
cat > "$PROJ/_multishot.tscn" <<'TSCN'
[gd_scene load_steps=3 format=3]
[ext_resource type="PackedScene" path="res://main.tscn" id="1_main"]
[ext_resource type="Script" path="res://_multishot.gd" id="2_s"]
[node name="Shots" type="Node"]
script = ExtResource("2_s")
[node name="Main" parent="." instance=ExtResource("1_main")]
TSCN
RH_CAMS="$B/temp/shots.json" RH_OUTDIR="$OUT" \
  /Applications/Godot.app/Contents/MacOS/Godot --path "$PROJ" \
  --resolution 1600x1000 --position 40,40 res://_multishot.tscn 2>&1 | grep -E 'SHOT|ERROR|SCRIPT'
rm -f "$PROJ/_multishot.gd" "$PROJ/_multishot.tscn" "$PROJ/_multishot.gd.uid"
