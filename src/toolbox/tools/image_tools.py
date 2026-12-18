from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from ..theme import BG, BORDER, INK, MUTED, ui_font
from .base import ToolPage
from .image_core import (
    ImageToolError,
    collect_images,
    default_output_dir,
    process_image,
)

FORMAT_LABELS = {"保持原格式": "keep", "JPG": "jpg", "PNG": "png", "WebP": "webp"}


class ImageToolsPage(ToolPage):
    name = "图片批处理"
    description = "批量缩放、压缩、转换格式和添加水印，全部本地处理。"

    def build(self) -> None:
        self.images: list[str] = []
        self._queue: queue.Queue[tuple] = queue.Queue()
        self._worker: threading.Thread | None = None
        self._polling = False
        self._last_output: Path | None = None

        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", pady=(0, 10))
        ttk.Button(top, text="添加图片", style="Secondary.TButton", command=self.add_files).pack(
            side="left"
        )
        ttk.Button(top, text="添加文件夹", style="Secondary.TButton", command=self.add_folder).pack(
            side="left", padx=(8, 0)
        )
        ttk.Button(top, text="清空列表", style="Secondary.TButton", command=self.clear_files).pack(
            side="left", padx=(8, 0)
        )
        self.count_label = tk.Label(top, text="未添加图片", font=ui_font(10), bg=BG, fg=MUTED)
        self.count_label.pack(side="left", padx=(12, 0))

        list_card = tk.Frame(self, bg="#ffffff", highlightbackground=BORDER, highlightthickness=1)
        list_card.pack(fill="both", expand=True, pady=(0, 10))
        self.tree = ttk.Treeview(list_card, columns=("file",), show="headings", height=7)
        self.tree.heading("file", text="待处理图片")
        self.tree.column("file", anchor="w", width=700)
        self.tree.tag_configure("odd", background="#fbf8f1")
        scroll = ttk.Scrollbar(list_card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        options = tk.Frame(
            self, bg="#fffdf8", highlightbackground=BORDER, highlightthickness=1, padx=14, pady=12
        )
        options.pack(fill="x")
        self.max_edge_var = tk.StringVar(value="0")
        self.quality_var = tk.StringVar(value="85")
        self.format_var = tk.StringVar(value="保持原格式")
        self.watermark_var = tk.StringVar()
        self.output_var = tk.StringVar()

        row1 = tk.Frame(options, bg="#fffdf8")
        row1.pack(fill="x", pady=3)
        tk.Label(row1, text="最长边(px，0=不缩放)", font=ui_font(10), bg="#fffdf8", fg=INK).pack(
            side="left"
        )
        ttk.Entry(row1, textvariable=self.max_edge_var, width=8).pack(side="left", padx=(6, 14))
        tk.Label(row1, text="质量(1-100)", font=ui_font(10), bg="#fffdf8", fg=INK).pack(side="left")
        ttk.Entry(row1, textvariable=self.quality_var, width=6).pack(side="left", padx=(6, 14))
        tk.Label(row1, text="输出格式", font=ui_font(10), bg="#fffdf8", fg=INK).pack(side="left")
        ttk.Combobox(
            row1,
            textvariable=self.format_var,
            values=list(FORMAT_LABELS.keys()),
            state="readonly",
            width=11,
        ).pack(side="left", padx=(6, 0))

        row2 = tk.Frame(options, bg="#fffdf8")
        row2.pack(fill="x", pady=3)
        tk.Label(row2, text="水印文字", font=ui_font(10), bg="#fffdf8", fg=INK).pack(side="left")
        ttk.Entry(row2, textvariable=self.watermark_var, width=42).pack(side="left", padx=(6, 0))
        tk.Label(row2, text="留空表示不添加", font=ui_font(9), bg="#fffdf8", fg=MUTED).pack(
            side="left", padx=(8, 0)
        )

        row3 = tk.Frame(options, bg="#fffdf8")
        row3.pack(fill="x", pady=3)
        tk.Label(row3, text="输出目录", font=ui_font(10), bg="#fffdf8", fg=INK).pack(side="left")
        ttk.Entry(row3, textvariable=self.output_var, width=54).pack(side="left", padx=(6, 6))
        ttk.Button(row3, text="选择", style="Secondary.TButton", command=self.choose_output).pack(
            side="left"
        )

        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", pady=(10, 0))
        self.start_button = ttk.Button(
            bottom, text="开始处理", style="Primary.TButton", command=self.start
        )
        self.start_button.pack(side="left")
        self.open_button = ttk.Button(
            bottom, text="打开输出目录", style="Secondary.TButton", command=self.open_output
        )
        self.open_button.pack(side="left", padx=(8, 0))
        self.status_label = tk.Label(
            bottom, text="添加图片并设置参数后开始处理。", font=ui_font(9), bg=BG, fg=MUTED
        )
        self.status_label.pack(side="left", padx=(12, 0))
        self.progress = ttk.Progressbar(
            bottom,
            mode="determinate",
            length=160,
            style="Accent.Horizontal.TProgressbar",
        )
        self.progress.pack(side="right")

    def add_files(self) -> None:
        selected = filedialog.askopenfilenames(
            title="选择图片",
            filetypes=[
                ("图片", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff"),
                ("所有文件", "*.*"),
            ],
        )
        if selected:
            self._add(list(selected))

    def add_folder(self) -> None:
        folder = filedialog.askdirectory(title="选择图片文件夹")
        if folder:
            self._add([folder])

    def _add(self, paths: list[str]) -> None:
        found = collect_images(paths)
        existing = {str(Path(path).resolve()) for path in self.images}
        for path in found:
            key = str(Path(path).resolve())
            if key not in existing:
                self.images.append(path)
                existing.add(key)
        if not self.output_var.get().strip() and self.images:
            self.output_var.set(str(default_output_dir(self.images)))
        self._refresh_list()
        self.status_label.configure(text=f"已添加 {len(found)} 张图片。")

    def clear_files(self) -> None:
        self.images = []
        self._refresh_list()
        self.status_label.configure(text="已清空列表。")

    def _refresh_list(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for index, path in enumerate(self.images):
            tags = ("odd",) if index % 2 == 1 else ()
            self.tree.insert("", "end", iid=f"row{index}", values=(path,), tags=tags)
        self.count_label.configure(
            text=f"共 {len(self.images)} 张图片" if self.images else "未添加图片"
        )

    def choose_output(self) -> None:
        folder = filedialog.askdirectory(title="选择输出目录")
        if folder:
            self.output_var.set(folder)

    def start(self) -> None:
        if self._worker is not None and self._worker.is_alive():
            return
        if not self.images:
            messagebox.showinfo("提示", "请先添加图片。", parent=self)
            return
        output = self.output_var.get().strip()
        if not output:
            messagebox.showwarning("提示", "请设置输出目录。", parent=self)
            return
        try:
            max_edge = int(self.max_edge_var.get().strip() or "0")
            quality = int(self.quality_var.get().strip() or "85")
        except ValueError:
            messagebox.showwarning("提示", "最长边和质量必须是数字。", parent=self)
            return
        if max_edge < 0:
            max_edge = 0
        quality = max(1, min(quality, 100))
        fmt = FORMAT_LABELS.get(self.format_var.get(), "keep")
        watermark = self.watermark_var.get()
        self.start_button.configure(state="disabled")
        self.progress.configure(maximum=len(self.images), value=0)
        self._last_output = Path(output)
        self._worker = threading.Thread(
            target=self._worker_run,
            args=(list(self.images), output, max_edge, quality, fmt, watermark),
            daemon=True,
        )
        self._worker.start()
        if not self._polling:
            self._polling = True
            self.after(120, self._poll)

    def _worker_run(
        self,
        images: list[str],
        output: str,
        max_edge: int,
        quality: int,
        fmt: str,
        watermark: str,
    ) -> None:
        ok_count = 0
        errors: list[str] = []
        total = len(images)
        for index, src in enumerate(images, start=1):
            self._queue.put(("progress", index, total, Path(src).name))
            try:
                process_image(
                    src,
                    output,
                    max_edge=max_edge or None,
                    quality=quality,
                    fmt=fmt,
                    watermark=watermark,
                )
                ok_count += 1
            except ImageToolError as exc:
                errors.append(f"{Path(src).name}: {exc}")
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{Path(src).name}: {type(exc).__name__}: {exc}")
        self._queue.put(("done", ok_count, errors))

    def _poll(self) -> None:
        try:
            while True:
                item = self._queue.get_nowait()
                if item[0] == "progress":
                    _, index, total, name = item
                    self.progress.configure(maximum=total, value=index)
                    self.status_label.configure(text=f"处理中 {index}/{total} · {name}")
                elif item[0] == "done":
                    _, ok_count, errors = item
                    self.start_button.configure(state="normal")
                    self._polling = False
                    if errors:
                        detail = "\n".join(errors[:5])
                        messagebox.showwarning(
                            "部分图片处理失败",
                            f"成功 {ok_count} 张，失败 {len(errors)} 张：\n{detail}",
                            parent=self,
                        )
                    else:
                        messagebox.showinfo("完成", f"已处理 {ok_count} 张图片。", parent=self)
                    self.status_label.configure(
                        text=f"完成：成功 {ok_count} 张，失败 {len(errors)} 张。"
                    )
                    return
        except queue.Empty:
            pass
        if self._polling:
            self.after(120, self._poll)

    def open_output(self) -> None:
        target = self._last_output or (
            Path(self.output_var.get().strip()) if self.output_var.get().strip() else None
        )
        if target is None:
            messagebox.showinfo("提示", "还没有输出目录。", parent=self)
            return
        target.mkdir(parents=True, exist_ok=True)
        if sys.platform == "darwin":
            subprocess.Popen(["open", str(target)])
        elif sys.platform == "win32":
            os.startfile(str(target))  # type: ignore[attr-defined]
        else:
            subprocess.Popen(["xdg-open", str(target)])
