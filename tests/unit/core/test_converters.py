"""URL converters accept only the exact id formats (SR-097)."""

from __future__ import annotations

import re

import pytest

from incident_reporting.core.converters import CONVERTERS

CASES = {
    "token": (["0123456789abcdef0123456789abcdef"], ["0123456789ABCDEF0123456789ABCDEF", "../x", "abc", "0123456789abcdef0123456789abcdeg", "0123456789abcdef0123456789abcdef0"]),
    "photo_public_id": (["abcdefghijklmnopqrstuv", "A_-1234567890123456789"], ["short", "abcdefghijklmnopqrstu!", "abcdefghijklmnopqrstuvw", "a b" * 8]),
    "public_id": (["23456789AB", "ZYXWVUTSRQ"], ["23456789A0", "23456789AI", "23456789Ao", "2345678", "23456789ABC", "lowercase10"]),
}  # fmt: skip


@pytest.mark.parametrize(
    ("name", "valid"), [(n, v) for n, (valid, _) in CASES.items() for v in valid]
)
def test_valid_values_match(name: str, valid: str) -> None:
    converter = CONVERTERS[name]()
    assert re.fullmatch(converter.regex, valid)
    assert converter.to_python(valid) == valid
    assert converter.to_url(valid) == valid


@pytest.mark.parametrize(("name", "bad"), [(n, v) for n, (_, bad) in CASES.items() for v in bad])
def test_invalid_values_do_not_match(name: str, bad: str) -> None:
    assert not re.fullmatch(CONVERTERS[name]().regex, bad)


def test_the_public_id_alphabet_excludes_look_alike_symbols() -> None:
    regex = re.compile(CONVERTERS["public_id"]().regex)
    for symbol in "01IOabc":
        assert not regex.fullmatch(symbol * 10)
