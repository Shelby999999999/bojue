#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -f .env ]]; then
  echo "缺少 .env；请先 cp .env.example .env 并填写 PRIVATE_KEY。" >&2
  exit 1
fi

if [[ -x .venv/bin/python ]]; then
  exec .venv/bin/python giwa_client.py "$@"
fi

if command -v python3 >/dev/null 2>&1; then
  exec python3 giwa_client.py "$@"
fi

echo "未找到 Python 3。请先安装 Python 3.10+ 和 requirements.txt 中的依赖。" >&2
exit 1
