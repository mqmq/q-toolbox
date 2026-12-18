#!/usr/bin/env bash
# 构建自包含 macOS .app 和 .dmg 安装镜像。
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"
VENV="${QTOOLBOX_VENV:-$PROJECT_ROOT/.venv}"
PYTHON="$VENV/bin/python"

[[ -x "$PYTHON" ]] || { echo "错误：未找到 $PYTHON，请先运行 bash scripts/setup-macos.sh。" >&2; exit 1; }
cd "$PROJECT_ROOT"

if [[ ! -f assets/icon.icns || ! -f assets/logo_64.png ]]; then
    "$PYTHON" scripts/make_assets.py
fi

"$PYTHON" -m pip install -q pyinstaller pillow
rm -rf build dist "小Q工具箱.app" dist/*.dmg dist/QToolbox 2>/dev/null || true

echo "PyInstaller 打包中 ..."
"$PYTHON" -m PyInstaller packaging/q_toolbox.spec \
    --noconfirm --clean --distpath dist --workpath build

APP="dist/小Q工具箱.app"
[[ -d "$APP" ]] || { echo "错误：未生成 $APP" >&2; exit 1; }
rm -rf dist/QToolbox

if [[ -n "${CODESIGN_IDENTITY:-}" ]]; then
    echo "使用 Developer ID 签名：$CODESIGN_IDENTITY"
    codesign --force --deep --options runtime --timestamp --sign "$CODESIGN_IDENTITY" "$APP"
else
    echo "未设置 CODESIGN_IDENTITY，使用 ad-hoc 签名（仅本机可运行）。"
    codesign --force --deep --sign - "$APP" >/dev/null 2>&1 || true
fi
codesign --verify --deep --strict "$APP" >/dev/null 2>&1 && echo "签名校验通过。" || echo "警告：签名校验未通过。"

if [[ "${SKIP_DMG:-0}" == "1" ]]; then
    echo "已生成：$APP"
    exit 0
fi

VERSION="$("$PYTHON" -c "import tomllib; print(tomllib.load(open('pyproject.toml','rb'))['project']['version'])")"
ARCH="$(uname -m)"
DMG="dist/QToolbox-${VERSION}-macos-${ARCH}.dmg"
STAGE="$(mktemp -d)"
cp -R "$APP" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
hdiutil create -volname "小Q工具箱" -srcfolder "$STAGE" -ov -format UDZO "$DMG" >/dev/null
rm -rf "$STAGE"

echo
echo "构建完成："
echo "  $PROJECT_ROOT/$APP"
echo "  $PROJECT_ROOT/$DMG"
