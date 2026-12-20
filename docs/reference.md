# API and CLI reference

The import package is `csvrepro`. The following interfaces are taken from the current source declarations. See the [user guide](guide.md) for input contracts, outcome semantics and operational limits.

## Package exports

```python
from csvrepro import ReductionReport, check_reproduction, minimize_csv
```

## `ReductionReport`

| Field | Annotation |
|---|---|
| `status` | `str` |
| `original_bytes` | `int` |
| `reduced_bytes` | `int` |
| `calls` | `int` |
| `reproduced` | `bool` |
| `elapsed_seconds` | `float` |
| `signature` | `dict` |
| `reader_versions` | `dict` |
| `reader_options` | `dict` |
| `minimal_bytes` | `bytes` |
| `scope` | `str` |

Public methods and properties: `to_dict`, `to_json`.

[Implementation source](https://github.com/LeizhenZhang/csvrepro/blob/main/src/csvrepro/reduce.py)

## `check_reproduction`

```python
check_reproduction(directory)
```

[Implementation source](https://github.com/LeizhenZhang/csvrepro/blob/main/src/csvrepro/reduce.py)

## `minimize_csv`

```python
minimize_csv(source, *, new_reader, old_reader=None, differs=None, output_dir=None, old_ref=None, new_ref=None, difference_ref=None, expected_error=None, error_match=None, max_calls=200, total_timeout=30, reader_timeout=1, reader_versions=None, reader_options=None)
```

[Implementation source](https://github.com/LeizhenZhang/csvrepro/blob/main/src/csvrepro/reduce.py)

## Command entry points

| Command | Entry point |
|---|---|
| `csvrepro` | `csvrepro.cli:main` |

Run each command with `--help` for the installed version's argument list. The [guide](guide.md) contains complete invocation examples.

## Implementation modules

- [`csvrepro.__init__`](https://github.com/LeizhenZhang/csvrepro/blob/main/src/csvrepro/__init__.py)
- [`csvrepro.adapters`](https://github.com/LeizhenZhang/csvrepro/blob/main/src/csvrepro/adapters.py)
- [`csvrepro.cli`](https://github.com/LeizhenZhang/csvrepro/blob/main/src/csvrepro/cli.py)
- [`csvrepro.reduce`](https://github.com/LeizhenZhang/csvrepro/blob/main/src/csvrepro/reduce.py)
