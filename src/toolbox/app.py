from __future__ import annotations

import argparse
import tkinter as tk

from .paths import APP_NAME, APP_VERSION, assets_dir
from .theme import (
    BG,
    GOLD,
    SIDEBAR,
    SIDEBAR_ACTIVE,
    SIDEBAR_HOVER,
    SIDEBAR_TEXT,
    apply_style,
    ui_font,
)
from .tools.bigfiles import BigFilesPage
from .tools.clipboard import ClipboardPage
from .tools.devtools import DevToolsPage
from .tools.image_tools import ImageToolsPage
from .tools.rename import RenamePage

PAGE_CLASSES = [ClipboardPage, RenamePage, BigFilesPage, ImageToolsPage, DevToolsPage]


class ToolBoxApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(APP_NAME)
        self.root.configure(bg=BG)
        self.root.geometry("1140x780")
        self.root.minsize(1000, 700)
        apply_style(root)
        self._load_icon()
        self.pages: dict[int, object] = {}
        self.current_index = -1
        self.nav_labels: list[tk.Label] = []
        self._build_sidebar()
        self._build_main()
        self.select(0)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _load_icon(self) -> None:
        icon = assets_dir() / "logo_64.png"
        self._icon = None
        if icon.is_file():
            try:
                self._icon = tk.PhotoImage(file=str(icon))
                self.root.iconphoto(True, self._icon)
            except tk.TclError:
                self._icon = None

    def _build_sidebar(self) -> None:
        sidebar = tk.Frame(self.root, bg=SIDEBAR, width=212)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Frame(sidebar, bg=SIDEBAR)
        brand.pack(fill="x", padx=16, pady=(18, 22))
        logo_path = assets_dir() / "logo_64.png"
        if logo_path.is_file():
            try:
                self._logo = tk.PhotoImage(file=str(logo_path))
                tk.Label(brand, image=self._logo, bg=SIDEBAR).pack(side="left", padx=(0, 10))
            except tk.TclError:
                pass
        titles = tk.Frame(brand, bg=SIDEBAR)
        titles.pack(side="left")
        tk.Label(titles, text=APP_NAME, font=ui_font(15, True), bg=SIDEBAR, fg="#ffffff").pack(
            anchor="w"
        )
        tk.Label(titles, text="桌面效率合集", font=ui_font(9), bg=SIDEBAR, fg="#94a3b8").pack(
            anchor="w"
        )

        for index, page_class in enumerate(PAGE_CLASSES):
            label = tk.Label(
                sidebar,
                text=page_class.name,
                anchor="w",
                font=ui_font(11),
                bg=SIDEBAR,
                fg=SIDEBAR_TEXT,
                cursor="hand2",
                padx=22,
                pady=11,
            )
            label.pack(fill="x", padx=8, pady=2)
            label.bind("<Button-1>", lambda _e, i=index: self.select(i))
            label.bind("<Enter>", lambda _e, b=label, i=index: self._hover_nav(b, i, True))
            label.bind("<Leave>", lambda _e, b=label, i=index: self._hover_nav(b, i, False))
            self.nav_labels.append(label)

        footer = tk.Frame(sidebar, bg=SIDEBAR)
        footer.pack(side="bottom", fill="x", padx=18, pady=16)
        tk.Label(
            footer,
            text=f"v{APP_VERSION}\n本地离线运行 · 数据不上传",
            font=ui_font(9),
            bg=SIDEBAR,
            fg="#64748b",
            justify="left",
            anchor="w",
        ).pack(anchor="w")

    def _hover_nav(self, widget: tk.Label, index: int, entering: bool) -> None:
        if index == self.current_index:
            return
        widget.configure(
            bg=SIDEBAR_HOVER if entering else SIDEBAR, fg="#ffffff" if entering else SIDEBAR_TEXT
        )

    def _build_main(self) -> None:
        main = tk.Frame(self.root, bg=BG)
        main.pack(side="left", fill="both", expand=True)
        header = tk.Frame(main, bg=BG)
        header.pack(fill="x", padx=24, pady=(20, 6))
        self.title_label = tk.Label(
            header, text="", font=ui_font(19, True), bg=BG, fg="#1f2937", anchor="w"
        )
        self.title_label.pack(anchor="w")
        self.subtitle_label = tk.Label(
            header, text="", font=ui_font(10), bg=BG, fg="#6b7280", anchor="w"
        )
        self.subtitle_label.pack(anchor="w", pady=(2, 0))
        separator = tk.Frame(main, bg="#ddd5c6", height=1)
        separator.pack(fill="x", padx=24, pady=(10, 0))
        self.content = tk.Frame(main, bg=BG)
        self.content.pack(fill="both", expand=True, padx=24, pady=(14, 18))

    def _get_page(self, index: int):
        page = self.pages.get(index)
        if page is None:
            page = PAGE_CLASSES[index](self.content, self)
            page.pack(fill="both", expand=True)
            page.pack_forget()
            self.pages[index] = page
        return page

    def select(self, index: int) -> None:
        if index == self.current_index:
            return
        if 0 <= self.current_index < len(PAGE_CLASSES):
            old_page = self.pages.get(self.current_index)
            if old_page is not None:
                old_page.on_hide()
                old_page.pack_forget()
        self.current_index = index
        page = self._get_page(index)
        page.pack(fill="both", expand=True)
        page.on_show()
        page_class = PAGE_CLASSES[index]
        self.title_label.configure(text=page_class.name)
        self.subtitle_label.configure(text=getattr(page_class, "description", ""))
        for i, label in enumerate(self.nav_labels):
            if i == index:
                label.configure(bg=SIDEBAR_ACTIVE, fg=GOLD, font=ui_font(11, True))
            else:
                label.configure(bg=SIDEBAR, fg=SIDEBAR_TEXT, font=ui_font(11))

    def close(self) -> None:
        for page in self.pages.values():
            try:
                page.on_close()
            except Exception:  # noqa: BLE001 - 关闭时忽略单个页面错误
                pass
        self.root.destroy()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=APP_NAME)
    parser.add_argument("--version", action="store_true", help="显示版本")
    parser.add_argument("--check", action="store_true", help="检查运行环境")
    parser.add_argument("--self-test", action="store_true", help="运行内置离线自检")
    args = parser.parse_args(argv)
    if args.version:
        print(f"{APP_NAME} {APP_VERSION}")
        return 0
    if args.check:
        from .paths import app_data_dir

        print(f"版本：{APP_NAME} {APP_VERSION}")
        print(f"数据目录：{app_data_dir()}")
        print(f"资源目录：{assets_dir()}")
        try:
            import tkinter  # noqa: F401

            from PIL import Image  # noqa: F401

            print("tkinter：可用")
            print("Pillow：可用")
        except Exception as exc:  # noqa: BLE001
            print(f"依赖缺失：{exc}")
            return 1
        return 0
    if args.self_test:
        return _self_test()
    root = tk.Tk()
    ToolBoxApp(root)
    root.mainloop()
    return 0


def _self_test() -> int:
    import tempfile
    from pathlib import Path

    from PIL import Image

    from .tools import devtools_core
    from .tools.clipboard_store import ClipboardStore
    from .tools.file_scan import scan_large_files
    from .tools.image_core import process_image
    from .tools.rename_core import (
        RenameOptions,
        apply_renames,
        plan_renames,
        undo_renames,
    )

    try:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            # 开发者工具
            assert devtools_core.base64_decode(devtools_core.base64_encode("小Q")) == "小Q"
            assert devtools_core.datetime_to_timestamp("1970-01-02 00:00:00")
            # 剪贴板存储
            store = ClipboardStore(root / "clip.json")
            assert store.add("hello", now=1)
            assert ClipboardStore(root / "clip.json").entries[0].text == "hello"
            # 批量重命名 + 撤销
            folder = root / "rename"
            folder.mkdir()
            for name in ("a.txt", "b.txt"):
                (folder / name).write_text(name, encoding="utf-8")
            plans = plan_renames(["a.txt", "b.txt"], RenameOptions(prefix="p_"))
            done = apply_renames(folder, plans)
            assert (folder / "p_a.txt").exists() and len(done) == 2
            undo_renames(folder, done)
            assert (folder / "a.txt").exists()
            # 图片批处理
            source = root / "img.png"
            Image.new("RGB", (200, 100), (20, 80, 200)).save(source)
            result = process_image(source, root / "out", max_edge=100, fmt="jpg", watermark="Q")
            assert result.exists()
            with Image.open(result) as image:
                assert image.size == (100, 50)
            # 大文件扫描
            (root / "big.bin").write_bytes(b"x" * 2048)
            found = scan_large_files(root, 1024)
            assert any(Path(item.path).name == "big.bin" for item in found)
        print("自检通过：剪贴板、重命名、大文件、图片处理、开发者工具均正常。")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"自检失败：{type(exc).__name__}: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
