from __future__ import annotations

import time
import tkinter as tk
from tkinter import ttk

from ..theme import ACCENT, BG, BORDER, CARD, DANGER, INK, MUTED, mono_font, ui_font
from . import devtools_core as core
from .base import ToolPage


class DevToolsPage(ToolPage):
    name = "开发者工具"
    description = "JSON、Base64、URL、哈希、时间戳、UUID/密码生成，常用小工具合集。"

    def build(self) -> None:
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)
        self.notebook = notebook
        notebook.add(self._build_json(), text="JSON")
        notebook.add(self._build_base64(), text="Base64")
        notebook.add(self._build_url(), text="URL 编码")
        notebook.add(self._build_hash(), text="哈希")
        notebook.add(self._build_timestamp(), text="时间戳")
        notebook.add(self._build_generator(), text="生成器")

    # ------------------------------------------------------------- widgets

    def _text(self, parent, height: int = 8) -> tk.Text:
        frame = tk.Frame(parent, bg=BORDER, highlightthickness=1, highlightbackground=BORDER)
        text = tk.Text(
            frame,
            height=height,
            wrap="word",
            font=mono_font(10),
            bg="#ffffff",
            fg=INK,
            relief="flat",
            padx=8,
            pady=6,
            insertbackground=INK,
        )
        scroll = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        text._frame = frame  # type: ignore[attr-defined]
        return text

    def _textarea(self, parent, height: int = 8) -> tuple[tk.Frame, tk.Text]:
        text = self._text(parent, height)
        return text._frame, text  # type: ignore[attr-defined]

    def _tab(self, title: str) -> tuple[ttk.Frame, tk.Label]:
        tab = ttk.Frame(self.notebook, padding=14)
        status = tk.Label(tab, text="", font=ui_font(9), bg=BG, fg=MUTED, anchor="w")
        status.pack(side="bottom", fill="x", pady=(8, 0))
        return tab, status

    def _set_status(self, label: tk.Label, message: str, *, error: bool = False) -> None:
        label.configure(text=message, fg=DANGER if error else MUTED)

    def _copy_button(self, parent, getter) -> ttk.Button:
        def copy() -> None:
            value = getter()
            if value:
                self.clipboard_clear()
                self.clipboard_append(value)

        return ttk.Button(parent, text="复制结果", style="Secondary.TButton", command=copy)

    # --------------------------------------------------------------- tabs

    def _build_json(self) -> ttk.Frame:
        tab, status = self._tab("JSON")
        tk.Label(tab, text="输入 JSON", font=ui_font(10, True), bg=BG, fg=INK).pack(anchor="w")
        input_frame, self.json_input = self._textarea(tab, 7)
        input_frame.pack(fill="both", expand=True, pady=(4, 8))

        def run(compress: bool) -> None:
            try:
                result = core.format_json(
                    self.json_input.get("1.0", "end"),
                    indent=2,
                    compress=compress,
                )
            except core.TextToolError as exc:
                self._set_status(status, str(exc), error=True)
                return
            self.json_output.configure(state="normal")
            self.json_output.delete("1.0", "end")
            self.json_output.insert("1.0", result)
            self.json_output.configure(state="disabled")
            self._set_status(status, "格式化成功。" if not compress else "压缩成功。")

        def validate() -> None:
            try:
                core.format_json(self.json_input.get("1.0", "end"), compress=True)
            except core.TextToolError as exc:
                self._set_status(status, str(exc), error=True)
                return
            self._set_status(status, "JSON 合法。")

        buttons = tk.Frame(tab, bg=BG)
        buttons.pack(fill="x", pady=(0, 8))
        ttk.Button(
            buttons, text="格式化", style="Primary.TButton", command=lambda: run(False)
        ).pack(side="left")
        ttk.Button(buttons, text="压缩", style="Secondary.TButton", command=lambda: run(True)).pack(
            side="left", padx=(8, 0)
        )
        ttk.Button(buttons, text="校验", style="Secondary.TButton", command=validate).pack(
            side="left", padx=(8, 0)
        )
        self._copy_button(
            buttons,
            lambda: (
                self.json_output.get("1.0", "end").strip()
                if self.json_output.get("1.0", "end").strip() != "格式化结果会显示在这里。"
                else ""
            ),
        ).pack(side="right")

        tk.Label(tab, text="输出", font=ui_font(10, True), bg=BG, fg=INK).pack(anchor="w")
        out_frame, self.json_output = self._textarea(tab, 9)
        out_frame.pack(fill="both", expand=True, pady=(4, 0))
        self.json_output.insert("1.0", "格式化结果会显示在这里。")
        self.json_output.configure(state="disabled")
        return tab

    def _build_base64(self) -> ttk.Frame:
        tab, status = self._tab("Base64")
        input_frame, self.input = self._textarea(tab, 8)
        tk.Label(tab, text="输入文本 / Base64", font=ui_font(10, True), bg=BG, fg=INK).pack(
            anchor="w"
        )
        input_frame.pack(fill="both", expand=True, pady=(4, 8))

        output_frame, self.output = self._textarea(tab, 8)
        tk.Label(tab, text="输出", font=ui_font(10, True), bg=BG, fg=INK).pack(anchor="w")
        output_frame.pack(fill="both", expand=True, pady=(4, 8))

        def run(mode: str) -> None:
            raw = self.input.get("1.0", "end").rstrip("\n")
            try:
                result = core.base64_encode(raw) if mode == "encode" else core.base64_decode(raw)
            except core.TextToolError as exc:
                self._set_status(status, str(exc), error=True)
                return
            self.output.delete("1.0", "end")
            self.output.insert("1.0", result)
            self._set_status(status)

        buttons = tk.Frame(tab, bg=BG)
        buttons.pack(fill="x")
        ttk.Button(
            buttons, text="Base64 编码", style="Primary.TButton", command=lambda: run("encode")
        ).pack(side="left")
        ttk.Button(
            buttons, text="Base64 解码", style="Secondary.TButton", command=lambda: run("decode")
        ).pack(side="left", padx=(8, 0))
        self._copy_button(buttons, lambda: self.output.get("1.0", "end").strip()).pack(side="right")
        return tab

    def _build_url(self) -> ttk.Frame:
        tab, status = self._tab("URL")
        input_frame, self.input = self._textarea(tab, 8)
        tk.Label(tab, text="输入文本 / URL", font=ui_font(10, True), bg=BG, fg=INK).pack(anchor="w")
        input_frame.pack(fill="both", expand=True, pady=(4, 8))
        output_frame, self.output = self._textarea(tab, 8)
        tk.Label(tab, text="输出", font=ui_font(10, True), bg=BG, fg=INK).pack(anchor="w")
        output_frame.pack(fill="both", expand=True, pady=(4, 8))

        def run(mode: str) -> None:
            raw = self.input.get("1.0", "end").rstrip("\n")
            try:
                if mode == "encode":
                    result = core.url_encode(raw)
                else:
                    result = core.url_decode(raw)
            except core.TextToolError as exc:
                self._set_status(status, str(exc), error=True)
                return
            self.output.delete("1.0", "end")
            self.output.insert("1.0", result)
            self._set_status(status)

        buttons = tk.Frame(tab, bg=BG)
        buttons.pack(fill="x")
        ttk.Button(
            buttons, text="URL 编码", style="Primary.TButton", command=lambda: run("encode")
        ).pack(side="left")
        ttk.Button(
            buttons, text="URL 解码", style="Secondary.TButton", command=lambda: run("decode")
        ).pack(side="left", padx=(8, 0))
        self._copy_button(buttons, lambda: self.output.get("1.0", "end").strip()).pack(side="right")
        return tab

    def _build_hash(self) -> ttk.Frame:
        tab, status = self._tab("哈希")
        input_frame, self.hash_input = self._textarea(tab, 7)
        tk.Label(tab, text="输入文本", font=ui_font(10, True), bg=BG, fg=INK).pack(anchor="w")
        input_frame.pack(fill="both", expand=True, pady=(4, 8))

        result_frame = tk.Frame(
            tab, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=12, pady=10
        )
        result_frame.pack(fill="x", pady=(0, 8))
        self.hash_labels: dict[str, tk.Label] = {}
        for name in ("MD5", "SHA-1", "SHA-256"):
            row = tk.Frame(result_frame, bg=CARD)
            row.pack(fill="x", pady=3)
            tk.Label(
                row, text=name, width=8, anchor="w", font=ui_font(10, True), bg=CARD, fg=INK
            ).pack(side="left")
            value = tk.Label(row, text="—", anchor="w", font=mono_font(10), bg=CARD, fg=INK)
            value.pack(side="left", fill="x", expand=True)
            self.hash_labels[name] = value

        def compute() -> None:
            raw = self.hash_input.get("1.0", "end").rstrip("\n")
            if not raw:
                self._set_status(status, "请输入文本。", error=True)
                return
            values = core.hash_text(raw)
            for name, value in values.items():
                self.hash_labels[name].configure(text=value)
            self._set_status(status, "已根据 UTF-8 编码计算哈希。")

        buttons = tk.Frame(tab, bg=BG)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="计算哈希", style="Primary.TButton", command=compute).pack(
            side="left"
        )
        self._copy_button(
            buttons,
            lambda: "\n".join(
                f"{name}: {label.cget('text')}"
                for name, label in self.hash_labels.items()
                if label.cget("text") != "—"
            ),
        ).pack(side="right")
        return tab

    def _build_timestamp(self) -> ttk.Frame:
        tab, status = self._tab("时间戳")
        card = tk.Frame(
            tab, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=14, pady=12
        )
        card.pack(fill="x")

        tk.Label(card, text="Unix 时间戳 → 本地时间", font=ui_font(10, True), bg=CARD, fg=INK).pack(
            anchor="w"
        )
        row1 = tk.Frame(card, bg=CARD)
        row1.pack(fill="x", pady=(4, 12))
        ts_var = tk.StringVar()
        date_result = tk.StringVar(value="—")
        ttk.Entry(row1, textvariable=ts_var, width=18).pack(side="left")
        ttk.Button(
            row1,
            text="转为日期",
            style="Primary.TButton",
            command=lambda: self._convert_ts(ts_var.get(), date_result, status),
        ).pack(side="left", padx=(8, 0))
        ttk.Button(
            row1,
            text="当前时间戳",
            style="Secondary.TButton",
            command=lambda: ts_var.set(str(int(time.time()))),
        ).pack(side="left", padx=(8, 0))
        tk.Label(row1, textvariable=date_result, font=mono_font(11), bg=CARD, fg=ACCENT).pack(
            side="left", padx=(12, 0)
        )

        tk.Label(card, text="日期时间 → Unix 时间戳", font=ui_font(10, True), bg=CARD, fg=INK).pack(
            anchor="w"
        )
        row2 = tk.Frame(card, bg=CARD)
        row2.pack(fill="x", pady=(4, 12))
        dt_var = tk.StringVar()
        ts_result = tk.StringVar(value="—")
        ttk.Entry(row2, textvariable=dt_var, width=24).pack(side="left")
        tk.Label(row2, text="例如 2026-12-18 10:30:00", font=ui_font(9), bg=CARD, fg=MUTED).pack(
            side="left", padx=(6, 0)
        )
        ttk.Button(
            row2,
            text="转为时间戳",
            style="Secondary.TButton",
            command=lambda: self._convert_dt(dt_var.get(), ts_result, status),
        ).pack(side="left", padx=(8, 0))
        tk.Label(row2, textvariable=ts_result, font=mono_font(11), bg=CARD, fg=ACCENT).pack(
            side="left", padx=(12, 0)
        )

        tk.Label(
            tab,
            text="提示：时间戳支持秒和毫秒（自动识别），转换结果使用本机时区。",
            font=ui_font(9),
            bg=BG,
            fg=MUTED,
        ).pack(anchor="w", pady=(10, 0))
        return tab

    def _convert_ts(self, value: str, result: tk.StringVar, status: tk.Label) -> None:
        try:
            result.set(core.timestamp_to_datetime(value))
            self._set_status(status, "")
        except core.TextToolError as exc:
            result.set("—")
            self._set_status(status, str(exc), error=True)

    def _convert_dt(self, value: str, result: tk.StringVar, status: tk.Label) -> None:
        try:
            result.set(core.datetime_to_timestamp(value))
            self._set_status(status, "")
        except core.TextToolError as exc:
            result.set("—")
            self._set_status(status, str(exc), error=True)

    def _build_generator(self) -> ttk.Frame:
        tab, status = self._tab("生成器")
        uuid_card = tk.Frame(
            tab, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=14, pady=12
        )
        uuid_card.pack(fill="x", pady=(0, 12))
        tk.Label(uuid_card, text="UUID", font=ui_font(10, True), bg=CARD, fg=INK).pack(anchor="w")
        uuid_row = tk.Frame(uuid_card, bg=CARD)
        uuid_row.pack(fill="x", pady=(6, 0))
        uuid_count = tk.StringVar(value="1")
        ttk.Label(uuid_row, text="数量").pack(side="left")
        ttk.Entry(uuid_row, textvariable=uuid_count, width=5).pack(side="left", padx=(6, 8))
        uuid_output = tk.Text(
            uuid_row,
            height=3,
            font=mono_font(10),
            bg="#ffffff",
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        uuid_output.pack(side="left", fill="x", expand=True, padx=(4, 8))

        def make_uuids() -> None:
            try:
                count = int(uuid_count.get().strip() or "1")
            except ValueError:
                self._set_status(status, "数量必须是数字。", error=True)
                return
            text = core.generate_uuids(count)
            uuid_output.delete("1.0", "end")
            uuid_output.insert("1.0", text)
            self._set_status(status, f"已生成 {count} 个 UUID。")

        ttk.Button(uuid_row, text="生成", style="Primary.TButton", command=make_uuids).pack(
            side="left"
        )

        pwd_card = tk.Frame(
            tab, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=14, pady=12
        )
        pwd_card.pack(fill="x")
        tk.Label(pwd_card, text="随机密码", font=ui_font(10, True), bg=CARD, fg=INK).pack(
            anchor="w"
        )
        pwd_options = tk.Frame(pwd_card, bg=CARD)
        pwd_options.pack(fill="x", pady=(6, 6))
        length_var = tk.StringVar(value="16")
        ttk.Label(pwd_options, text="长度").pack(side="left")
        ttk.Entry(pwd_options, textvariable=length_var, width=5).pack(side="left", padx=(6, 12))
        lower_var = tk.BooleanVar(value=True)
        upper_var = tk.BooleanVar(value=True)
        digit_var = tk.BooleanVar(value=True)
        symbol_var = tk.BooleanVar(value=True)
        for text, variable in (
            ("小写字母", lower_var),
            ("大写字母", upper_var),
            ("数字", digit_var),
            ("符号", symbol_var),
        ):
            ttk.Checkbutton(
                pwd_options, text=text, variable=variable, style="Card.TCheckbutton"
            ).pack(side="left", padx=(0, 8))

        pwd_row = tk.Frame(pwd_card, bg=CARD)
        pwd_row.pack(fill="x")
        pwd_var = tk.StringVar(value="点击生成")
        pwd_entry = ttk.Entry(
            pwd_row, textvariable=pwd_var, width=40, font=mono_font(11), state="readonly"
        )
        pwd_entry.pack(side="left")

        def make_password() -> None:
            try:
                length = int(length_var.get().strip() or "16")
                pwd_var.set(
                    core.generate_password(
                        length,
                        use_lower=lower_var.get(),
                        use_upper=upper_var.get(),
                        use_digits=digit_var.get(),
                        use_symbols=symbol_var.get(),
                    )
                )
                self._set_status(status, "密码已生成。")
            except (ValueError, core.TextToolError) as exc:
                self._set_status(status, str(exc), error=True)

        ttk.Button(pwd_row, text="生成密码", style="Primary.TButton", command=make_password).pack(
            side="left", padx=(8, 0)
        )
        ttk.Button(
            pwd_row,
            text="复制密码",
            style="Secondary.TButton",
            command=lambda: (self.clipboard_clear(), self.clipboard_append(pwd_var.get())),
        ).pack(side="left", padx=(8, 0))
        return tab
