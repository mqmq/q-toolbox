from pathlib import Path

from PIL import Image

from toolbox.tools.image_core import (
    ImageToolError,
    collect_images,
    fit_dimensions,
    process_image,
)


def make_image(path: Path, size=(200, 100), color=(200, 30, 30)) -> Path:
    Image.new("RGB", size, color).save(path)
    return path


def test_fit_dimensions_keeps_ratio():
    assert fit_dimensions(200, 100, 0) == (200, 100)
    assert fit_dimensions(200, 100, None) == (200, 100)
    assert fit_dimensions(200, 100, 100) == (100, 50)
    assert fit_dimensions(100, 200, 100) == (50, 100)
    assert fit_dimensions(100, 100, 500) == (100, 100)


def test_process_resize_and_output_name(tmp_path):
    src = make_image(tmp_path / "photo.png")
    out = tmp_path / "out"
    result = process_image(src, out, max_edge=100)
    assert result.parent == out
    assert result.name == "photo.png"
    with Image.open(result) as image:
        assert image.size == (100, 50)


def test_same_directory_does_not_overwrite_source(tmp_path):
    src = make_image(tmp_path / "photo.png")
    result = process_image(src, tmp_path, max_edge=100)
    assert result.name == "photo_processed.png"
    assert src.exists()


def test_convert_format_and_watermark(tmp_path):
    src = make_image(tmp_path / "photo.png")
    out = tmp_path / "out"
    plain = process_image(src, out, fmt="jpg", quality=70)
    marked = process_image(src, out, fmt="jpg", watermark="小Q")
    assert plain.suffix == ".jpg" and marked.suffix == ".jpg"
    with Image.open(plain) as image:
        assert image.format == "JPEG"
    # 水印会改变像素，因此文件大小/内容不同
    assert plain.read_bytes() != marked.read_bytes()
    assert len(marked.read_bytes()) > 0


def test_rgba_to_jpg_gets_white_background(tmp_path):
    src = tmp_path / "alpha.png"
    Image.new("RGBA", (40, 40), (0, 0, 0, 0)).save(src)
    result = process_image(src, tmp_path / "out", fmt="jpg")
    with Image.open(result) as image:
        assert image.mode == "RGB"
        assert image.getpixel((0, 0)) == (255, 255, 255)


def test_invalid_input_raises(tmp_path):
    try:
        process_image(tmp_path / "missing.png", tmp_path / "out")
    except ImageToolError as exc:
        assert "不存在" in str(exc)
    else:
        raise AssertionError("expected ImageToolError")


def test_collect_images_filters_and_dedupes(tmp_path):
    make_image(tmp_path / "a.png")
    make_image(tmp_path / "b.jpg")
    (tmp_path / "note.txt").write_text("x", encoding="utf-8")
    nested = tmp_path / "sub"
    nested.mkdir()
    make_image(nested / "c.webp")
    found = collect_images([str(tmp_path), str(tmp_path / "a.png")])
    names = sorted(Path(path).name for path in found)
    assert names == ["a.png", "b.jpg"]
    found_nested = collect_images([str(nested)])
    assert [Path(p).name for p in found_nested] == ["c.webp"]
