#!/bin/bash
cd "$(dirname "$0")"
xhost +local:docker >/dev/null 2>&1 || echo "xhost yok: sudo apt install x11-xserver-utils"
mkdir -p logs && chmod a+rwx logs
export INPUT_GID="$(getent group input | cut -d: -f3)"
FILES="-f docker-compose.yml"
if command -v nvidia-smi >/dev/null 2>&1 && docker info 2>/dev/null | grep -qi nvidia; then
  FILES="$FILES -f docker-compose.gpu.yml"
  echo "NVIDIA GPU modu"
fi
docker compose $FILES up --build "$@"
