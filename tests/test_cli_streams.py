"""Exercise standard-stream failures with synthetic records in fresh processes."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
_BOOT = "from logfmtkv._cli import main; raise SystemExit(main())"


def _command(*args: str, unbuffered: bool = False, prefix: str = "") -> list[str]:
    return [sys.executable, *(["-u"] if unbuffered else []), "-c", prefix + _BOOT, *args]


def _env(**extra: str) -> dict[str, str]:
    return {**os.environ, "PYTHONPATH": str(_ROOT / "src"), **extra}


@pytest.mark.parametrize("unbuffered", [False, True])
@pytest.mark.parametrize("args", [("--help",), ("--version",), ("to-json",)])
def test_closed_stdout_reader_is_quiet(args: tuple[str, ...], unbuffered: bool) -> None:
    read_fd, write_fd = os.pipe()
    os.close(read_fd)
    try:
        result = subprocess.run(
            _command(*args, unbuffered=unbuffered),
            input=b"kind=sample ok\n",
            stdout=write_fd,
            stderr=subprocess.PIPE,
            env=_env(),
            timeout=15,
        )
    finally:
        os.close(write_fd)
    assert (result.returncode, result.stderr) == (0, b"")


@pytest.mark.parametrize("unbuffered", [False, True])
def test_closed_stderr_does_not_change_invalid_record_status(unbuffered: bool) -> None:
    read_fd, write_fd = os.pipe()
    os.close(read_fd)
    try:
        result = subprocess.run(
            _command("check", unbuffered=unbuffered),
            input=b'x=b"c\n',
            stdout=subprocess.PIPE,
            stderr=write_fd,
            env=_env(),
            timeout=15,
        )
    finally:
        os.close(write_fd)
    assert (result.returncode, result.stdout) == (1, b"")


@pytest.mark.skipif(not Path("/dev/full").exists(), reason="requires a full device")
@pytest.mark.parametrize("unbuffered", [False, True])
@pytest.mark.parametrize("args", [("--help",), ("--version",), ("to-json",)])
def test_full_device_is_not_a_closed_reader(args: tuple[str, ...], unbuffered: bool) -> None:
    with open("/dev/full", "wb") as stream:
        result = subprocess.run(
            _command(*args, unbuffered=unbuffered),
            input=b"a=b\n",
            stdout=stream,
            stderr=subprocess.PIPE,
            env=_env(),
            timeout=15,
        )
    assert result.returncode == 1
    assert result.stderr == b"logfmtkv: cannot write to standard output\n"


@pytest.mark.parametrize(
    ("prefix", "args", "stdout", "stderr"),
    [
        ("import sys; sys.stdout = None; ", ["--help"], b"", b"cannot write to standard output"),
        ("import sys; sys.stdout = None; ", ["--version"], b"", b"cannot write to standard output"),
        ("import sys; sys.stderr = None; ", ["--other"], b"", b""),
        ("import sys; sys.stdin = None; ", ["to-json"], b"", b"standard input is unavailable"),
    ],
)
def test_missing_streams_do_not_switch_channels(
    prefix: str, args: list[str], stdout: bytes, stderr: bytes
) -> None:
    result = subprocess.run(
        _command(*args, prefix=prefix),
        input=b"",
        capture_output=True,
        env=_env(),
        timeout=15,
    )
    assert (result.returncode, result.stdout) == (1, stdout)
    assert result.stderr == (b"logfmtkv: " + stderr + os.linesep.encode() if stderr else b"")


def test_input_einval_is_not_a_closed_reader() -> None:
    prefix = """
import errno
import sys
class Input:
    @property
    def buffer(self):
        raise OSError(errno.EINVAL, "synthetic input failure")
sys.stdin = Input()
"""
    result = subprocess.run(
        _command("to-json", prefix=prefix), capture_output=True, env=_env(), timeout=15
    )
    assert (result.returncode, result.stdout) == (1, b"")
    assert result.stderr.strip() == b"logfmtkv: cannot read input"


def test_output_einval_without_a_pipe_is_a_write_failure() -> None:
    prefix = """
import errno, io, sys
class Output(io.StringIO):
    def write(self, text):
        raise OSError(errno.EINVAL, "synthetic output failure")
sys.stdout = Output()
"""
    result = subprocess.run(
        _command("--version", prefix=prefix), capture_output=True, env=_env(), timeout=15
    )
    assert (result.returncode, result.stdout) == (1, b"")
    assert result.stderr.strip() == b"logfmtkv: cannot write to standard output"


def test_argument_error_does_not_repeat_input() -> None:
    result = subprocess.run(
        _command("--marker-" + "x" * 4096), capture_output=True, env=_env(), timeout=15
    )
    assert (result.returncode, result.stdout) == (1, b"")
    assert b"invalid arguments" in result.stderr
    assert b"--marker-" not in result.stderr and len(result.stderr) < 512


@pytest.mark.skipif(os.name != "posix", reason="requires POSIX descriptor semantics")
@pytest.mark.parametrize(
    ("descriptor", "args", "message"),
    [
        (1, ("--help",), b"cannot write to standard output"),
        (1, ("--version",), b"cannot write to standard output"),
        (2, ("--other",), b""),
        (0, ("to-json",), b"cannot read input"),
    ],
)
def test_closed_descriptors_keep_channels(
    descriptor: int, args: tuple[str, ...], message: bytes
) -> None:
    result = subprocess.run(
        _command(*args, prefix=f"import os; os.close({descriptor}); "),
        input=b"",
        capture_output=True,
        env=_env(),
        timeout=15,
    )
    assert (result.returncode, result.stdout) == (1, b"")
    assert result.stderr == (b"logfmtkv: " + message + b"\n" if message else b"")


def test_read_failure_survives_buffered_stdout_flush_failure() -> None:
    read_fd, write_fd = os.pipe()
    os.close(read_fd)
    try:
        result = subprocess.run(
            _command("to-json", "--strict"),
            input=b'kind=sample\nx=b"c\n',
            stdout=write_fd,
            stderr=subprocess.PIPE,
            env=_env(),
            timeout=15,
        )
    finally:
        os.close(write_fd)
    assert result.returncode == 1
    assert b"<stdin>:2:4" in result.stderr and b"Traceback" not in result.stderr


@pytest.mark.parametrize("args", [("--help",), ("--version",), ("to-json", "--help")])
def test_closed_stdout_object_does_not_break_formatting(args: tuple[str, ...]) -> None:
    prefix = "import io, sys; output = io.StringIO(); output.close(); sys.stdout = output; "
    result = subprocess.run(
        _command(*args, prefix=prefix), capture_output=True, env=_env(), timeout=15
    )
    assert (result.returncode, result.stdout) == (1, b"")
    assert result.stderr.strip() == b"logfmtkv: cannot write to standard output"
