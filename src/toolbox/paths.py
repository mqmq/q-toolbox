from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "小Q工具箱"
APP_VERSION = "0.1.0"
APP_ID = "com.xiaoq.toolbox"


def app_data_dir() -> Path:
    override = os.environ.get("QTOOLBOX_DATA_DIR")
    if override:
        return Path(override).expanduser()
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "QToolbox"
    if sys.platform == "win32":
        base = os.environ.get("APPDATA")
        return Path(base) / "QToolbox" if base else Path.home() / "QToolbox"
    base = os.environ.get("XDG_CONFIG_HOME")
    return (Path(base) if base else Path.home() / ".config") / "q-toolbox"


def resource_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return Path(__file__).resolve().parents[2]


def assets_dir() -> Path:
    return resource_root() / "assets"


def clipboard_path() -> Path:
    return app_data_dir() / "clipboard.json"
