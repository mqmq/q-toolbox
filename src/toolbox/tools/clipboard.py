from __future__ import annotations

import time
import tkinter as tk
from tkinter import messagebox, ttk

from ..paths import clipboard_path
from ..theme import BORDER, MUTED, ui_font
from .base import ToolPage
from .clipboard_store import ClipboardStore

POLL_MS = 500


class ClipboardPage(ToolPage):
    name = "剪贴板历史"
    description = "自动记录复制过的文本，支持搜索、置顶、一键复制，数据只保存在本机。"

    def build(self) -> None:
        self.store = ClipboardStore(clipboard_path())
        self._last_seen = ""
        self._poll_job: str | None = None
        self._row_map: list[int] = []
        self._visible: list[tuple[int, object]] = []

        toolbar = tk.Frame(self, bg="#f3f0e8")
        toolbar.pack(fill="x", pady=(0, 10))
        tk.Label(toolbar, text="搜索", font=ui_font(10), bg="#f3f0e8", fg="#1f2937").pack(
            side="left"
        )
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(toolbar, textvariable=self.search_var, width=32)
        search_entry.pack(side="left", padx=(6, 12))
        self.search_var.trace_add("write", lambda *_args: self._refresh())
        ttk.Button(
            toolbar,
            text="复制选中",
            style="Primary.TButton",
            command=self.copy_selected,
        ).pack(side="left")
        ttk.Button(
            toolbar, text="置顶 / 取消", style="Secondary.TButton", command=self.toggle_pin
        ).pack(side="left", padx=(8, 0))
        ttk.Button(
            toolbar, text="删除", style="Secondary.TButton", command=self.delete_selected
        ).pack(side="left", padx=(8, 0))
        ttk.Button(
            toolbar,
            text="清空未置顶",
            style="Secondary.TButton",
            command=self.clear_unpinned,
        ).pack(side="left", padx=(8, 0))

        card = tk.Frame(
            self,
            bg="#ffffff",
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        card.pack(fill="both", expand=True)
        columns = ("pin", "time", "text")
        self.tree = ttk.Treeview(card, columns=columns, show="headings", selectmode="browse")
        self.tree.heading("pin", text="置顶")
        self.tree.heading("time", text="时间")
        self.tree.heading("text", text="内容")
        self.tree.column("pin", width=56, anchor="center", stretch=False)
        self.tree.column("time", width=150, anchor="center", stretch=False)
        self.tree.column("text", width=700, anchor="w")
        self.tree.tag_configure("pinned", foreground="#b45309", font=ui_font(10, True))
        self.tree.tag_configure("odd", background="#fbf8f1")
        scroll = ttk.Scrollbar(card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda _event: self.copy_selected())
        self.empty_label = tk.Label(
            card,
            text="",
            font=ui_font(11),
            bg="#ffffff",
            fg="#9ca3af",
            justify="center",
        )

        self.status_label = tk.Label(
            self, text="", font=ui_font(9), bg="#f3f0e8", fg=MUTED, anchor="w"
        )
        self.status_label.pack(fill="x", pady=(8, 0))
        self._refresh()

    # ------------------------------------------------------------- polling

    def on_show(self) -> None:
        if self._poll_job is None:
            self._poll_job = self.after(POLL_MS, self._poll)

    def on_hide(self) -> None:
        if self._poll_job is not None:
            self.after_cancel(self._poll_job)
            self._poll_job = None

    def on_close(self) -> None:
        self.on_hide()
        self.store.save()

    def _poll(self) -> None:
        self._poll_job = None
        try:
            text = self.clipboard_get()
        except tk.TclError:
            text = ""
        if text and text != self._last_seen:
            self._last_seen = text
            if self.store.add(text):
                self._refresh()
        self._poll_job = self.after(POLL_MS, self._poll)

    # --------------------------------------------------------------- actions

    def _refresh(self) -> None:
        selected = self._selected_store_index()
        self.tree.delete(*self.tree.get_children())
        self._row_map = []
        self._visible = self.store.filtered(self.search_var.get())
        for row, (store_index, entry) in enumerate(self._visible):
            preview = entry.text.replace("\r", " ").replace("\n", " ⏎ ")
            if len(preview) > 160:
                preview = preview[:157] + "…"
            timestamp = time.strftime("%m-%d %H:%M:%S", time.localtime(entry.time))
            iid = f"row{row}"
            if entry.pinned:
                tags: tuple[str, ...] = ("pinned",)
            elif row % 2 == 1:
                tags = ("odd",)
            else:
                tags = ()
            self.tree.insert(
                "",
                "end",
                iid=iid,
                values=("★" if entry.pinned else "", timestamp, preview),
                tags=tags,
            )
            self._row_map.append(store_index)
        if selected is not None:
            for row, store_index in enumerate(self._row_map):
                if store_index == selected:
                    self.tree.selection_set(f"row{row}")
                    break
        if not self._visible:
            if self.search_var.get().strip():
                message = "没有匹配的记录"
            else:
                message = "暂无剪贴板记录\n复制一段文本后会自动出现在这里"
            self.empty_label.configure(text=message)
            self.empty_label.place(relx=0.5, rely=0.45, anchor="center")
        else:
            self.empty_label.place_forget()
        pinned = sum(1 for entry in self.store.entries if entry.pinned)
        self.status_label.configure(
            text=(
                f"共 {len(self.store.entries)} 条（置顶 {pinned} 条）· "
                "自动记录复制内容 · 双击可复制"
            )
        )

    def _selected_store_index(self) -> int | None:
        selection = self.tree.selection()
        if not selection:
            return None
        try:
            row = int(selection[0].replace("row", ""))
            return self._row_map[row]
        except (ValueError, IndexError):
            return None

    def copy_selected(self) -> None:
        index = self._selected_store_index()
        if index is None or index >= len(self.store.entries):
            messagebox.showinfo("提示", "请先选择一条记录。", parent=self)
            return
        text = self.store.entries[index].text
        self.clipboard_clear()
        self.clipboard_append(text)
        self._last_seen = text
        self.status_label.configure(text="已复制到剪贴板。")

    def toggle_pin(self) -> None:
        index = self._selected_store_index()
        if index is None:
            messagebox.showinfo("提示", "请先选择一条记录。", parent=self)
            return
        self.store.toggle_pin(index)
        self._refresh()

    def delete_selected(self) -> None:
        index = self._selected_store_index()
        if index is None:
            messagebox.showinfo("提示", "请先选择一条记录。", parent=self)
            return
        self.store.delete(index)
        self._refresh()

    def clear_unpinned(self) -> None:
        if not any(not entry.pinned for entry in self.store.entries):
            return
        if not messagebox.askyesno("清空", "确定清空所有未置顶的剪贴板记录吗？", parent=self):
            return
        self.store.clear_unpinned()
        self._refresh()
