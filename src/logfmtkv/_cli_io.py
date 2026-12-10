"""Read and write the command's standard streams without mixing channels."""

from __future__ import annotations

import errno
import io
import os
import stat
import sys
from typing import IO


class OutputError(Exception):
    """Standard output could not take the next result."""

    def __init__(self, reader_closed: bool = False) -> None:
        super().__init__()
        self.reader_closed = reader_closed


def _discard_pending(stream: IO[str]) -> None:
    """Prevent shutdown from repeating a failed flush of a buffered stream."""
    try:
        target = stream.fileno()
        sink = os.open(os.devnull, os.O_WRONLY)
        if sink != target:
            try:
                os.dup2(sink, target)
            finally:
                os.close(sink)
    except (OSError, ValueError, AttributeError):
        pass


def _pipe_reader_closed(error: OSError, stream: IO[str]) -> bool:
    if error.errno == errno.EPIPE:
        return True
    if os.name == "nt" and error.errno == errno.EINVAL:
        try:
            return stat.S_ISFIFO(os.fstat(stream.fileno()).st_mode)
        except (OSError, ValueError, AttributeError):
            return False
    return False


def output(text: str = "", *, flush: bool = False, configure: bool = False) -> None:
    stream = sys.stdout
    if stream is None:
        raise OutputError
    try:
        if configure and isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", newline="\n")
        if text:
            stream.write(text)
        if flush:
            stream.flush()
    except OSError as exc:
        closed = _pipe_reader_closed(exc, stream)
        _discard_pending(stream)
        raise OutputError(closed) from None
    except ValueError:
        raise OutputError from None


def diagnostic(text: str) -> None:
    stream = sys.stderr
    if stream is None:
        return
    try:
        stream.write(text)
        stream.flush()
    except OSError:
        _discard_pending(stream)
    except ValueError:
        pass
