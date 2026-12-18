#!/usr/bin/env bash
# 创建开发虚拟环境并运行离线自检。
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"
VENV="${QTOOLBOX_VENV:-$PROJECT_ROOT/.venv}"

PYTHON_BIN="${PYTHON_BIN:-$(command -v python3.12 || command -v python3)}"
[[ -n "$PYTHON_BIN" ]] || { echo "错误：需要 Python 3.10+。" >&2; exit 1; }

"$PYTHON_BIN" -m venv "$VENV"
"$VENV/bin/python" -m pip install -q --upgrade pip
"$VENV/bin/python" -m pip install -q -e "$PROJECT_ROOT[dev]"
"$VENV/bin/python" -m toolbox.app --check
echo
echo "安装完成。运行："
echo "  bash scripts/run.sh"
echo "  或构建安装包：bash scripts/build-macos.sh"
