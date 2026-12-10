"""Parse and serialize logfmt key/value log lines."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Literal, NamedTuple

from ._encode import encode_pair
from ._errors import LogfmtSyntaxError, describe, require_str, type_name
from ._scan import Entry, scan

Duplicates = Literal["last", "first", "error"]
_POLICIES = ("last", "first", "error")


class Pair(NamedTuple):
    """One key/value pair of a logfmt line, in line order.

    ``value`` is ``None`` for a bare key (``verbose``) and ``""`` for an explicit empty
    value (``user=``). A ``Pair`` is a tuple, so ``key, value = pair`` works.

    >>> from logfmtkv import Pair, parse_pairs
    >>> parse_pairs("verbose user=")
    [Pair(key='verbose', value=None), Pair(key='user', value='')]
    >>> Pair("a", "1") == ("a", "1")
    True
    """

    key: str
    value: str | None


def parse(
    line: str, *, strict: bool = False, duplicates: Duplicates = "last"
) -> dict[str, str | bool]:
    """Parse one logfmt line into a mapping.

    A ``key=value`` pair yields a string value, a quoted value is unescaped, ``key=``
    yields ``""`` and a bare key with no ``=`` yields ``True``. Insertion order follows
    the line (the first occurrence of a repeated key keeps its place).

    Args:
        line: One logfmt line. Line breaks inside it count as whitespace.
        strict: Reject malformed syntax instead of reading past it.
        duplicates: ``"last"`` keeps the last value of a repeated key, ``"first"``
            the first, and ``"error"`` raises on a repeat.

    Raises:
        LogfmtSyntaxError: In strict mode on malformed input, or on a repeated key
            with ``duplicates="error"``, even in lenient mode.
        TypeError: ``line`` is not a ``str``.
        ValueError: ``duplicates`` is not one of the three policies.

    >>> parse('level=info msg="hello world" verbose')
    {'level': 'info', 'msg': 'hello world', 'verbose': True}
    >>> parse("a=1 a=2", duplicates="first")
    {'a': '1'}
    """
    require_str(line, "line")
    check_policy(duplicates)
    return entries_to_dict(scan(line, strict=strict), duplicates, line, 1)


def parse_pairs(line: str, *, strict: bool = False) -> list[Pair]:
    """Parse one logfmt line into ordered pairs, keeping repeated keys.

    Raises:
        LogfmtSyntaxError: In strict mode on malformed input.
        TypeError: ``line`` is not a ``str``.

    >>> parse_pairs("a=1 flag a=")
    [Pair(key='a', value='1'), Pair(key='flag', value=None), Pair(key='a', value='')]
    """
    return [Pair(key, value) for key, value, _ in scan(require_str(line, "line"), strict=strict)]


def parse_multi(line: str, *, strict: bool = False) -> dict[str, list[str | bool]]:
    """Parse one logfmt line into a mapping of each key to all its values, in order.

    Raises:
        LogfmtSyntaxError: In strict mode on malformed input.
        TypeError: ``line`` is not a ``str``.

    >>> parse_multi("tag=a tag=b ok")
    {'tag': ['a', 'b'], 'ok': [True]}
    """
    result: dict[str, list[str | bool]] = {}
    for key, value, _ in scan(require_str(line, "line"), strict=strict):
        result.setdefault(key, []).append(True if value is None else value)
    return result


def serialize(mapping: Mapping[str, object], *, strict: bool = False) -> str:
    """Serialize a mapping into a canonical logfmt line.

    ``True`` and ``None`` become a bare key and ``False`` is omitted. Strings are quoted
    only when needed. Other values are written by their text
    form: numbers via ``str``, dates and times in ISO 8601, enums by their value, bytes
    as UTF-8, and lists, tuples, sets and mappings as compact JSON. Invalid key
    characters (whitespace, ``=``, ``"``, control characters, DEL, U+FFFD) are removed.

    Args:
        mapping: Keys to values, written in iteration order.
        strict: Raise instead of repairing: an invalid key character, a non-string key
            or a container value raises :class:`LogfmtEncodeError`.

    Raises:
        LogfmtEncodeError: A key is empty once invalid characters are removed, or
            ``strict`` refuses a key or value.
        TypeError: ``mapping`` has no ``items()`` method.

    >>> serialize({"level": "info", "msg": "hello world", "verbose": True, "quiet": False})
    'level=info msg="hello world" verbose'
    """
    items = getattr(mapping, "items", None)
    if not callable(items):
        raise TypeError(f"mapping must be a mapping, not {type_name(mapping)}")
    return serialize_pairs(items(), strict=strict)


def serialize_pairs(pairs: Iterable[tuple[str, object]], *, strict: bool = False) -> str:
    """Serialize ordered ``(key, value)`` pairs, repeated keys included.

    Values follow the rules of :func:`serialize`. Pairs with valid keys and encodable
    values preserve their order and repetitions. A bare key from :func:`parse_pairs`
    has ``None`` and stays bare; spacing and syntax repaired by lenient parsing need
    not match the original text.

    Raises:
        LogfmtEncodeError: As for :func:`serialize`.
        TypeError: An item is not a ``(key, value)`` pair.

    >>> serialize_pairs([("tag", "a"), ("tag", "b c"), ("ok", None)])
    'tag=a tag="b c" ok'
    """
    parts: list[str] = []
    for item in pairs:
        if isinstance(item, (str, bytes, bytearray)):
            raise TypeError(f"pairs must hold (key, value) pairs, not {type_name(item)}")
        try:
            key, value = item
        except (TypeError, ValueError):
            raise TypeError(f"pairs must hold (key, value) pairs, not {type_name(item)}") from None
        part = encode_pair(key, value, strict)
        if part is not None:
            parts.append(part)
    return " ".join(parts)


def check_policy(duplicates: object) -> None:
    """Raise :class:`ValueError` unless ``duplicates`` names one of the three policies."""
    if not isinstance(duplicates, str) or duplicates not in _POLICIES:
        shown = describe(duplicates) if isinstance(duplicates, str) else type_name(duplicates)
        raise ValueError(f"duplicates must be one of 'last', 'first' or 'error', not {shown}")


def entries_to_dict(
    entries: list[Entry], duplicates: str, line: str, lineno: int
) -> dict[str, str | bool]:
    """Fold scanned entries into a dict under a duplicate-key policy (already checked)."""
    result: dict[str, str | bool] = {}
    for key, value, column in entries:
        if key in result:
            if duplicates == "first":
                continue
            if duplicates == "error":
                raise LogfmtSyntaxError(f"duplicate key {describe(key)}", column + 1, lineno, line)
        result[key] = True if value is None else value
    return result
