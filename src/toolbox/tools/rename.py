from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from ..theme import (
    BG,
    BORDER,
    DANGER,
    INK,
    MUTED,
    SUCCESS,
    ui_font,
)
from .base import ToolPage
from .rename_core import RenameOptions, RenamePlan, apply_renames, plan_renames, undo_renames


class RenamePage(ToolPage):
    name = "批量重命名"
    description = "查找替换、加前后缀、日期、序号，实时预览新文件名，支持撤销。"

    def build(self) -> None:
        self.folder: Path | None = None
        self.names: list[str] = []
        self.plans: list[RenamePlan] = []
        self._undo_mapping: list[tuple[str, str]] = []
        self._preview_job: str | None = None

        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", pady=(0, 10))
        ttk.Button(
            top, text="选择文件夹", style="Primary.TButton", command=self.choose_folder
        ).pack(side="left")
        self.folder_label = tk.Label(
            top, text="尚未选择文件夹", font=ui_font(10), bg=BG, fg=INK, anchor="w"
        )
        self.folder_label.pack(side="left", padx=(12, 0))
        ttk.Button(top, text="撤销上次", style="Secondary.TButton", command=self.undo).pack(
            side="right"
        )

        options = tk.Frame(
            self, bg="#fffdf8", highlightbackground=BORDER, highlightthickness=1, padx=14, pady=12
        )
        options.pack(fill="x", pady=(0, 10))
        self.find_var = tk.StringVar()
        self.replace_var = tk.StringVar()
        self.prefix_var = tk.StringVar()
        self.suffix_var = tk.StringVar()
        self.index_var = tk.BooleanVar(value=False)
        self.start_var = tk.StringVar(value="1")
        self.padding_var = tk.StringVar(value="3")
        self.date_var = tk.BooleanVar(value=False)
        self.case_var = tk.StringVar(value="保持")

        row1 = tk.Frame(options, bg="#fffdf8")
        row1.pack(fill="x", pady=3)
        tk.Label(row1, text="查找", font=ui_font(10), bg="#fffdf8", fg=INK).pack(side="left")
        ttk.Entry(row1, textvariable=self.find_var, width=18).pack(side="left", padx=(6, 14))
        tk.Label(row1, text="替换为", font=ui_font(10), bg="#fffdf8", fg=INK).pack(side="left")
        ttk.Entry(row1, textvariable=self.replace_var, width=18).pack(side="left", padx=(6, 14))
        tk.Label(row1, text="大小写", font=ui_font(10), bg="#fffdf8", fg=INK).pack(side="left")
        case_box = ttk.Combobox(
            row1,
            textvariable=self.case_var,
            values=["保持", "小写", "大写"],
            state="readonly",
            width=7,
        )
        case_box.pack(side="left", padx=(6, 0))

        row2 = tk.Frame(options, bg="#fffdf8")
        row2.pack(fill="x", pady=3)
        tk.Label(row2, text="前缀", font=ui_font(10), bg="#fffdf8", fg=INK).pack(side="left")
        ttk.Entry(row2, textvariable=self.prefix_var, width=18).pack(side="left", padx=(6, 14))
        tk.Label(row2, text="后缀", font=ui_font(10), bg="#fffdf8", fg=INK).pack(side="left")
        ttk.Entry(row2, textvariable=self.suffix_var, width=18).pack(side="left", padx=(6, 14))
        ttk.Checkbutton(
            row2,
            text="日期前缀",
            variable=self.date_var,
            style="Card.TCheckbutton",
        ).pack(side="left")

        row3 = tk.Frame(options, bg="#fffdf8")
        row3.pack(fill="x", pady=3)
        ttk.Checkbutton(
            row3,
            text="追加序号",
            variable=self.index_var,
            style="Card.TCheckbutton",
        ).pack(side="left")
        tk.Label(row3, text="起始", font=ui_font(10), bg="#fffdf8", fg=INK).pack(
            side="left", padx=(10, 4)
        )
        ttk.Entry(row3, textvariable=self.start_var, width=6).pack(side="left")
        tk.Label(row3, text="位数", font=ui_font(10), bg="#fffdf8", fg=INK).pack(
            side="left", padx=(10, 4)
        )
        ttk.Entry(row3, textvariable=self.padding_var, width=6).pack(side="left")
        tk.Label(row3, text="例如：照片_001.jpg", font=ui_font(9), bg="#fffdf8", fg=MUTED).pack(
            side="left", padx=(12, 0)
        )

        for variable in (
            self.find_var,
            self.replace_var,
            self.prefix_var,
            self.suffix_var,
            self.start_var,
            self.padding_var,
        ):
            variable.trace_add("write", lambda *_args: self._schedule_preview())
        self.index_var.trace_add("write", lambda *_args: self._schedule_preview())
        self.date_var.trace_add("write", lambda *_args: self._schedule_preview())
        self.case_var.trace_add("write", lambda *_args: self._schedule_preview())

        tree_card = tk.Frame(self, bg="#ffffff", highlightbackground=BORDER, highlightthickness=1)
        tree_card.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            tree_card, columns=("old", "new", "status"), show="headings", selectmode="browse"
        )
        self.tree.heading("old", text="原文件名")
        self.tree.heading("new", text="新文件名")
        self.tree.heading("status", text="状态")
        self.tree.column("old", width=320, anchor="w")
        self.tree.column("new", width=320, anchor="w")
        self.tree.column("status", width=130, anchor="center", stretch=False)
        self.tree.tag_configure("ok", foreground=SUCCESS)
        self.tree.tag_configure("same", foreground=MUTED)
        self.tree.tag_configure("error", foreground=DANGER, font=ui_font(10, True))
        self.tree.tag_configure("odd", background="#fbf8f1")
        scroll = ttk.Scrollbar(tree_card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", pady=(10, 0))
        ttk.Button(bottom, text="执行重命名", style="Primary.TButton", command=self.execute).pack(
            side="left"
        )
        self.status_label = tk.Label(
            bottom, text="选择文件夹后预览重命名结果。", font=ui_font(9), bg=BG, fg=MUTED
        )
        self.status_label.pack(side="left", padx=(12, 0))

    def choose_folder(self) -> None:
        selected = filedialog.askdirectory(title="选择要重命名的文件夹")
        if not selected:
            return
        self.folder = Path(selected)
        self._undo_mapping = []
        self.reload_files()

    def reload_files(self) -> None:
        if self.folder is None:
            return
        try:
            self.names = sorted(
                child.name
                for child in self.folder.iterdir()
                if child.is_file() and not child.name.startswith(".qrename_tmp_")
            )
        except OSError as exc:
            messagebox.showerror("读取失败", str(exc), parent=self)
            self.names = []
        self.folder_label.configure(text=str(self.folder))
        self._refresh_preview()

    def _rename_options(self) -> RenameOptions:
        try:
            start = int(self.start_var.get().strip() or "1")
        except ValueError:
            start = 1
        try:
            padding = int(self.padding_var.get().strip() or "3")
        except ValueError:
            padding = 3
        case_map = {"保持": "keep", "小写": "lower", "大写": "upper"}
        return RenameOptions(
            find=self.find_var.get(),
            replace=self.replace_var.get(),
            prefix=self.prefix_var.get(),
            suffix=self.suffix_var.get(),
            add_index=bool(self.index_var.get()),
            start=start,
            padding=max(1, min(padding, 10)),
            add_date=bool(self.date_var.get()),
            case=case_map.get(self.case_var.get(), "keep"),
        )

    def _schedule_preview(self) -> None:
        if self._preview_job is not None:
            self.after_cancel(self._preview_job)
        self._preview_job = self.after(150, self._refresh_preview)

    def _refresh_preview(self) -> None:
        self._preview_job = None
        if self.folder is None:
            return
        options = self._rename_options()
        self.plans = plan_renames(self.names, options)
        self.tree.delete(*self.tree.get_children())
        labels = {
            "ok": "将重命名",
            "same": "无变化",
            "duplicate": "名称重复",
            "invalid": "无效",
        }
        for index, plan in enumerate(self.plans):
            tag = "ok" if plan.status == "ok" else ("same" if plan.status == "same" else "error")
            tags = (tag, "odd") if index % 2 == 1 else (tag,)
            self.tree.insert(
                "",
                "end",
                iid=f"row{index}",
                values=(plan.old, plan.new, plan.message or labels[plan.status]),
                tags=tags,
            )
        change_count = sum(1 for plan in self.plans if plan.status == "ok")
        error_count = sum(1 for plan in self.plans if plan.status in {"duplicate", "invalid"})
        message = f"共 {len(self.plans)} 个文件，可重命名 {change_count} 个"
        if error_count:
            message += f"，存在 {error_count} 个冲突"
        self.status_label.configure(text=message)

    def execute(self) -> None:
        if self.folder is None:
            messagebox.showinfo("提示", "请先选择文件夹。", parent=self)
            return
        self._refresh_preview()
        errors = [plan for plan in self.plans if plan.status in {"duplicate", "invalid"}]
        if errors:
            messagebox.showwarning(
                "存在冲突",
                f"有 {len(errors)} 个文件存在名称冲突或名称无效，请先调整规则。",
                parent=self,
            )
            return
        actionable = [plan for plan in self.plans if plan.status == "ok"]
        if not actionable:
            messagebox.showinfo("提示", "没有需要重命名的文件。", parent=self)
            return
        try:
            done = apply_renames(self.folder, self.plans)
        except (OSError, ValueError) as exc:
            messagebox.showerror("重命名失败", str(exc), parent=self)
            self.reload_files()
            return
        self._undo_mapping = done
        self.reload_files()
        self.status_label.configure(
            text=f"已完成 {len(done)} 个文件的重命名，可点击“撤销上次”恢复。"
        )
        messagebox.showinfo("完成", f"已重命名 {len(done)} 个文件。", parent=self)

    def undo(self) -> None:
        if self.folder is None or not self._undo_mapping:
            messagebox.showinfo("提示", "没有可撤销的重命名记录。", parent=self)
            return
        try:
            undo_renames(self.folder, self._undo_mapping)
        except (OSError, ValueError) as exc:
            messagebox.showerror("撤销失败", str(exc), parent=self)
            return
        self._undo_mapping = []
        self.reload_files()
        messagebox.showinfo("已撤销", "已恢复到重命名前的文件名。", parent=self)
