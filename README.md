# logfmtkv

[![Lianes8 Certified](https://lianes8studio.com/certified/lianes8-certified-badge.svg)](https://lianes8studio.com/certified)

Typed, zero-dependency logfmt codec: parse and serialize key=value log lines in both
directions, with a strict mode, streaming over large
files and a command line tool.

## Install

```
pip install logfmtkv
```

## Usage

```python
from logfmtkv import parse, serialize

parse('level=info msg="hello world" verbose')
# {'level': 'info', 'msg': 'hello world', 'verbose': True}

serialize({"level": "info", "msg": "hello world", "verbose": True, "quiet": False})
# 'level=info msg="hello world" verbose'
```

A bare key with no value parses to `True`. On the way back, `True` (and `None`) becomes a
bare key and `False` is dropped.

See the [guide](https://github.com/JaviLianes8/logfmtkv/blob/main/GUIDE.md) for parsing and writing options.

## Command line

```
logfmtkv to-json [FILE] [--strict] [--where KEY[=VALUE]] [--select KEYS] [--coerce]
                        [--duplicates last|first|error|list]
logfmtkv from-json [FILE] [--strict] [--where ...] [--select ...]
logfmtkv fmt [FILE] [--strict] [--where ...] [--select ...]
logfmtkv check [FILE]
```

```
$ echo 'level=info msg="hello world" took=3ms' | logfmtkv to-json
{"level": "info", "msg": "hello world", "took": "3ms"}

$ logfmtkv to-json app.log --where level=error --select time,msg
$ echo '{"level": "info", "msg": "hi there", "ok": true}' | logfmtkv from-json
level=info msg="hi there" ok

$ logfmtkv check app.log
app.log:2:4: unexpected '"'
logfmtkv: 1 of 2 records invalid
```

`FILE` defaults to standard input. Input is UTF-8 (a leading BOM is ignored; UTF-16 is
refused with an error), one record per line. `--where` is repeatable and all filters
must match; `KEY` alone matches when the key is present, and `KEY=VALUE` compares the
value's text (a JSON boolean as `true` or `false`). `fmt` drops a pair whose key has no
writable character unless `--strict` is given. Errors go to standard error with exit
status 1. When the stdout reader closes early (for example, `| head`), the command
ends quietly with status 0. Other stdout failures report an error and exit with status 1.

## Why

Use the standard library's JSON reader for JSON records. Use logfmtkv when records
contain unquoted flags, repeated keys or quoted values. It includes a typed parser,
writer and streaming CLI without requiring a logging framework.

See the [changelog](https://github.com/JaviLianes8/logfmtkv/blob/main/CHANGELOG.md).

## License

MIT. See [LICENSE](https://github.com/JaviLianes8/logfmtkv/blob/main/LICENSE).

## Links

- Website: https://lianes8studio.com
- GitHub: https://github.com/JaviLianes8
- LinkedIn: https://www.linkedin.com/in/jlianes/
