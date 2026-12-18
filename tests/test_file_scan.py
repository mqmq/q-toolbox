from pathlib import Path

import pytest

from toolbox.tools.file_scan import human_size, scan_large_files


def test_scan_filters_sorts_and_limits(tmp_path):
    (tmp_path / "small.bin").write_bytes(b"x" * 10)
    (tmp_path / "big.bin").write_bytes(b"x" * 1000)
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "medium.bin").write_bytes(b"x" * 500)

    results = scan_large_files(tmp_path, 100)
    assert [Path(item.path).name for item in results] == ["big.bin", "medium.bin"]
    limited = scan_large_files(tmp_path, 0, limit=1)
    assert len(limited) == 1 and Path(limited[0].path).name == "big.bin"
    with_bytes = scan_large_files(tmp_path, 0)
    assert [item.size for item in with_bytes] == [1000, 500, 10]


def test_scan_skips_hidden_dirs(tmp_path):
    hidden = tmp_path / ".hidden"
    hidden.mkdir()
    (hidden / "secret.bin").write_bytes(b"x" * 100)
    (tmp_path / "visible.bin").write_bytes(b"x" * 50)
    results = scan_large_files(tmp_path, 0)
    names = [Path(item.path).name for item in results]
    assert names == ["visible.bin"]


def test_scan_cancel_and_progress(tmp_path):
    for index in range(10):
        (tmp_path / f"f{index}.bin").write_bytes(b"x" * (index + 1))
    progress_calls = []
    scan_large_files(tmp_path, 0, progress=lambda scanned, _path: progress_calls.append(scanned))
    assert progress_calls and progress_calls[-1] == 10
    stopped = scan_large_files(tmp_path, 0, should_stop=lambda: True)
    assert stopped == []


def test_scan_invalid_root(tmp_path):
    with pytest.raises(ValueError):
        scan_large_files(tmp_path / "missing")


def test_human_size():
    assert human_size(0) == "0 B"
    assert human_size(512) == "512 B"
    assert human_size(2048) == "2.0 KB"
    assert human_size(5 * 1024 * 1024) == "5.0 MB"
