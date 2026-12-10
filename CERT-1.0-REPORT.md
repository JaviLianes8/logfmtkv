# logfmtkv 1.0.0 certification report

Reviewed revision: `ecea991a73a033936a554947ac24f62d7cb67b2a`. This report is not shipped in either distribution.

## Final scorecard

| Item | Result | Evidence |
| --- | --- | --- |
| 1 | PASS | Compared the 14 public names and recorded signatures with the installed PyPI 0.2.1 baseline. The changelog records deliberate changes. |
| 2 | PASS | All declared public names resolve from `logfmtkv`; examples use top-level imports. |
| 3 | PASS | Executed 25 doctests and six README and guide examples. |
| 4 | PASS | Strict mypy passed on 27 files; the wheel ships `py.typed`. |
| 5 | PASS | Typed parse errors and bounded CLI diagnostics. Invalid filter values are not copied; long filenames are shortened. |
| 6 | PASS | Contracts cover ordered pairs, duplicate and empty-value policies, strict and lenient parsing, streaming, coercion and CLI output. |
| 7 | PASS | Verified five pinned primary files from go-logfmt v0.6.1. Fourteen comparisons with the upstream fixtures gave eleven matches and three documented differences for explicit empty values; the Go executable was not run. |
| 8 | PASS | Fresh external wheel installation and actual upgrade from PyPI 0.2.1, with isolated imports, the installed CLI and pip check. |
| 9 | PASS | Seeded synthetic cases, stream ownership, bounded diagnostics, JSON input limits, and deterministic linear scanning checks. |
| 10 | PASS | Eight native Windows interpreters and Ubuntu 3.14.4 passed the full suites. Both archives also passed separate install, import and CLI checks on each interpreter. |
| 11 | PASS | Both archives passed strict Twine. README, guide, and offline build instructions were exercised. |
| 12 | PASS | Dated 1.0.0 changelog records the stable API and CLI error handling. |
| 13 | PASS | Stable classifier, supported Python classifiers, MIT license, project URLs, and no runtime dependencies. |
| 14 | PASS | Compared all 18 wheel entries and 21 sdist members with Git, checked RECORD, the license, the typing marker, and the CLI entry point. |
| 15 | PASS | Ruff format and lint, strict mypy on source and tests, pytest and packaging checks exited zero. |
| 16 | PASS | A separate reviewer reproduced both diagnostic fixes from the exact artifacts and checked all evidence and five verdicts. |
| 17 | Ready | The release branch derives from main. The merge and official registry check are recorded separately. |
| 18 | PASS | All ten author mutations and all twenty-two independent mutations were detected. |
| 19 | PASS | Five independent reviewers converged on the final candidate. |

## Full-suite results

| CPython | Passed | Skipped |
| --- | ---: | ---: |
| Windows 3.10.19 | 358 | 10 |
| Windows 3.11.9 | 358 | 10 |
| Windows 3.11.11 (Blender) | 358 | 10 |
| Windows 3.12.12 | 358 | 10 |
| Windows 3.13.2 | 358 | 10 |
| Windows 3.13.17 | 358 | 10 |
| Windows 3.14.2 | 358 | 10 |
| Windows 3.14.2t (GIL disabled) | 358 | 10 |
| Ubuntu 3.14.4 (WSL) | 368 | 0 |

The ten Windows skips require POSIX streams and ran on Ubuntu. The eighteen distribution checks were separate install, import and command tests, not additional full suites.

## Distribution

- Wheel SHA-256: `2da98475e2f25ca316a1a39aa7bb21f6c5d203a747955d434c4c1273a3359009`.
- Sdist SHA-256: `969bcf81804d2aa0336c797fb916bacc8d35f088cce93f50dddcdbb8b79248d4`.

## Independent reviews

- A, Public API and docs: compatibility, examples, corrected lenient parsing and round-trip descriptions, and seven offline CLI checks with local build dependencies.
- B, References: all five upstream pins and the fourteen ordered fixture comparisons.
- C, Robustness: Windows and Ubuntu stream checks, JSON input limits, preserved caller streams and bounded filter/path errors.
- D, Distribution: Git and RECORD comparison, clean installation and real upgrade, both artifact types across nine interpreter environments.
- E, Mutation: twenty-two explicit failing assertions. The same 158 selected synthetic tests passed before and after the mutations.

## Independent mutation evidence

| Isolated change | First failing check |
| --- | --- |
| default duplicate policy keeps the first value | `tests/test_stream.py::test_duplicate_policies` |
| parse_multi reverses repeated values | `tests/test_stream.py::test_duplicate_policies` |
| an ordinary value loses its equals sign and suffix | `tests/test_codec.py::test_parse_value_with_equals_sign` |
| an explicit empty value becomes one space | `tests/test_stream.py::test_pairs_tell_bare_keys_from_empty_values` |
| the serializer reverses pair order | `tests/test_serialize.py::test_serialize_pairs_keeps_order_and_duplicates` |
| a false flag is emitted as a bare key | `tests/test_serialize.py::test_flags_none_and_false` |
| datetime loses its ISO T separator | `tests/test_serialize.py::test_values_have_a_safe_text_form[value4-2009-11-10T23:00:00+00:00]` |
| numeric text with trailing zeroes is coerced lossily | `tests/test_coerce.py::test_ambiguous_text_is_left_alone[1.50]` |
| coercion maps true to False | `tests/test_coerce.py::test_coerce_a_parsed_record` |
| the literal null token is left unquoted | `tests/test_escape.py::test_quote_value[null-"null"]` |
| decoding a BMP text escape advances one code point | `tests/test_escape.py::test_escapes_both_modes_read[\\u00e9-\xe9]` |
| a requested blank record is skipped | `tests/test_release_contract.py::test_empty_stream_and_one_blank_record_are_distinct` |
| Unicode line separators are treated as record boundaries | `tests/test_stream.py::test_a_whole_text_string_is_split_on_newlines_only` |
| one-based syntax error columns advance by one | `tests/test_stream.py::test_strict_stream_errors_carry_the_line_number` |
| the CLI accepts any of the filters, not all | `tests/test_cli.py::test_to_json_filters_selects_and_coerces` |
| JSON fields are emitted in reverse selection order | `tests/test_cli.py::test_to_json_filters_selects_and_coerces` |
| fmt prioritizes input over the requested selection order | `tests/test_cli.py::test_fmt_canonicalises` |
| JSON duplicate arrays reverse occurrence order | `tests/test_cli.py::test_to_json_duplicate_policies` |
| clean standard-input JSON conversion exits with failure | `tests/test_cli.py::test_reads_standard_input` |
| normal UTF-8 input BOM is left in the first field | `tests/test_cli.py::test_utf8_bom_is_dropped_and_utf16_is_refused` |
| invalid-filter stderr contains a spurious fixture marker | `tests/test_cli_diagnostics.py::test_bad_where_does_not_repeat_value` |
| fixed diagnostic padding exceeds the long-path stderr bound | `tests/test_cli_diagnostics.py::test_long_input_path_is_shortened_in_open_error` |