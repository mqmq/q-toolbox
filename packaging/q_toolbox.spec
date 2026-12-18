# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 配置：小Q工具箱 macOS .app / Windows onedir。"""

import os
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files

ROOT = Path(SPECPATH).resolve().parent  # noqa: F821
SRC = ROOT / "src"
APP_NAME = "QToolbox"
APP_TITLE = "小Q工具箱"

datas = [
    (str(ROOT / "assets"), "assets"),
    (str(ROOT / "docs" / "client-guide.md"), "docs"),
]
datas += collect_data_files("PIL")
hiddenimports = ["tkinter", "tkinter.ttk", "tkinter.filedialog", "tkinter.messagebox", "PIL._tkinter_finder"]
excludes = ["pytest", "ruff", "numpy", "matplotlib", "IPython", "notebook"]

a = Analysis(
    [str(ROOT / "packaging" / "entry.py")],
    pathex=[str(SRC)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
)
pyz = PYZ(a.pure)

if sys.platform == "darwin":
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name=APP_NAME,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=os.environ.get("CODESIGN_IDENTITY") or None,
        entitlements_file=None,
    )
    coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, upx_exclude=[], name=APP_NAME)
    app = BUNDLE(
        coll,
        name=f"{APP_TITLE}.app",
        icon=str(ROOT / "assets" / "icon.icns"),
        bundle_identifier="com.xiaoq.toolbox",
        info_plist={
            "CFBundleDisplayName": APP_TITLE,
            "CFBundleName": APP_TITLE,
            "CFBundleShortVersionString": "0.1.0",
            "CFBundleVersion": "0.1.0",
            "LSMinimumSystemVersion": "12.0",
            "NSHighResolutionCapable": True,
            "NSRequiresAquaSystemAppearance": False,
        },
    )
else:
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name=APP_NAME,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        icon=str(ROOT / "assets" / "icon.ico"),
    )
    coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, upx_exclude=[], name=APP_NAME)
