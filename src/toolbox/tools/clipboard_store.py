from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class ClipEntry:
    text: str
    time: float
    pinned: bool = False


class ClipboardStore:
    """剪贴板历史的纯本地存储，保留最近的文本记录。"""

    def __init__(self, path: Path, limit: int = 300) -> None:
        self.path = path
        self.limit = max(10, limit)
        self.entries: list[ClipEntry] = []
        self.load()

    def load(self) -> None:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            self.entries = []
            return
        entries: list[ClipEntry] = []
        if isinstance(data, list):
            for item in data:
                if not isinstance(item, dict) or not isinstance(item.get("text"), str):
                    continue
                try:
                    timestamp = float(item.get("time") or 0)
                except (TypeError, ValueError):
                    timestamp = 0.0
                entries.append(
                    ClipEntry(
                        text=item["text"],
                        time=timestamp,
                        pinned=bool(item.get("pinned", False)),
                    )
                )
        self.entries = entries[: self.limit]

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            payload = [asdict(entry) for entry in self.entries]
            self.path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8"
            )
        except OSError:
            pass

    def _trim(self) -> None:
        if len(self.entries) <= self.limit:
            return
        pinned = [entry for entry in self.entries if entry.pinned]
        unpinned = [entry for entry in self.entries if not entry.pinned]
        keep_unpinned = max(0, self.limit - len(pinned))
        # 保留置顶项和最新的未置顶项，尽量维持原有顺序
        allowed = {id(entry) for entry in pinned + unpinned[:keep_unpinned]}
        self.entries = [entry for entry in self.entries if id(entry) in allowed]

    def add(self, text: str, *, now: float | None = None) -> bool:
        if not text or not text.strip():
            return False
        # 与最近一条相同则不重复记录
        if self.entries and self.entries[0].text == text:
            self.entries[0].time = time.time() if now is None else now
            return False
        existing = next((entry for entry in self.entries if entry.text == text), None)
        if existing is not None:
            self.entries.remove(existing)
            existing.time = time.time() if now is None else now
            self.entries.insert(0, existing)
        else:
            self.entries.insert(0, ClipEntry(text=text, time=time.time() if now is None else now))
        self._trim()
        self.save()
        return True

    def toggle_pin(self, index: int) -> None:
        if 0 <= index < len(self.entries):
            self.entries[index].pinned = not self.entries[index].pinned
            self.save()

    def delete(self, index: int) -> None:
        if 0 <= index < len(self.entries):
            del self.entries[index]
            self.save()

    def clear_unpinned(self) -> None:
        self.entries = [entry for entry in self.entries if entry.pinned]
        self.save()

    def filtered(self, query: str = "") -> list[tuple[int, ClipEntry]]:
        keyword = query.strip().lower()
        result: list[tuple[int, ClipEntry]] = []
        for index, entry in enumerate(self.entries):
            if keyword and keyword not in entry.text.lower():
                continue
            result.append((index, entry))
        return result
