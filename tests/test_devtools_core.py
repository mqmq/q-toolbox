import hashlib
import re
import time
from datetime import datetime

import pytest

from toolbox.tools import devtools_core as core


def test_json_format_compress_and_validate():
    raw = '{"name": "小Q", "items": [1, 2]}'
    pretty = core.format_json(raw)
    assert "\n" in pretty and "小Q" in pretty
    compressed = core.format_json(raw, compress=True)
    assert compressed == '{"name":"小Q","items":[1,2]}'
    with pytest.raises(core.TextToolError, match="JSON 解析失败"):
        core.format_json("{bad")


def test_base64_roundtrip_and_errors():
    text = "你好，小Q工具箱!"
    encoded = core.base64_encode(text)
    assert core.base64_decode(encoded) == text
    with pytest.raises(core.TextToolError):
        core.base64_decode("not base64 !!!")
    with pytest.raises(core.TextToolError):
        core.base64_decode("")


def test_url_roundtrip():
    text = "hello world/测试?x=1&y=2"
    encoded = core.url_encode(text)
    assert "%20" in encoded and "/" not in encoded
    assert core.url_decode(encoded) == text
    with pytest.raises(core.TextToolError):
        core.url_decode("  ")


def test_hashes_match_hashlib():
    values = core.hash_text("abc")
    assert values["MD5"] == hashlib.md5(b"abc").hexdigest()
    assert values["SHA-1"] == hashlib.sha1(b"abc").hexdigest()
    assert values["SHA-256"] == hashlib.sha256(b"abc").hexdigest()


def test_timestamp_conversions():
    local_epoch = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(0))
    assert core.timestamp_to_datetime("0") == local_epoch
    moment = datetime(2026, 12, 18, 10, 30, 0)
    assert core.datetime_to_timestamp("2026-12-18 10:30:00") == str(int(moment.timestamp()))
    # 毫秒时间戳自动识别
    assert core.timestamp_to_datetime("1700000000000") == core.timestamp_to_datetime("1700000000")
    with pytest.raises(core.TextToolError):
        core.timestamp_to_datetime("abc")
    with pytest.raises(core.TextToolError):
        core.datetime_to_timestamp("not a date")


def test_password_generation_respects_options():
    password = core.generate_password(
        20, use_lower=True, use_upper=False, use_digits=True, use_symbols=False
    )
    assert len(password) == 20
    assert re.fullmatch(r"[a-z0-9]{20}", password)
    with pytest.raises(core.TextToolError):
        core.generate_password(
            10, use_lower=False, use_upper=False, use_digits=False, use_symbols=False
        )
    # 长度过短时自动提升到 4
    assert len(core.generate_password(2)) == 4


def test_uuid_generation():
    one = core.generate_uuids(1).splitlines()
    assert len(one) == 1 and len(one[0]) == 36
    many = core.generate_uuids(3).splitlines()
    assert len(many) == 3 and len(set(many)) == 3
