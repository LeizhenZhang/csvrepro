import importlib.util
import time
from pathlib import Path

import pytest

from csvrepro import minimize_csv

TOKEN = b'"TRIGGER\r\nnext"'
PREFIX = b"\xef\xbb\xbf"


def old_reader(path):
    data = Path(path).read_bytes()
    if not data.startswith(PREFIX) or TOKEN not in data or b";" not in data:
        raise ValueError("old reader no longer accepts candidate")
    return 1


def new_reader(path):
    data = Path(path).read_bytes()
    if not data.startswith(PREFIX):
        raise UnicodeError("missing BOM")
    if TOKEN in data and b";" in data:
        raise ValueError("quoted newline regression")
    raise ValueError("different syntax error")


def test_preserves_raw_byte_failure_and_runs_exported_test(tmp_path):
    original = PREFIX + b"head;value\nunused;99\r\n" + TOKEN + b";42\nextra;2\n"
    source = tmp_path / "large.csv"
    source.write_bytes(original)
    output = tmp_path / "reproduction"
    report = minimize_csv(
        source,
        old_reader=old_reader,
        new_reader=new_reader,
        output_dir=output,
        old_ref="test_reduce:old_reader",
        new_ref="test_reduce:new_reader",
        reader_versions={"old": "fixture-1", "new": "fixture-2"},
        max_calls=400,
    )
    candidate = (output / "minimal.csv").read_bytes()
    assert len(candidate) < len(original) and candidate.startswith(PREFIX)
    assert TOKEN in candidate and b";" in candidate
    assert report.reproduced and source.read_bytes() == original
    assert report.reader_versions["new"] == "fixture-2"
    spec = importlib.util.spec_from_file_location("csv_generated", output / "test_regression.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.test_reader_discrepancy()
    assert (output / "reproduce.py").exists()


def test_nondefault_encoding_and_value_difference(tmp_path):
    original = "a;b\r\nélève;bad\nextra;2".encode("latin-1")
    path = tmp_path / "latin.csv"
    path.write_bytes(original)

    def old(path):
        return Path(path).read_bytes().decode("latin-1").count("élève")

    def new(path):
        return 0

    def differs(old, new):
        return old == 1 and new == 0

    report = minimize_csv(
        path,
        old_reader=old,
        new_reader=new,
        differs=differs,
        reader_options={"encoding": "latin-1", "separator": ";"},
        max_calls=100,
    )
    assert "élève".encode("latin-1") in report.minimal_bytes
    assert report.reader_options["encoding"] == "latin-1" and report.reproduced


def test_new_error_class_and_old_failure_are_rejected(tmp_path):
    path = tmp_path / "x.csv"
    path.write_bytes(b"abcTRIGGERxyz")

    def old(path):
        if b"TRIGGER" not in Path(path).read_bytes():
            raise ValueError("old fails")

    def new(path):
        if b"TRIGGER" in Path(path).read_bytes():
            raise ValueError("target")
        raise TypeError("another failure")

    report = minimize_csv(path, old_reader=old, new_reader=new)
    assert b"TRIGGER" in report.minimal_bytes
    with pytest.raises(ValueError, match="does not reproduce"):
        minimize_csv(path, old_reader=old, new_reader=lambda path: None)


def test_timeout_and_budget_keep_last_verified_candidate(tmp_path):
    path = tmp_path / "x.csv"
    path.write_bytes(b"abTRIGGERcd")

    def reader(path):
        if b"TRIGGER" not in Path(path).read_bytes():
            time.sleep(2)
        raise ValueError("target")

    started = time.monotonic()
    report = minimize_csv(
        path, new_reader=reader, max_calls=4, total_timeout=1, reader_timeout=0.05
    )
    assert report.status in {"BUDGET_REACHED", "TIME_LIMIT"}
    assert b"TRIGGER" in report.minimal_bytes and report.reproduced
    assert report.calls <= 4 and time.monotonic() - started < 2
