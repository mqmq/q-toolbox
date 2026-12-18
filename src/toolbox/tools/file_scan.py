from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class FileInfo:
    path: str
    size: int
    mtime: float


def scan_large_files(
    root: str | Path,
    min_bytes: int = 0,
    *,
    limit: int = 300,
    progress: Callable[[int, str], None] | None = None,
    should_stop: Callable[[], bool] | None = None,
) -> list[FileInfo]:
    """递归扫描目录，返回不小于 min_bytes 的最大文件（按大小降序，最多 limit 条）。"""

    base = Path(root)
    if not base.is_dir():
        raise ValueError(f"目录不存在：{root}")
    results: list[FileInfo] = []
    scanned = 0
    for dirpath, dirnames, filenames in os.walk(base, onerror=lambda _error: None):
        if should_stop is not None and should_stop():
            break
        dirnames[:] = [name for name in dirnames if not name.startswith(".")]
        for filename in filenames:
            path = os.path.join(dirpath, filename)
            try:
                stat = os.stat(path)
            except OSError:
                continue
            scanned += 1
            if stat.st_size >= min_bytes and stat.st_size > 0:
                results.append(FileInfo(path=path, size=stat.st_size, mtime=stat.st_mtime))
            if progress is not None and scanned % 500 == 0:
                progress(scanned, dirpath)
    results.sort(key=lambda item: item.size, reverse=True)
    if progress is not None:
        progress(scanned, str(base))
    return results[: max(1, limit)]


def human_size(size: int | float) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            if unit == "B":
                return f"{int(value)} B"
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} TB"
