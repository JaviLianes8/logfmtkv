# Contributing

Thanks for taking the time. This project keeps a small, predictable shape.

## Setup

```
pip install -r requirements-dev.txt
```

## Before you open a pull request

- Keep public API in `src/logfmtkv/__init__.py`; internals live in `_`-prefixed modules.
- Add a test for the behaviour you change. When it concerns interop, write a case in
  `tests/fixtures/golden.json` that shows the behaviour in your own words; do not paste
  lines from other projects' docs or tests.
- Keep every source file at 200 lines or fewer.
- Run `scripts/check.ps1` (format, lint, types, tests) and make sure it passes.
- One logical change per commit, imperative subject line.

Open an issue first if the change is large or shifts the public API.

## Compare with go-logfmt

The core parser tests use hand-written inputs and need neither Go nor network access
once the test dependencies are installed. The installed CLI tests build a wheel in
a fresh environment, so pip must be able to find Hatchling and its dependencies.
To run those tests offline, set `PIP_NO_INDEX=1` and point `PIP_FIND_LINKS` to a
local directory containing the build dependency wheels.
To compare decoded pairs against go-logfmt v0.6.1, install this package in a development
environment and run the following from the repository root:

```
python scripts/check_go_logfmt.py .oracle-cache/go-logfmt --fetch
python scripts/check_go_logfmt.py .oracle-cache/go-logfmt
```

The second command is offline. The script checks cached files against the pinned
manifest and compares the ordered pairs in 14 default-decoder cases from the upstream
test file. Eleven match exactly; in three, go-logfmt gives nil for an explicitly empty
value and logfmtkv returns an empty string. The comparison flattens record boundaries
and reads upstream expected results; it does not run Go or test encoder equivalence.
Neither the cached source nor the comparison scripts ship in the distributions.
