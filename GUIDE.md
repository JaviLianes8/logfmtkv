# logfmtkv guide

### The format

A logfmt line is a run of `key=value` pairs separated by whitespace:

```
time="2026-01-05T08:00:00+01:00" level=warning msg="The baker's queue grew fast!" queue=37 rush=true
```

- A key is any run of characters above space (U+0020) other than `=` and `"`.
- A value is either bare (no characters at or below U+0020, `=` or `"`) or double-quoted.
- `key=` is an empty value; `key` alone is a bare key (a flag).
- Any character at or below space separates pairs: spaces, tabs, control bytes.

### Reading

| Function | Returns | Repeated keys |
|---|---|---|
| `parse(line)` | `dict[str, str \| bool]` | last wins (or `duplicates="first"` / `"error"`) |
| `parse_pairs(line)` | `list[Pair]` in line order | all kept |
| `parse_multi(line)` | `dict[str, list[str \| bool]]` | all kept, per key |
| `iter_records(lines)` | an iterator of dicts | as `parse` |
| `iter_pairs(lines)` | an iterator of `list[Pair]` | all kept |

`Pair(key, value)` tells a bare key (`value is None`) from an empty value (`value == ""`):

```python
from logfmtkv import parse_multi, parse_pairs

parse_pairs("tag=a flag user= tag=b")
# [Pair(key='tag', value='a'), Pair(key='flag', value=None),
#  Pair(key='user', value=''), Pair(key='tag', value='b')]

parse_multi("tag=a tag=b")
# {'tag': ['a', 'b']}
```

### Streaming large files

`iter_records` and `iter_pairs` take any iterable of lines (an open file, `sys.stdin`, a
list) or one string holding the whole text. For an iterable, records are consumed one at a time. A string is split into a list
of lines first. To avoid a second copy of a large input, pass the open file rather than
its full text. Both readers strip line endings and split text on `\n` only.

```python
from logfmtkv import iter_records

with open("app.log", encoding="utf-8", newline="\n") as handle:
    errors = [r for r in iter_records(handle) if r.get("level") == "error"]
```

### Strict and lenient

Every reader is lenient by default and takes `strict=True`.

- **Lenient** skips syntax errors in text. Invalid argument types and duplicate-key
  policies can still raise. It reads past malformed pairs, keeps `=` and `"` found inside
  bare values, accepts slog's quoted keys and the Go `strconv.Quote` escapes that logrus
  and slog write (`\a \v \xHH \UXXXXXXXX`), keeps an unknown escape verbatim and lets an
  unterminated quote run to the end of the line. A pair with no key (`=value`) or an
  empty key (`""=v`) is skipped.
- **Strict** rejects malformed pairs and reports the position of the error:

```python
from logfmtkv import LogfmtSyntaxError, parse

try:
    parse('k=b"ar', strict=True)
except LogfmtSyntaxError as error:
    print(error)  # logfmt syntax error at pos 4 on line 1: unexpected '"'
    error.msg, error.pos, error.lineno, error.line  # ("unexpected '\"'", 4, 1, 'k=b"ar')
```

Positions are 1-based character columns (go-logfmt counts bytes, which is the same for
ASCII). In `iter_records` and `iter_pairs`, `lineno` is the line in the stream.

### Escapes

Inside quotes both modes read `\" \\ \/ \' \b \f \n \r \t` and `\uXXXX`, joining UTF-16
surrogate pairs (a lone surrogate becomes U+FFFD). In strict mode, raw control
characters are rejected only in a quoted value that also holds an escape, as go-logfmt
does.

### Writing

`serialize(mapping)` and `serialize_pairs(pairs)` write the canonical form:

- a value is quoted only when it contains a character at or below space, `=`, `"`, DEL
  or U+FFFD, or is the literal text `null`;
- inside quotes `\\ \" \n \r \t` are escaped, other control characters become `\u00XX`;
- backslashes alone do not force quoting (`path=C:\tmp`);
- invalid key characters are removed (`strict=True` raises `LogfmtEncodeError`).

One deliberate exception: go-logfmt copies the character right after an invalid byte or
U+FFFD without escaping it, which can produce an unparseable line; logfmtkv always
escapes it.

Any Python value is accepted: numbers via `str`, `Decimal`, dates and times in ISO 8601,
enums by their value, bytes as UTF-8, exceptions via `str()`, and lists, tuples,
sets and dicts as compact JSON. With `strict=True` a container value raises instead.

```python
import datetime
from logfmtkv import serialize, serialize_pairs

serialize({"at": datetime.date(2026, 10, 12), "n": 3, "tags": ["a", "b c"], "ok": True})
# 'at=2026-10-12 n=3 tags="[\\"a\\",\\"b c\\"]" ok'

serialize_pairs([("tag", "a"), ("tag", "b")])
# 'tag=a tag=b'
```

`quote_value(text)` gives the canonical token for one value.

### Round-trip guarantee

For any mapping of valid keys to strings (without lone surrogates, which are written as
U+FFFD) or `True`, `parse(serialize(m)) == m` in both modes, and serializing a parsed canonical line gives the same line back. Ordered pairs
round-trip through `serialize_pairs` and `parse_pairs`, repeated keys included. A seeded
fuzz test pins this.

### Typed values

`coerce` turns a value into `int`, `float` or `bool` only when nothing is lost, that is
when the result prints back as the same text (`"1.50"` and `"1e5"` stay strings):

```python
from logfmtkv import coerce, parse

{k: coerce(v) for k, v in parse("status=200 took=1.5 ok=true id=007").items()}
# {'status': 200, 'took': 1.5, 'ok': True, 'id': '007'}
```

### Where real tools disagree

| Case | go-logfmt | Loki | logfmtkv |
|---|---|---|---|
| bare key `d` | nil value | dropped by default | `True` / `Pair("d", None)` |
| `k=` | nil value | empty | `""` |
| repeated key | all returned | last wins | `parse`: policy; `parse_pairs`: all |
| `foo=bar=buzz` | error | skipped in lenient mode | lenient `"bar=buzz"`, strict error |
| slog quoted key `"a b"=1` | error | error | lenient reads it, strict error |
| writing a bare key | not possible (`d=`) | n/a | bare `d` |


### Empty and missing values

The pair readers distinguish a bare key (`None`) from an explicitly empty value
(`""`). Go's logfmt decoder returns a nil value for both forms.
