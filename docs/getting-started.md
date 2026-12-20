# Getting started

## Install

```sh
python -m pip install csvrepro==0.1.0
```

Python >=3.10 is declared by the package metadata. See [validation](validation.md) for the interpreters and integrations actually tested.

## Run the first example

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

## Continue

Read the [user guide](guide.md) for the full behavior contract and the [troubleshooting guide](troubleshooting.md) for incomplete or failed outcomes.
