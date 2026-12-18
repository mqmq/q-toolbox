from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class RenameOptions:
    find: str = ""
    replace: str = ""
    prefix: str = ""
    suffix: str = ""
    add_index: bool = False
    start: int = 1
    padding: int = 3
    add_date: bool = False
    date_format: str = "%Y%m%d"
    case: str = "keep"  # keep / lower / upper


@dataclass
class RenamePlan:
    old: str
    new: str
    status: str  # ok / same / duplicate / invalid
    message: str = ""


def build_new_name(
    filename: str, index: int, options: RenameOptions, now: datetime | None = None
) -> str:
    path = Path(filename)
    stem, ext = path.stem, path.suffix
    if options.find:
        stem = stem.replace(options.find, options.replace)
    if options.case == "lower":
        stem = stem.lower()
    elif options.case == "upper":
        stem = stem.upper()
    if options.add_date:
        current = now or datetime.now()
        stem = f"{current.strftime(options.date_format)}_{stem}"
    if options.add_index:
        padding = max(1, min(options.padding, 10))
        stem = f"{stem}_{index:0{padding}d}"
    return f"{options.prefix}{stem}{options.suffix}{ext}"


def plan_renames(
    names: list[str],
    options: RenameOptions,
    now: datetime | None = None,
) -> list[RenamePlan]:
    plans: list[RenamePlan] = []
    targets: dict[str, list[int]] = {}
    for offset, name in enumerate(names):
        index = options.start + offset
        new = build_new_name(name, index, options, now)
        status = "ok"
        message = ""
        if new == name:
            status = "same"
        if not new or "/" in new or "\\" in new or "\x00" in new or new in {".", ".."}:
            status = "invalid"
            message = "文件名无效"
        plans.append(RenamePlan(old=name, new=new, status=status, message=message))
        if status in {"ok", "same"}:
            targets.setdefault(new.lower(), []).append(len(plans) - 1)

    for indexes in targets.values():
        if len(indexes) > 1:
            for idx in indexes:
                plans[idx].status = "duplicate"
                plans[idx].message = "目标名称重复"
    return plans


def _unique_temp(target_dir: Path, index: int) -> Path:
    return target_dir / f".qrename_tmp_{os.getpid()}_{index}"


def apply_renames(folder: str | Path, plans: list[RenamePlan]) -> list[tuple[str, str]]:
    """对已确认无冲突的方案执行两阶段重命名，返回 (旧名, 新名) 列表。"""

    directory = Path(folder)
    for plan in plans:
        if plan.status in {"duplicate", "invalid"}:
            raise ValueError(f"方案存在冲突：{plan.old} -> {plan.new}")
    actionable = [plan for plan in plans if plan.status == "ok" and plan.new != plan.old]
    if not actionable:
        return []
    if len({plan.new.lower() for plan in actionable}) != len(actionable):
        raise ValueError("目标名称存在重复")

    source_set = {plan.old for plan in actionable}
    for plan in actionable:
        target = directory / plan.new
        if target.exists() and plan.new not in source_set:
            raise FileExistsError(f"目标文件已存在：{plan.new}")

    staged: list[tuple[Path, Path, Path]] = []
    for offset, plan in enumerate(actionable):
        src = directory / plan.old
        if not src.exists():
            raise FileNotFoundError(f"源文件不存在：{plan.old}")
        temp = _unique_temp(directory, offset)
        os.replace(src, temp)
        staged.append((temp, directory / plan.new, src))

    done: list[tuple[str, str]] = []
    for temp, target, original in staged:
        try:
            os.replace(temp, target)
        except OSError:
            # 尽量恢复已移动的文件
            if temp.exists():
                os.replace(temp, original)
            raise
        done.append((original.name, target.name))
    return done


def undo_renames(folder: str | Path, mapping: list[tuple[str, str]]) -> None:
    directory = Path(folder)
    items = [(old, new) for old, new in mapping if old != new]
    if not items:
        return
    staged: list[tuple[Path, Path, Path]] = []
    for offset, (old, new) in enumerate(items):
        src = directory / new
        if not src.exists():
            raise FileNotFoundError(f"找不到重命名后的文件：{new}")
        temp = _unique_temp(directory, offset)
        os.replace(src, temp)
        staged.append((temp, directory / old, directory / new))
    for temp, target, renamed in staged:
        try:
            os.replace(temp, target)
        except OSError:
            if temp.exists():
                os.replace(temp, renamed)
            raise
