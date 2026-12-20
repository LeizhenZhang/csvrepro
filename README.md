# csvrepro

<picture>
  <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/LeizhenZhang/csvrepro/main/docs/assets/banner-mobile.svg">
  <img src="https://raw.githubusercontent.com/LeizhenZhang/csvrepro/main/docs/assets/banner.svg" alt="csvrepro: A smaller file that preserves the same failure.">
</picture>

[![Documentation Status](https://github.com/LeizhenZhang/csvrepro/actions/workflows/docs.yml/badge.svg)](https://leizhenzhang.github.io/csvrepro/) [![Tests](https://github.com/LeizhenZhang/csvrepro/actions/workflows/test.yml/badge.svg)](https://github.com/LeizhenZhang/csvrepro/actions/workflows/test.yml) [![PyPI version](https://img.shields.io/pypi/v/csvrepro?color=0369a1)](https://pypi.org/project/csvrepro/) [![Python requirement](https://img.shields.io/badge/Python-%3E%3D3.10-3776AB?logo=python&logoColor=white)](https://github.com/LeizhenZhang/csvrepro/blob/main/pyproject.toml) [![License](https://img.shields.io/github/license/LeizhenZhang/csvrepro)](https://github.com/LeizhenZhang/csvrepro/blob/main/LICENSE)

[![Release History](https://img.shields.io/badge/%E2%9C%8D%EF%B8%8F_Release_History%21--None.svg?style=social&logo=github)](https://github.com/LeizhenZhang/csvrepro/releases) [![GitHub stars](https://img.shields.io/github/stars/LeizhenZhang/csvrepro?style=social)](https://github.com/LeizhenZhang/csvrepro/stargazers)

[Documentation](https://leizhenzhang.github.io/csvrepro/) · [Quick start](#quick-start) · [User guide](https://leizhenzhang.github.io/csvrepro/guide/) · [API reference](https://leizhenzhang.github.io/csvrepro/reference/) · [Examples](https://leizhenzhang.github.io/csvrepro/examples/) · [Release history](https://github.com/LeizhenZhang/csvrepro/releases)

Reduce raw CSV bytes while preserving a specified local reader discrepancy.

## What it does

- Reduce raw bytes while checking the chosen discrepancy.
- Keep the original input and relevant BOM intact.
- Export reader metadata and an offline reproducer.

## Install

```sh
python -m pip install csvrepro==0.1.0
```

Python >=3.10 is declared by the package metadata. See [validation](https://leizhenzhang.github.io/csvrepro/validation/) for the interpreters and integrations actually tested.

## Quick start

```python
from pathlib import Path
from tempfile import TemporaryDirectory

from csvrepro import minimize_csv


def old_reader(path):
    if b"BUG" not in Path(path).read_bytes():
        raise ValueError("Not the accepted old-reader input")


def new_reader(path):
    if b"BUG" in Path(path).read_bytes():
        raise ValueError("synthetic reader regression")


with TemporaryDirectory() as directory:
    source = Path(directory) / "input.csv"
    original = b"column;value\r\nunused;1\nBUG;2\ntrailer;3\n"
    source.write_bytes(original)
    report = minimize_csv(
        source,
        old_reader=old_reader,
        new_reader=new_reader,
        reader_versions={"old": "synthetic-1", "new": "synthetic-2"},
        max_calls=100,
    )
    assert report.reproduced and report.reduced_bytes < report.original_bytes
    assert b"BUG" in report.minimal_bytes and source.read_bytes() == original
    print(report.to_json())
```

An executable version is available in `examples/reduce_bytes.py`.

## How it works

<picture>
  <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/LeizhenZhang/csvrepro/main/docs/assets/workflow-mobile.svg">
  <img src="https://raw.githubusercontent.com/LeizhenZhang/csvrepro/main/docs/assets/workflow.svg" alt="csvrepro workflow">
</picture>

## Documentation

| Start here | What you will find |
|---|---|
| [Getting started](https://leizhenzhang.github.io/csvrepro/getting-started/) | Installation, first run and environment requirements |
| [User guide](https://leizhenzhang.github.io/csvrepro/guide/) | Project-specific behavior, options and supported inputs |
| [API and CLI reference](https://leizhenzhang.github.io/csvrepro/reference/) | Source-derived interfaces and command entry points |
| [Examples](https://leizhenzhang.github.io/csvrepro/examples/) | Runnable examples and configuration recipes |
| [Validation and limits](https://leizhenzhang.github.io/csvrepro/validation/) | Actual checks and compatibility boundaries |
| [Troubleshooting](https://leizhenzhang.github.io/csvrepro/troubleshooting/) | Common failure states and what to inspect |
| [Release history](https://github.com/LeizhenZhang/csvrepro/blob/main/CHANGELOG.md) | Published version history and unreleased changes |

## Release status

Current PyPI release: **0.1.0**. Install from PyPI with the command above.

Documentation follows the current `main` branch. Version-tagged source is available from [GitHub Releases](https://github.com/LeizhenZhang/csvrepro/releases).

## Contributing

See [CONTRIBUTING.md](https://github.com/LeizhenZhang/csvrepro/blob/main/CONTRIBUTING.md) for local checks, documentation builds and issue guidance.

## License

[MIT License](https://github.com/LeizhenZhang/csvrepro/blob/main/LICENSE). Copyright (c) 2026 Leizhen Zhang.
