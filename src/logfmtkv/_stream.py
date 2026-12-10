"""Lazy, line-by-line parsing of logfmt streams of any size."""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from ._codec import Duplicates, Pair, check_policy, entries_to_dict
from ._errors import type_name
from ._scan import Entry, is_blank, scan


def iter_pairs(
    lines: Iterable[str], *, strict: bool = False, skip_blank: bool = True
) -> Iterator[list[Pair]]:
    """Yield the ordered pairs of every record in a stream of lines, lazily.

    ``lines`` is any iterable of lines (an open text file, ``sys.stdin``, a list) or a
    single string holding the whole text, which is split into a list on ``\\n``. A trailing ``\\n``
    or ``\\r\\n`` is removed from each line. Records are split on ``\\n`` only, never on
    other Unicode line separators, matching go-logfmt. For an iterable of lines, the
    parser holds one record at a time; the size of that record still matters.

    Args:
        lines: The input lines.
        strict: Parse each line in strict mode.
        skip_blank: Skip lines holding only whitespace (the default); when False they
            yield an empty record, as go-logfmt does.

    Raises:
        LogfmtSyntaxError: In strict mode, with ``lineno`` set to the 1-based line.
        TypeError: ``lines`` is bytes or not iterable (at the call), or an item is not
            a ``str`` (when that item is reached).

    >>> list(iter_pairs("a=1 a\\n\\nb=x\\n", skip_blank=False))
    [[Pair(key='a', value='1'), Pair(key='a', value=None)], [], [Pair(key='b', value='x')]]
    """
    return _pairs(_lines(lines), strict, skip_blank)


def iter_records(
    lines: Iterable[str],
    *,
    strict: bool = False,
    duplicates: Duplicates = "last",
    skip_blank: bool = True,
) -> Iterator[dict[str, str | bool]]:
    """Yield every record of a stream of lines as a mapping, lazily.

    Each line is read like :func:`parse` (bare key -> ``True``) under the given
    ``duplicates`` policy; ``lines`` and ``skip_blank`` work as in :func:`iter_pairs`.
    For an iterable, the parser uses memory for one record at a time. Passing a whole
    string also makes a list of its lines before parsing.

    Raises:
        LogfmtSyntaxError: In strict mode or with ``duplicates="error"``, with
            ``lineno`` set to the 1-based line.
        TypeError: As for :func:`iter_pairs`.
        ValueError: ``duplicates`` is not one of the three policies (at the call).

    >>> list(iter_records(["a=1 b=2\\n", "\\n", "c=\\"x y\\"\\n"]))
    [{'a': '1', 'b': '2'}, {'c': 'x y'}]
    """
    source = _lines(lines)
    check_policy(duplicates)
    return _records(source, strict, duplicates, skip_blank)


def _pairs(lines: Iterable[str], strict: bool, skip_blank: bool) -> Iterator[list[Pair]]:
    for _, entries in _entries_with_text(lines, strict, skip_blank):
        yield [Pair(key, value) for key, value, _ in entries]


def _records(
    lines: Iterable[str], strict: bool, duplicates: str, skip_blank: bool
) -> Iterator[dict[str, str | bool]]:
    for (lineno, line), entries in _entries_with_text(lines, strict, skip_blank):
        yield entries_to_dict(entries, duplicates, line, lineno)


def _entries_with_text(
    lines: Iterable[str], strict: bool, skip_blank: bool
) -> Iterator[tuple[tuple[int, str], list[Entry]]]:
    for lineno, raw in enumerate(lines, start=1):
        if not isinstance(raw, str):
            raise TypeError(f"line {lineno} is {type_name(raw)}, not str; read the input as text")
        line = _chomp(raw)
        if skip_blank and is_blank(line):
            continue
        yield (lineno, line), scan(line, strict=strict, lineno=lineno)


def _lines(lines: Iterable[str]) -> Iterable[str]:
    """Split one string into lines; check that anything else is a non-bytes iterable."""
    if isinstance(lines, str):
        parts = lines.split("\n")
        if parts[-1] == "":
            parts.pop()
        return parts
    if isinstance(lines, (bytes, bytearray, memoryview)):
        raise TypeError(f"lines must be text, not {type_name(lines)}; decode it first")
    try:
        return iter(lines)
    except TypeError:
        raise TypeError(
            f"lines must be a str or an iterable of str, not {type_name(lines)}"
        ) from None


def _chomp(line: str) -> str:
    if line.endswith("\n"):
        line = line[:-1]
    if line.endswith("\r"):
        line = line[:-1]
    return line
