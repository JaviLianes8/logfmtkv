"""Verify JSON controls and limit diagnostics in fresh processes."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest
from test_cli_streams import _command, _env


@pytest.mark.skipif(not hasattr(sys, "get_int_max_str_digits"), reason="no integer digit limit")
def test_json_digit_limit_reports_a_diagnostic() -> None:
    result = subprocess.run(
        _command("from-json"),
        input=b'{"digits":' + b"7" * 641 + b"}\n",
        capture_output=True,
        env=_env(PYTHONINTMAXSTRDIGITS="640"),
        timeout=15,
    )
    assert (result.returncode, result.stdout) == (1, b"")
    assert result.stderr.strip() == b"logfmtkv: <stdin>:1: JSON value exceeds parser limits"


def test_json_depth_limit_reports_a_diagnostic() -> None:
    prefix = (
        "import json, sys; sys.setrecursionlimit(256); "
        "json._default_decoder.scan_once = json.scanner.py_make_scanner(json._default_decoder); "
    )
    result = subprocess.run(
        _command("from-json", prefix=prefix),
        input=b'{"deep":' + b"[" * 1500 + b"0" + b"]" * 1500 + b"}\n",
        capture_output=True,
        env=_env(),
        timeout=15,
    )
    assert (result.returncode, result.stdout) == (1, b"")
    assert result.stderr.strip() == b"logfmtkv: <stdin>:1: JSON value exceeds parser limits"


def test_normal_json_controls_remain_valid() -> None:
    result = subprocess.run(
        _command("to-json", "--coerce"),
        input=b"count=12 ok\n",
        capture_output=True,
        env=_env(),
        timeout=15,
    )
    assert result.returncode == 0 and result.stderr == b""
    assert json.loads(result.stdout) == {"count": 12, "ok": True}
    result = subprocess.run(
        _command("from-json"),
        input=b'{"count":12,"ok":true}\n',
        capture_output=True,
        env=_env(),
        timeout=15,
    )
    assert (result.returncode, result.stdout, result.stderr) == (0, b"count=12 ok\n", b"")
