from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from ..theme import BG, BORDER, MUTED, ui_font
from .base import ToolPage
from .file_scan import FileInfo, human_size, scan_large_files


class BigFilesPage(ToolPage):
    name = "大文件查找"
    description = "扫描文件夹，按大小列出占空间的文件，快速定位大文件。"

    def build(self) -> None:
        self._queue: queue.Queue[tuple] = queue.Queue()
        self._cancel = threading.Event()
        self._worker: threading.Thread | None = None
        self._polling = False
        self._results: list[FileInfo] = []

        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", pady=(0, 10))
        self.folder_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.folder_var, width=52).pack(side="left")
        ttk.Button(
            top, text="选择文件夹", style="Secondary.TButton", command=self.choose_folder
        ).pack(side="left", padx=(8, 0))
        ttk.Button(top, text="开始扫描", style="Primary.TButton", command=self.start_scan).pack(
            side="left", padx=(12, 0)
        )
        self.stop_button = ttk.Button(
            top, text="停止", style="Secondary.TButton", command=self.stop_scan, state="disabled"
        )
        self.stop_button.pack(side="left", padx=(8, 0))

        options = tk.Frame(self, bg=BG)
        options.pack(fill="x", pady=(0, 10))
        tk.Label(options, text="最小文件大小", font=ui_font(10), bg=BG, fg="#1f2937").pack(
            side="left"
        )
        self.min_mb_var = tk.StringVar(value="100")
        ttk.Entry(options, textvariable=self.min_mb_var, width=8).pack(side="left", padx=(6, 4))
        tk.Label(options, text="MB", font=ui_font(10), bg=BG, fg="#1f2937").pack(side="left")
        tk.Label(
            options, text="（按大小降序，最多显示 300 条）", font=ui_font(9), bg=BG, fg=MUTED
        ).pack(side="left", padx=(8, 0))
        self.progress = ttk.Progressbar(
            options,
            mode="indeterminate",
            length=160,
            style="Accent.Horizontal.TProgressbar",
        )
        self.progress.pack(side="right")

        card = tk.Frame(self, bg="#ffffff", highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            card, columns=("size", "time", "path"), show="headings", selectmode="browse"
        )
        self.tree.heading("size", text="大小")
        self.tree.heading("time", text="修改时间")
        self.tree.heading("path", text="路径")
        self.tree.column("size", width=110, anchor="e", stretch=False)
        self.tree.column("time", width=150, anchor="center", stretch=False)
        self.tree.column("path", width=680, anchor="w")
        scroll = ttk.Scrollbar(card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.tag_configure("odd", background="#fbf8f1")
        self.tree.bind("<Double-1>", lambda _event: self.reveal_selected())

        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", pady=(10, 0))
        ttk.Button(
            bottom, text="打开所在文件夹", style="Secondary.TButton", command=self.reveal_selected
        ).pack(side="left")
        ttk.Button(bottom, text="复制路径", style="Secondary.TButton", command=self.copy_path).pack(
            side="left", padx=(8, 0)
        )
        self.status_label = tk.Label(
            bottom, text="选择文件夹后开始扫描。", font=ui_font(9), bg=BG, fg=MUTED
        )
        self.status_label.pack(side="left", padx=(12, 0))

    def choose_folder(self) -> None:
        selected = filedialog.askdirectory(title="选择要扫描的文件夹")
        if selected:
            self.folder_var.set(selected)

    def start_scan(self) -> None:
        if self._worker is not None and self._worker.is_alive():
            return
        folder = self.folder_var.get().strip()
        if not folder or not Path(folder).is_dir():
            messagebox.showwarning("提示", "请选择一个有效的文件夹。", parent=self)
            return
        try:
            min_mb = float(self.min_mb_var.get().strip() or "100")
        except ValueError:
            messagebox.showwarning("提示", "最小文件大小必须是数字。", parent=self)
            return
        if min_mb < 0:
            min_mb = 0
        self._cancel.clear()
        self._results = []
        self.tree.delete(*self.tree.get_children())
        self.status_label.configure(text="扫描中…")
        self.stop_button.configure(state="normal")
        self.progress.start(12)
        self._worker = threading.Thread(
            target=self._scan_worker,
            args=(folder, int(min_mb * 1024 * 1024)),
            daemon=True,
        )
        self._worker.start()
        if not self._polling:
            self._polling = True
            self.after(100, self._poll)

    def _scan_worker(self, folder: str, min_bytes: int) -> None:
        def progress(scanned: int, current: str) -> None:
            self._queue.put(("progress", scanned, current))

        try:
            results = scan_large_files(
                folder,
                min_bytes,
                limit=300,
                progress=progress,
                should_stop=self._cancel.is_set,
            )
            self._queue.put(("done", results, self._cancel.is_set()))
        except Exception as exc:  # noqa: BLE001
            self._queue.put(("error", str(exc)))

    def _poll(self) -> None:
        try:
            while True:
                item = self._queue.get_nowait()
                kind = item[0]
                if kind == "progress":
                    _, scanned, current = item
                    short = current if len(current) <= 60 else "…" + current[-58:]
                    self.status_label.configure(text=f"已扫描 {scanned} 个文件 · {short}")
                elif kind == "done":
                    _, results, cancelled = item
                    self._results = results
                    self._populate(results)
                    prefix = "已停止，" if cancelled else "扫描完成，"
                    self.status_label.configure(text=f"{prefix}找到 {len(results)} 个文件。")
                    self.stop_button.configure(state="disabled")
                    self.progress.stop()
                    self._polling = False
                    return
                elif kind == "error":
                    self.status_label.configure(text=f"扫描失败：{item[1]}")
                    self.stop_button.configure(state="disabled")
                    self.progress.stop()
                    self._polling = False
                    return
        except queue.Empty:
            pass
        if self._polling:
            self.after(120, self._poll)

    def _populate(self, results: list[FileInfo]) -> None:
        self.tree.delete(*self.tree.get_children())
        for index, info in enumerate(results):
            modified = time.strftime("%Y-%m-%d %H:%M", time.localtime(info.mtime))
            tags = ("odd",) if index % 2 == 1 else ()
            self.tree.insert(
                "",
                "end",
                iid=f"row{index}",
                values=(human_size(info.size), modified, info.path),
                tags=tags,
            )

    def stop_scan(self) -> None:
        self._cancel.set()
        self.status_label.configure(text="正在停止…")

    def _selected_path(self) -> str | None:
        selection = self.tree.selection()
        if not selection:
            return None
        try:
            index = int(selection[0].replace("row", ""))
            return self._results[index].path
        except (ValueError, IndexError):
            return None

    def reveal_selected(self) -> None:
        path = self._selected_path()
        if not path:
            messagebox.showinfo("提示", "请先选择一个文件。", parent=self)
            return
        if sys.platform == "darwin":
            subprocess.Popen(["open", "-R", path])
        elif sys.platform == "win32":
            subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
        else:
            subprocess.Popen(["xdg-open", str(Path(path).parent)])

    def copy_path(self) -> None:
        path = self._selected_path()
        if not path:
            messagebox.showinfo("提示", "请先选择一个文件。", parent=self)
            return
        self.clipboard_clear()
        self.clipboard_append(path)
        self.status_label.configure(text="已复制路径。")
