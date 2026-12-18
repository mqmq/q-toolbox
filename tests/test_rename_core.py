from datetime import datetime

import pytest

from toolbox.tools.rename_core import (
    RenameOptions,
    RenamePlan,
    apply_renames,
    build_new_name,
    plan_renames,
    undo_renames,
)


def test_build_new_name_rules():
    now = datetime(2026, 12, 18)
    options = RenameOptions(
        find="IMG",
        replace="photo",
        prefix="summer_",
        suffix="_final",
        add_index=True,
        start=5,
        padding=3,
        add_date=True,
    )
    assert (
        build_new_name("IMG_001.JPG", 5, options, now) == "summer_20261218_photo_001_005_final.JPG"
    )


def test_case_and_index_options():
    options = RenameOptions(case="lower", add_index=True, start=1, padding=2)
    assert build_new_name("Photo.PNG", 1, options) == "photo_01.PNG"
    options = RenameOptions(case="upper")
    assert build_new_name("photo.png", 1, options) == "PHOTO.png"


def test_plan_marks_same_and_duplicates():
    options = RenameOptions()
    plans = plan_renames(["a.txt", "b.txt"], options)
    assert [plan.status for plan in plans] == ["same", "same"]

    plans = plan_renames(["Hello1.txt", "Hello2.txt"], RenameOptions(find="1", replace="2"))
    assert plans[0].status == "duplicate"
    assert plans[1].status == "duplicate"

    # 两个文件替换后重名
    plans = plan_renames(["x-a.txt", "y-a.txt"], RenameOptions(find="a", replace="b"))
    assert [plan.new for plan in plans] == ["x-b.txt", "y-b.txt"]


def test_plan_detects_invalid_characters():
    plans = plan_renames(["a.txt"], RenameOptions(prefix="bad/"))
    assert plans[0].status == "invalid"


def test_apply_and_undo_rename(tmp_path):
    for name in ("a.txt", "b.txt", "c.txt"):
        (tmp_path / name).write_text(name, encoding="utf-8")
    plans = plan_renames(
        ["a.txt", "b.txt", "c.txt"],
        RenameOptions(prefix="new_", add_index=True, start=1, padding=2),
    )
    done = apply_renames(tmp_path, plans)
    assert len(done) == 3
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "new_a_01.txt",
        "new_b_02.txt",
        "new_c_03.txt",
    ]
    undo_renames(tmp_path, done)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.txt", "b.txt", "c.txt"]


def test_apply_supports_swapping_names(tmp_path):
    (tmp_path / "a.txt").write_text("A", encoding="utf-8")
    (tmp_path / "b.txt").write_text("B", encoding="utf-8")
    plans = [
        RenamePlan(old="a.txt", new="b.txt", status="ok"),
        RenamePlan(old="b.txt", new="a.txt", status="ok"),
    ]
    done = apply_renames(tmp_path, plans)
    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "B"
    assert (tmp_path / "b.txt").read_text(encoding="utf-8") == "A"
    undo_renames(tmp_path, done)
    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "A"
    assert (tmp_path / "b.txt").read_text(encoding="utf-8") == "B"


def test_apply_rejects_existing_target_and_conflicts(tmp_path):
    (tmp_path / "a.txt").write_text("A", encoding="utf-8")
    (tmp_path / "taken.txt").write_text("T", encoding="utf-8")
    with pytest.raises(FileExistsError):
        apply_renames(
            tmp_path,
            [RenamePlan(old="a.txt", new="taken.txt", status="ok")],
        )
    with pytest.raises(ValueError):
        apply_renames(
            tmp_path,
            [
                RenamePlan(old="a.txt", new="x.txt", status="ok"),
                RenamePlan(old="taken.txt", new="x.txt", status="duplicate"),
            ],
        )
    assert (tmp_path / "a.txt").exists()
