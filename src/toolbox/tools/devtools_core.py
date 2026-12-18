from __future__ import annotations

import base64
import hashlib
import json
import secrets
import string
import urllib.parse
import uuid
from datetime import datetime


class TextToolError(ValueError):
    """文本/编码工具的错误，消息可直接展示给用户。"""


def format_json(text: str, *, indent: int = 2, compress: bool = False) -> str:
    if not text.strip():
        raise TextToolError("请输入 JSON 内容")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise TextToolError(
            f"JSON 解析失败：第 {exc.lineno} 行第 {exc.colno} 列，{exc.msg}"
        ) from exc
    if compress:
        return json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return json.dumps(data, ensure_ascii=False, indent=max(0, min(indent, 8)))


def base64_encode(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def base64_decode(text: str) -> str:
    cleaned = "".join(text.split())
    if not cleaned:
        raise TextToolError("请输入要解码的 Base64 内容")
    try:
        raw = base64.b64decode(cleaned, validate=True)
    except Exception as exc:  # noqa: BLE001
        raise TextToolError("Base64 格式不正确") from exc
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TextToolError("解码结果不是有效的 UTF-8 文本") from exc


def url_encode(text: str) -> str:
    return urllib.parse.quote(text, safe="")


def url_decode(text: str) -> str:
    if not text.strip():
        raise TextToolError("请输入要解码的内容")
    return urllib.parse.unquote(text)


def hash_text(text: str) -> dict[str, str]:
    data = text.encode("utf-8")
    return {
        "MD5": hashlib.md5(data).hexdigest(),  # noqa: S324 - 用户需要的摘要值
        "SHA-1": hashlib.sha1(data).hexdigest(),  # noqa: S324
        "SHA-256": hashlib.sha256(data).hexdigest(),
    }


def timestamp_to_datetime(value: str) -> str:
    text = value.strip()
    if not text:
        raise TextToolError("请输入 Unix 时间戳")
    try:
        number = float(text)
    except ValueError as exc:
        raise TextToolError("时间戳必须是数字") from exc
    if number > 10_000_000_000:  # 毫秒
        number /= 1000.0
    try:
        moment = datetime.fromtimestamp(number)
    except (OverflowError, OSError, ValueError) as exc:
        raise TextToolError("时间戳超出范围") from exc
    return moment.strftime("%Y-%m-%d %H:%M:%S")


def datetime_to_timestamp(value: str) -> str:
    text = value.strip()
    if not text:
        raise TextToolError("请输入日期时间，例如 2026-12-18 10:30:00")
    formats = (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y/%m/%d %H:%M:%S",
        "%Y/%m/%d %H:%M",
        "%Y-%m-%d",
        "%Y/%m/%d",
    )
    for fmt in formats:
        try:
            moment = datetime.strptime(text, fmt)
            break
        except ValueError:
            continue
    else:
        raise TextToolError("日期格式无法识别，请使用 YYYY-MM-DD HH:MM:SS")
    return str(int(moment.timestamp()))


def generate_password(
    length: int = 16,
    *,
    use_lower: bool = True,
    use_upper: bool = True,
    use_digits: bool = True,
    use_symbols: bool = True,
) -> str:
    length = max(4, min(int(length), 128))
    sets: list[str] = []
    if use_lower:
        sets.append(string.ascii_lowercase)
    if use_upper:
        sets.append(string.ascii_uppercase)
    if use_digits:
        sets.append(string.digits)
    if use_symbols:
        sets.append("!@#$%^&*()-_=+[]{}:,.?")
    if not sets:
        raise TextToolError("至少选择一种字符类型")
    alphabet = "".join(sets)
    chars = [secrets.choice(group) for group in sets]
    chars += [secrets.choice(alphabet) for _ in range(length - len(chars))]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars[:length])


def generate_uuids(count: int = 1) -> str:
    count = max(1, min(int(count), 50))
    return "\n".join(str(uuid.uuid4()) for _ in range(count))
