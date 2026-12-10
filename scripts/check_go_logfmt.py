"""Compare strict parsing with the pinned go-logfmt decoder's expected pairs."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
from pathlib import Path
from urllib.request import urlopen

from logfmtkv import iter_pairs

_QUOTED = r'"(?:[^"\\]|\\.)*"'
_PAIR = re.compile(r"\{\[\]byte\((" + _QUOTED + r")\), (nil|\[\]byte\(" + _QUOTED + r"\))\}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path, help="directory for verified upstream files")
    parser.add_argument("--fetch", action="store_true", help="download the pinned files")
    args = parser.parse_args()
    manifest = json.loads(Path(__file__).with_name("go-logfmt-manifest.json").read_text("utf-8"))
    for name, (size, digest) in manifest["files"].items():
        path = args.cache / name
        if args.fetch:
            with urlopen(manifest["base_url"] + name, timeout=30) as response:
                data = response.read()
        else:
            data = path.read_bytes()
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            parser.error(f"unexpected contents for {name}")
        if args.fetch:
            args.cache.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    text = (args.cache / "decode_test.go").read_text("utf-8")
    compare(text)


def compare(text: str) -> None:
    test = text.split("func TestDecoder_scan(", 1)[1].split("for _, test := range tests", 1)[0]
    count = 0
    empty_values = 0
    for block in test.split("\n\t\t{\n")[1:]:
        if "dec:  defaultDecoder," not in block:
            continue
        literal = block.split("data: ", 1)[1].split(",\n", 1)[0]
        record = literal[1:-1] if literal.startswith(chr(96)) else ast.literal_eval(literal)
        expected = [
            (ast.literal_eval(key), None if value == "nil" else ast.literal_eval(value[7:-1]))
            for key, value in _PAIR.findall(block.split("want:", 1)[1])
        ]
        actual = [(pair.key, pair.value) for row in iter_pairs(record, strict=True) for pair in row]
        count += 1
        if actual != expected:
            normalized = [(key, None if value == "" else value) for key, value in actual]
            if normalized != expected:
                raise AssertionError(f"case {count}: expected {expected!r}, got {actual!r}")
            empty_values += 1
    if (count, empty_values) != (14, 3):
        raise AssertionError(
            f"expected 14 cases with 3 empty-value differences, got {count}/{empty_values}"
        )
    print("14 upstream decoder cases: 11 exact ordered-pair matches, 3 explicit-empty differences.")


if __name__ == "__main__":
    main()
