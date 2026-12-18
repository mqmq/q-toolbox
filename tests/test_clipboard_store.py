import json

from toolbox.tools.clipboard_store import ClipboardStore


def test_add_dedupes_and_moves_existing_to_top(tmp_path):
    store = ClipboardStore(tmp_path / "clip.json")
    assert store.add("first", now=1) is True
    assert store.add("second", now=2) is True
    assert store.add("first", now=3) is True
    assert [entry.text for entry in store.entries] == ["first", "second"]
    assert store.entries[0].time == 3


def test_add_captures_recent_duplicate_only_once(tmp_path):
    store = ClipboardStore(tmp_path / "clip.json")
    assert store.add("same", now=1) is True
    assert store.add("same", now=2) is False
    assert len(store.entries) == 1


def test_ignores_whitespace_only(tmp_path):
    store = ClipboardStore(tmp_path / "clip.json")
    assert store.add("   \n") is False
    assert store.add("") is False
    assert store.entries == []


def test_limit_keeps_pinned_and_newest(tmp_path):
    store = ClipboardStore(tmp_path / "clip.json", limit=10)
    for index in range(9):
        store.add(f"item-{index}", now=index)
    store.toggle_pin(len(store.entries) - 1)  # 置顶最旧的 item-0
    store.add("item-9", now=10)
    store.add("item-10", now=11)
    assert len(store.entries) <= 10
    texts = [entry.text for entry in store.entries]
    assert "item-0" in texts  # 置顶项保留
    assert "item-10" in texts


def test_persistence_and_filtered(tmp_path):
    path = tmp_path / "clip.json"
    store = ClipboardStore(path)
    store.add("hello world", now=10)
    store.add("你好，世界", now=20)
    store.toggle_pin(0)

    reloaded = ClipboardStore(path)
    assert [entry.text for entry in reloaded.entries] == ["你好，世界", "hello world"]
    assert reloaded.entries[0].pinned is True
    assert [entry.text for _, entry in reloaded.filtered("HELLO")] == ["hello world"]
    assert len(reloaded.filtered("世界")) == 1
    assert len(reloaded.filtered("不存在")) == 0


def test_delete_and_clear_unpinned(tmp_path):
    store = ClipboardStore(tmp_path / "clip.json")
    store.entries.clear()
    store.add("a", now=1)
    store.add("b", now=2)
    store.toggle_pin(1)  # 置顶 a
    store.delete(0)  # 删除 b
    assert [entry.text for entry in store.entries] == ["a"]
    store.add("c", now=3)
    store.clear_unpinned()
    assert [entry.text for entry in store.entries] == ["a"]


def test_corrupt_file_is_ignored(tmp_path):
    path = tmp_path / "clip.json"
    path.write_text("{not json", encoding="utf-8")
    store = ClipboardStore(path)
    assert store.entries == []


def test_saved_format_is_json_list(tmp_path):
    path = tmp_path / "clip.json"
    store = ClipboardStore(path)
    store.add("abc", now=1)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, list) and data[0]["text"] == "abc"
