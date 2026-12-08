"""Minimal ``.po`` reader and ``.mo`` writer (stdlib only).

The build image has no GNU ``gettext`` (ADR-011 asks WP-004 to add it). Until then this module lets
``manage.py compile_catalogues`` produce the ``.mo`` files, so Spanish works from a clean checkout.
Plural entries are not supported: the prototype catalogues use none.
"""

from __future__ import annotations

import ast
import struct
from dataclasses import dataclass
from pathlib import Path

MO_MAGIC = 0x950412DE
CONTEXT_SEPARATOR = "\x04"


@dataclass(frozen=True)
class Entry:
    """One catalogue message."""

    context: str | None
    msgid: str
    msgstr: str
    fuzzy: bool


def _unquote(line: str) -> str:
    value = ast.literal_eval(line.strip())
    return value if isinstance(value, str) else ""


def parse_po(text: str) -> list[Entry]:
    """Parse ``text``. The header entry (empty msgid) is included, flagged by ``msgid == ""``."""
    entries: list[Entry] = []
    fields: dict[str, str] = {}
    current = ""
    fuzzy = False

    def flush() -> None:
        nonlocal fields, fuzzy, current
        if "msgid" in fields:
            entries.append(
                Entry(fields.get("msgctxt"), fields["msgid"], fields.get("msgstr", ""), fuzzy)
            )
        fields, fuzzy, current = {}, False, ""

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            flush()
        elif line.startswith("#,"):
            if "msgid" in fields:
                flush()
            fuzzy = "fuzzy" in line
        elif line.startswith("#"):
            continue
        elif line.startswith(("msgctxt ", "msgid ", "msgstr ")):
            name, _, value = line.partition(" ")
            if name in ("msgctxt", "msgid") and "msgstr" in fields:
                flush()
            if name == "msgctxt" and "msgid" in fields:
                flush()
            current = name
            fields[name] = _unquote(value)
        elif line.startswith('"') and current:
            fields[current] += _unquote(line)
    flush()
    return entries


def write_mo(entries: list[Entry]) -> bytes:
    """Return the binary catalogue for the translated, non-fuzzy entries (and the header)."""
    messages: dict[bytes, bytes] = {}
    for entry in entries:
        if not entry.msgstr or (entry.fuzzy and entry.msgid):
            continue
        key = (
            entry.msgid
            if entry.context is None
            else entry.context + CONTEXT_SEPARATOR + entry.msgid
        )
        messages[key.encode("utf-8")] = entry.msgstr.encode("utf-8")
    keys = sorted(messages)
    ids = b"\0".join(keys) + b"\0"
    strs = b"\0".join(messages[k] for k in keys) + b"\0"
    header_size = 7 * 4
    table_size = len(keys) * 8
    ids_start = header_size + 2 * table_size
    strs_start = ids_start + len(ids)
    id_table: list[int] = []
    str_table: list[int] = []
    offset = 0
    for raw_key in keys:
        id_table += [len(raw_key), ids_start + offset]
        offset += len(raw_key) + 1
    offset = 0
    for raw_key in keys:
        value = messages[raw_key]
        str_table += [len(value), strs_start + offset]
        offset += len(value) + 1
    header = struct.pack("7I", MO_MAGIC, 0, len(keys), header_size, header_size + table_size, 0, 0)
    tables = struct.pack(f"{len(id_table)}I", *id_table) + struct.pack(
        f"{len(str_table)}I", *str_table
    )
    return header + tables + ids + strs


def compile_file(po_path: Path) -> Path:
    """Write ``django.mo`` next to ``po_path`` and return its path."""
    mo_path = po_path.with_suffix(".mo")
    mo_path.write_bytes(write_mo(parse_po(po_path.read_text(encoding="utf-8"))))
    return mo_path
