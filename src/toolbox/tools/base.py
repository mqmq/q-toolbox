from __future__ import annotations

from tkinter import ttk


class ToolPage(ttk.Frame):
    name = "工具"
    description = ""

    def __init__(self, parent, app) -> None:
        super().__init__(parent, padding=0)
        self.app = app
        self.build()

    def build(self) -> None:  # pragma: no cover - 由子类实现
        raise NotImplementedError

    def on_show(self) -> None:
        pass

    def on_hide(self) -> None:
        pass

    def on_close(self) -> None:
        pass
