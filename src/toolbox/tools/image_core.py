from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

SUPPORTED_INPUT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
FORMAT_EXT = {"keep": None, "jpg": ".jpg", "png": ".png", "webp": ".webp"}
CJK_FONTS = [
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
]


class ImageToolError(ValueError):
    pass


def fit_dimensions(width: int, height: int, max_edge: int | None) -> tuple[int, int]:
    if not max_edge or max_edge <= 0 or max(width, height) <= max_edge:
        return width, height
    scale = max_edge / float(max(width, height))
    return max(1, int(round(width * scale))), max(1, int(round(height * scale)))


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in CJK_FONTS:
        if Path(candidate).is_file():
            try:
                return ImageFont.truetype(candidate, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _add_watermark(image: Image.Image, text: str) -> Image.Image:
    if not text.strip():
        return image
    base = image.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font_size = max(14, min(base.size) // 22)
    font = _load_font(font_size)
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    margin = max(10, int(min(base.size) * 0.02))
    x = max(0, base.size[0] - text_width - margin)
    y = max(0, base.size[1] - text_height - margin)
    # 半透明阴影 + 白色文字，保证深浅背景都可读
    draw.text((x + 1, y + 1), text, font=font, fill=(0, 0, 0, 150))
    draw.text((x, y), text, font=font, fill=(255, 255, 255, 220))
    return Image.alpha_composite(base, overlay)


def _unique_target(out_dir: Path, stem: str, extension: str) -> Path:
    candidate = out_dir / f"{stem}{extension}"
    index = 1
    while candidate.exists():
        candidate = out_dir / f"{stem}_{index}{extension}"
        index += 1
    return candidate


def process_image(
    src: str | Path,
    out_dir: str | Path,
    *,
    max_edge: int | None = None,
    quality: int = 85,
    fmt: str = "keep",
    watermark: str = "",
) -> Path:
    source = Path(src)
    if not source.is_file():
        raise ImageToolError(f"文件不存在：{source}")
    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    try:
        with Image.open(source) as opened:
            image = ImageOps.exif_transpose(opened)
            original_format = (opened.format or "").lower()
            if original_format == "jpeg":
                original_format = "jpg"
            new_size = fit_dimensions(image.width, image.height, max_edge)
            if new_size != image.size:
                image = image.resize(new_size, Image.LANCZOS)
            if watermark.strip():
                image = _add_watermark(image, watermark.strip())
            chosen = fmt if fmt in FORMAT_EXT else "keep"
            if chosen == "keep":
                if original_format in {"jpg", "png", "webp"}:
                    out_fmt = original_format
                    extension = FORMAT_EXT[out_fmt]
                else:
                    out_fmt = "png"
                    extension = ".png"
            else:
                out_fmt = chosen
                extension = FORMAT_EXT[chosen]
            assert extension is not None

            if out_fmt == "jpg":
                if image.mode in ("RGBA", "LA", "P"):
                    background = Image.new("RGB", image.size, (255, 255, 255))
                    rgba = image.convert("RGBA")
                    background.paste(rgba, mask=rgba.split()[-1])
                    image = background
                else:
                    image = image.convert("RGB")
            elif out_fmt in {"png", "webp"} and image.mode == "P":
                image = image.convert("RGBA")

            # 输出到源文件同目录时避免覆盖原图
            stem = source.stem
            save_name = f"{stem}_processed"
            if target_dir.resolve() != source.parent.resolve():
                save_name = stem
            target = _unique_target(target_dir, save_name, extension)
            save_kwargs: dict[str, object] = {}
            if out_fmt in {"jpg", "webp"}:
                save_kwargs["quality"] = max(1, min(int(quality), 100))
                if out_fmt == "jpg":
                    save_kwargs["optimize"] = True
            elif out_fmt == "png":
                save_kwargs["optimize"] = True
            image.save(
                target, format=out_fmt.upper() if out_fmt != "jpg" else "JPEG", **save_kwargs
            )
            return target
    except ImageToolError:
        raise
    except (OSError, ValueError) as exc:
        raise ImageToolError(f"处理失败：{exc}") from exc


def collect_images(paths: list[str]) -> list[str]:
    images: list[str] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            for child in sorted(path.iterdir()):
                if child.is_file() and child.suffix.lower() in SUPPORTED_INPUT:
                    images.append(str(child))
        elif path.is_file() and path.suffix.lower() in SUPPORTED_INPUT:
            images.append(str(path))
    # 去重并保持顺序
    seen: set[str] = set()
    result: list[str] = []
    for path in images:
        key = str(Path(path).resolve())
        if key not in seen:
            seen.add(key)
            result.append(path)
    return result


def default_output_dir(images: list[str]) -> Path:
    if not images:
        return Path.home() / "Pictures" / "QToolbox-processed"
    first = Path(images[0]).parent
    return first / "processed"
