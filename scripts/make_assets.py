#!/usr/bin/env python3
"""生成小Q工具箱 Logo 与 macOS/Windows 图标（需要 pillow）。"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
SIZE = 1024
BLUE_TOP = (37, 99, 235)
BLUE_BOTTOM = (23, 55, 138)
WHITE = (255, 255, 255)
GOLD = (251, 191, 36)
NAVY = (23, 37, 84)

FONTS = [
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in FONTS:
        if Path(candidate).is_file():
            try:
                return ImageFont.truetype(candidate, size)
            except OSError:
                continue
    return ImageFont.load_default()


def render_logo(size: int = SIZE) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    for y in range(size):
        ratio = y / max(1, size - 1)
        color = tuple(
            int(BLUE_TOP[i] + (BLUE_BOTTOM[i] - BLUE_TOP[i]) * ratio) for i in range(3)
        ) + (255,)
        draw.line([(0, y), (size, y)], fill=color)

    # 柔和装饰圆
    decor = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(decor)
    d.ellipse((-160, -220, 420, 360), fill=(255, 255, 255, 28))
    d.ellipse((620, 640, 1240, 1260), fill=(255, 255, 255, 22))
    img.alpha_composite(decor)
    draw = ImageDraw.Draw(img)

    # 工具箱提手
    draw.rounded_rectangle(
        (338, 232, 686, 520),
        radius=110,
        outline=WHITE,
        width=52,
    )
    # 工具箱箱体
    draw.rounded_rectangle((182, 392, 842, 820), radius=88, fill=WHITE)
    # 箱盖分界线
    draw.line((182, 520, 842, 520), fill=(37, 99, 235), width=26)
    # 锁扣
    draw.rounded_rectangle((444, 470, 580, 610), radius=28, fill=GOLD)
    draw.rounded_rectangle((486, 516, 538, 566), radius=14, fill=NAVY)
    # Q 字
    font = load_font(230)
    draw.text((512, 672), "Q", font=font, fill=BLUE_TOP, anchor="mm")
    # 右下角小尾巴
    draw.line((592, 726, 680, 800), fill=BLUE_TOP, width=48)
    draw.ellipse((638, 760, 704, 826), fill=BLUE_TOP)
    return img


def export_icons(logo: Image.Image) -> None:
    iconset = ASSETS / "icon.iconset"
    if iconset.exists():
        shutil.rmtree(iconset)
    if sys.platform != "darwin":
        return
    iconset.mkdir()
    specs = [
        ("icon_16x16.png", 16),
        ("icon_16x16@2x.png", 32),
        ("icon_32x32.png", 32),
        ("icon_32x32@2x.png", 64),
        ("icon_128x128.png", 128),
        ("icon_128x128@2x.png", 256),
        ("icon_256x256.png", 256),
        ("icon_256x256@2x.png", 512),
        ("icon_512x512.png", 512),
        ("icon_512x512@2x.png", 1024),
    ]
    for name, size in specs:
        logo.resize((size, size), Image.LANCZOS).save(iconset / name)
    subprocess.run(
        ["/usr/bin/iconutil", "-c", "icns", str(iconset), "-o", str(ASSETS / "icon.icns")],
        check=True,
    )
    shutil.rmtree(iconset)


def main() -> int:
    ASSETS.mkdir(exist_ok=True)
    logo = render_logo(SIZE)
    logo.save(ASSETS / "logo.png")
    logo.resize((64, 64), Image.LANCZOS).save(ASSETS / "logo_64.png")
    logo.resize((256, 256), Image.LANCZOS).save(ASSETS / "logo_256.png")
    logo.save(
        ASSETS / "icon.ico",
        sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    export_icons(logo)
    print("已生成 assets/logo.png, logo_64.png, logo_256.png, icon.ico, icon.icns")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
