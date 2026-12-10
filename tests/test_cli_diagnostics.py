"""Check that CLI diagnostics do not repeat long arguments."""

from __future__ import annotations

import subprocess

from test_cli_streams import _command, _env


def test_bad_where_does_not_repeat_value() -> None:
    result = subprocess.run(
        _command("to-json", "--where", "=marker-" + "x" * 2048),
        capture_output=True,
        env=_env(),
        timeout=15,
    )
    assert (result.returncode, result.stdout) == (1, b"")
    assert result.stderr.strip() == b"logfmtkv: invalid --where: expected KEY or KEY=VALUE"


def test_long_input_path_is_shortened_in_open_error() -> None:
    result = subprocess.run(
        _command("to-json", "sample-file-" + "x" * 2048 + "-tail-marker.log"),
        capture_output=True,
        env=_env(),
        timeout=15,
    )
    assert (result.returncode, result.stdout) == (1, b"")
    assert b"sample-file-" in result.stderr and b"-tail-marker" not in result.stderr
    assert b"characters" in result.stderr and len(result.stderr) < 200
    assert b"Traceback" not in result.stderr
