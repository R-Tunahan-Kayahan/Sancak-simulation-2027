#!/usr/bin/env bash
# ardupilot_gazebo'daki iris_with_ardupilot modelinden 3 kopya üretir (her biri ayrı FDM portu).
# Kopyalar proje içindeki models/ klasörüne yazılır.
set -e
GZ_DIR="${ARDUPILOT_GAZEBO_DIR:-$HOME/ardupilot_gazebo}"
SRC="$GZ_DIR/models/iris_with_ardupilot"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
[ -d "$SRC" ] || { echo "Bulunamadı: $SRC (ARDUPILOT_GAZEBO_DIR ayarlayın)"; exit 1; }
mkdir -p "$HERE/models"
for i in 1 2 3; do
  DST="$HERE/models/iris_$i"
  PORT=$((9002 + 10 * (i - 1)))
  rm -rf "$DST"; cp -r "$SRC" "$DST"
  sed -i "s#<fdm_port_in>[0-9]*</fdm_port_in>#<fdm_port_in>$PORT</fdm_port_in>#" "$DST/model.sdf"
  sed -i "0,/<name>[^<]*<\/name>/s//<name>iris_$i<\/name>/" "$DST/model.config"
  echo "iris_$i -> fdm_port_in=$PORT"
done
grep -n "fdm_port_in" "$HERE"/models/iris_*/model.sdf
echo "Tamam."
