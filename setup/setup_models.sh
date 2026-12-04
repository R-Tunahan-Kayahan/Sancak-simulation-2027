#!/usr/bin/env bash
# ardupilot_gazebo'daki iris_with_ardupilot + iris_with_standoffs modellerinden 3 SANCAK İHA modeli üretir
# (her biri ayrı FDM portu, kendi kamera topic'i). Fizik orijinalle aynıdır; yalnızca görünüm değişir:
# karbon gövde, önde turuncu / arkada siyah pervaneler, kızaklı bacaklar ve gövde altında kamera.
# Kopyalar proje içindeki models/ klasörüne yazılır. (main.py, modeller yoksa bunu kendisi de yapar.)
set -e
HERE="$(cd "$(dirname "$0")/.." && pwd)"
cd "$HERE"
python3 -m sancak.sim.model_builder "${1:-3}"
grep -n "fdm_port_in" "$HERE"/models/iris_*/model.sdf
