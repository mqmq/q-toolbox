import tkinter as tk

import pytest


def test_app_pages_can_be_created(tmp_path, monkeypatch):
    monkeypatch.setenv("QTOOLBOX_DATA_DIR", str(tmp_path))
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("no display")
    root.withdraw()
    from toolbox.app import PAGE_CLASSES, ToolBoxApp

    app = ToolBoxApp(root)
    root.update()
    assert app.current_index == 0
    for index in range(len(PAGE_CLASSES)):
        app.select(index)
        root.update()
        assert app.title_label.cget("text") == PAGE_CLASSES[index].name
    app.close()
