"""Errors raised by logfmtkv, and the helper that keeps their messages short."""

from __future__ import annotations

_QUOTE_LIMIT = 40


def describe(text: str) -> str:
    """Quote ``text`` for an error message, cut to 40 characters so messages stay small.

    >>> describe("level")
    "'level'"
    >>> describe("k" * 50)
    "'kkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk'... (50 characters)"
    """
    if len(text) <= _QUOTE_LIMIT:
        return repr(text)
    return f"{text[:_QUOTE_LIMIT]!r}... ({len(text)} characters)"


def type_name(value: object) -> str:
    """Name the type of ``value`` for a message, cut to 40 characters.

    >>> type_name(b"")
    'bytes'
    """
    name = type(value).__name__
    return name if len(name) <= _QUOTE_LIMIT else name[:_QUOTE_LIMIT] + "..."


def require_str(value: object, what: str) -> str:
    """Return ``value`` if it is a ``str``; raise :class:`TypeError` naming ``what`` if not.

    >>> require_str(1, "line")
    Traceback (most recent call last):
    ...
    TypeError: line must be a str, not int
    """
    if not isinstance(value, str):
        raise TypeError(f"{what} must be a str, not {type_name(value)}")
    return value


class LogfmtError(ValueError):
    """Base class of :class:`LogfmtSyntaxError` and :class:`LogfmtEncodeError`.

    It derives from :class:`ValueError`, so existing ``except ValueError`` handlers keep
    working. Messages name at most 40 characters of a key and never quote a value.

    >>> from logfmtkv import LogfmtError, parse
    >>> try:
    ...     parse("a==", strict=True)
    ... except LogfmtError as error:
    ...     print(type(error).__name__, isinstance(error, ValueError))
    LogfmtSyntaxError True
    """


class LogfmtSyntaxError(LogfmtError):
    """A logfmt line that strict parsing rejects, or a repeated key under ``"error"``.

    The message reads like go-logfmt's: ``logfmt syntax error at pos POS on line LINENO:
    MSG``.

    Attributes:
        msg: What went wrong, worded like go-logfmt (for example ``unexpected '='``).
        pos: 1-based column of the problem, counted in characters.
        lineno: 1-based line number (``1`` for a single parsed line).
        line: The offending line, without its line ending.

    >>> from logfmtkv import LogfmtSyntaxError, parse
    >>> try:
    ...     parse('k=b"ar', strict=True)
    ... except LogfmtSyntaxError as error:
    ...     print(error)
    ...     print(error.msg, error.pos, error.lineno, error.line)
    logfmt syntax error at pos 4 on line 1: unexpected '"'
    unexpected '"' 4 1 k=b"ar
    """

    def __init__(self, msg: str, pos: int, lineno: int = 1, line: str = "") -> None:
        self.msg = msg
        self.pos = pos
        self.lineno = lineno
        self.line = line
        super().__init__(f"logfmt syntax error at pos {pos} on line {lineno}: {msg}")

    def __reduce__(self) -> tuple[type[LogfmtSyntaxError], tuple[str, int, int, str]]:
        return (type(self), (self.msg, self.pos, self.lineno, self.line))


class LogfmtEncodeError(LogfmtError):
    """A key or value that cannot be written as logfmt.

    Raised for a key that is empty once invalid characters are removed, and in strict
    mode for an invalid key character, a key that is not a ``str``, a container value or
    a value whose ``str()`` fails.

    >>> from logfmtkv import LogfmtEncodeError, serialize
    >>> try:
    ...     serialize({"a b": 1}, strict=True)
    ... except LogfmtEncodeError as error:
    ...     print(error)
    invalid character in key 'a b'
    """
