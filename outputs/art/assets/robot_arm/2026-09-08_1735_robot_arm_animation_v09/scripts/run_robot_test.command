#!/bin/zsh
set -e
robot_batch_dir="$(cd -- "$(dirname -- "$0")/.." && pwd)"
robot_project_dir="$(cd -- "$robot_batch_dir/../.." && pwd)"
exec /Applications/Godot.app/Contents/MacOS/Godot --path "$robot_project_dir/godot_project" res://v09_robot_test/robot_animation_test.tscn
