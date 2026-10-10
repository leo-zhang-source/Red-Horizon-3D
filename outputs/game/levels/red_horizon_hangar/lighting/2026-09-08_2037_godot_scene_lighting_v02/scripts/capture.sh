#!/bin/zsh
# Copy the capture harness in, render one frame, copy it out, clean up.
set -e
B="${0:A:h}/.."
PROJ="$B/godot_project"
OUT="$1"
GODOT=/Applications/Godot.app/Contents/MacOS/Godot
cp "$B/scripts/_capture.gd" "$PROJ/_capture.gd"
cat > "$PROJ/_capture.tscn" <<'TSCN'
[gd_scene load_steps=3 format=3]
[ext_resource type="PackedScene" path="res://main.tscn" id="1_main"]
[ext_resource type="Script" path="res://_capture.gd" id="2_cap"]
[node name="Capture" type="Node"]
script = ExtResource("2_cap")
[node name="Main" parent="." instance=ExtResource("1_main")]
TSCN
RH_SHOT="$OUT" "$GODOT" --path "$PROJ" --resolution 1600x1000 --position 40,40 res://_capture.tscn 2>&1 | grep -viE '^$|^Godot Engine|OpenGL|Vulkan|Metal API' || true
rm -f "$PROJ/_capture.gd" "$PROJ/_capture.tscn" "$PROJ/_capture.gd.uid"
