#!/usr/bin/env bash
set -euo pipefail

HOST="${BRIEFDESK_HOST:-127.0.0.1}"
PORT="${1:-${BRIEFDESK_PORT:-8234}}"
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

if ! command -v python3 >/dev/null 2>&1; then
  echo "未检测到 python3，请先安装 Python 3.8+"
  exit 1
fi

echo "✓ Python: $(python3 --version)"
echo "· 启动 BriefDesk（http://${HOST}:${PORT}）"
exec env BRIEFDESK_HOST="$HOST" BRIEFDESK_PORT="$PORT" python3 backend/server.py "$PORT"
