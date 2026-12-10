"""Small records built in memory to pin down stream and error contracts."""

from __future__ import annotations

import pickle
from collections.abc import Iterator
from typing import cast

import pytest

from logfmtkv import LogfmtSyntaxError, iter_pairs, iter_records, parse


def test_stream_validates_policy_before_reading() -> None:
    def source() -> Iterator[str]:
        raise AssertionError("stream was consumed")
        yield ""

    with pytest.raises(ValueError, match="duplicates"):
        iter_records(source(), duplicates="other")  # type: ignore[arg-type]


def test_empty_stream_and_one_blank_record_are_distinct() -> None:
    assert list(iter_records("", skip_blank=False)) == []
    assert list(iter_records("\n", skip_blank=False)) == [{}]
    assert list(iter_records("a=1\r\n\r\n", skip_blank=False)) == [{"a": "1"}, {}]


def test_late_nontext_record_keeps_line_number() -> None:
    records = iter_pairs(["a=b", cast(str, b"test-only")])
    assert next(records) == [("a", "b")]
    with pytest.raises(TypeError, match="line 2 is bytes"):
        next(records)


def test_syntax_error_pickle_retains_location() -> None:
    with pytest.raises(LogfmtSyntaxError) as caught:
        parse('a=b"', strict=True)
    restored = pickle.loads(pickle.dumps(caught.value))
    assert type(restored) is LogfmtSyntaxError
    assert (restored.pos, restored.lineno, restored.line) == (4, 1, 'a=b"')
    assert str(restored) == str(caught.value)
