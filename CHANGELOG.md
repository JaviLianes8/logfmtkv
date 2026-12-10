# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.0] - 2026-12-10

- The parser, pair-preserving writer, streaming readers and exception hierarchy are stable.
- Streaming readers reject invalid options before consuming records; a non-text record
  reports its line number. Callers can round-trip syntax exceptions through pickle.
- Encoding errors shorten long key names rather than printing an entire input field.
- The CLI keeps stdout and stderr separate and distinguishes a closed reader from
  other write errors. Argument errors, input path labels and JSON parser limits have bounded diagnostics.
- The repository includes an opt-in comparison against pinned go-logfmt decoder vectors.
- The source archive includes the guide and changelog; test fixtures stay in the repository.

## [0.2.1]

### Changed

- The golden test set and the sample log are now written for this project; no lines from
  other projects' docs or tests are kept, and the sdist ships only the sources, tests and docs.

## [0.2.0]

### Added

- `strict=True` on every reader: reject malformed syntax with line and character column diagnostics.
- `LogfmtSyntaxError` (with `msg`, `pos`, `lineno`, `line`), `LogfmtEncodeError` and their
  base `LogfmtError`, a `ValueError`.
- `parse_pairs` and `Pair`: ordered pairs with repeated keys, telling a bare key (`None`)
  from an empty value (`""`).
- `parse(..., duplicates=...)` with the `"last"`, `"first"` and `"error"` policies, typed
  as `Duplicates`, and `parse_multi` for every value of every key.
- `iter_records` and `iter_pairs`: lazy parsing of files, standard input or any iterable
  of lines, with line numbers in errors.
- `serialize_pairs`, `quote_value`, and serialization of any Python value (numbers,
  dates, enums, bytes, exceptions, containers as JSON); `None` writes a bare key.
- `coerce`: lossless conversion of values into `int`, `float` and `bool` (a float only
  when it prints back as the same text).
- The `logfmtkv` command: `to-json`, `from-json`, `fmt` and `check`.
- Added interop fixtures. Version 0.2.1 replaced them with hand-written examples.

### Changed

- A backslash alone no longer forces
  quoting, other control characters are written as `\u00XX` and the literal text
  `null` is quoted. The character after U+FFFD is also checked for escaping.
- Unicode whitespace above U+0020 (such as U+00A0 or U+2028) no longer forces quoting,
  as in go-logfmt. Split records on `\n` only, not with `str.splitlines()`.
- Invalid key characters are removed when writing instead of producing an unparseable
  line.

### Fixed

- Tabs and other control characters now separate pairs.
- `\uXXXX` escapes are decoded, and an unknown escape keeps its backslash.
- A pair with no key (`=value`) is skipped instead of turning its value into a flag.

## [0.1.0]

- Add `parse` to read a logfmt line into a typed mapping, with a bare key yielding `True`.
- Add `serialize` to write a mapping back to a logfmt line, quoting only when needed and
  omitting `False`.
