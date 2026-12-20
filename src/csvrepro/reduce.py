"""Bounded raw-byte delta debugging of trusted local reader discrepancies."""

import importlib
import json
import multiprocessing
import re
import tempfile
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path


def resolve(reference):
    module, separator, name = reference.partition(":")
    if not separator or not name.isidentifier():
        raise ValueError("Reader reference must be module:top_level_callable")
    return getattr(importlib.import_module(module), name)


def _worker(connection, path, old, new, differs):
    try:
        try:
            old_value = old(path) if old else None
        except Exception:  # noqa: BLE001 - old-reader rejection invalidates a candidate
            connection.send({"mode": "old_failure"})
            return
        try:
            new_value = new(path)
        except Exception as exc:  # noqa: BLE001 - exception identity is the requested witness
            connection.send(
                {
                    "mode": "error",
                    "error_type": type(exc).__module__ + "." + type(exc).__qualname__,
                    "message": str(exc),
                }
            )
            return
        if differs is None:
            connection.send({"mode": "success"})
        else:
            connection.send(
                {"mode": "difference" if bool(differs(old_value, new_value)) else "same"}
            )
    except Exception:  # noqa: BLE001 - trusted predicate errors are not reader regressions
        connection.send({"mode": "predicate_error"})
    finally:
        connection.close()


def _probe(path, old, new, differs, timeout):
    if "fork" not in multiprocessing.get_all_start_methods():
        raise NotImplementedError("0.1 requires POSIX fork for bounded trusted local callbacks")
    context = multiprocessing.get_context("fork")
    receive, send = context.Pipe(duplex=False)
    process = context.Process(target=_worker, args=(send, str(path), old, new, differs))
    process.start()
    send.close()
    try:
        if receive.poll(max(0, timeout)):
            try:
                result = receive.recv()
            except EOFError:
                result = {"mode": "worker_error"}
        else:
            result = {"mode": "timeout"}
    finally:
        if process.is_alive():
            process.terminate()
        process.join(timeout=0.2)
        if process.is_alive():
            process.kill()
            process.join()
        receive.close()
    return result


def _matches(result, signature, error_match):
    if signature["mode"] == "difference":
        return result["mode"] == "difference"
    return (
        result["mode"] == "error"
        and result.get("error_type") == signature["error_type"]
        and (
            bool(re.search(error_match, result.get("message", "")))
            if error_match is not None
            else result.get("message") == signature["message"]
        )
    )


@dataclass
class ReductionReport:
    status: str
    original_bytes: int
    reduced_bytes: int
    calls: int
    reproduced: bool
    elapsed_seconds: float
    signature: dict
    reader_versions: dict
    reader_options: dict
    minimal_bytes: bytes = field(repr=False)
    scope: str = "Raw-byte deletion with protected BOM. Last verified witness; no global-minimum or anonymization claim. POSIX trusted callbacks only."

    def to_dict(self):
        data = asdict(self)
        data.pop("minimal_bytes")
        return data

    def to_json(self):
        return json.dumps(self.to_dict(), indent=2, allow_nan=False)


def minimize_csv(
    source,
    *,
    new_reader,
    old_reader=None,
    differs=None,
    output_dir=None,
    old_ref=None,
    new_ref=None,
    difference_ref=None,
    expected_error=None,
    error_match=None,
    max_calls=200,
    total_timeout=30,
    reader_timeout=1,
    reader_versions=None,
    reader_options=None,
):
    if max_calls < 2 or total_timeout <= 0 or reader_timeout <= 0:
        raise ValueError("Positive time limits and max_calls >= 2 are required")
    if differs is not None and old_reader is None:
        raise ValueError("Value-difference mode requires both readers")
    if output_dir is not None:
        for callback, ref in [
            (old_reader, old_ref),
            (new_reader, new_ref),
            (differs, difference_ref),
        ]:
            if callback is not None and (not ref or resolve(ref) is not callback):
                raise ValueError("Export requires exact importable reader and predicate references")
    source = Path(source).resolve()
    original = source.read_bytes()
    target = Path(output_dir).resolve() if output_dir else None
    if target and source == target / "minimal.csv":
        raise ValueError("Output must not overwrite the original source")
    versions, options = dict(reader_versions or {}), dict(reader_options or {})
    json.dumps([versions, options], allow_nan=False)
    if error_match is not None:
        re.compile(error_match)
    start, calls, status, best = time.monotonic(), 0, "COMPLETE", original
    with tempfile.TemporaryDirectory(prefix=".csvrepro-", dir=source.parent) as directory:
        candidate = Path(directory) / "candidate.csv"

        def probe(data):
            nonlocal calls
            candidate.write_bytes(data)
            calls += 1
            remaining = total_timeout - (time.monotonic() - start)
            return _probe(
                candidate, old_reader, new_reader, differs, min(reader_timeout, max(0, remaining))
            )

        signature = probe(original)
        if signature["mode"] not in ({"difference"} if differs else {"error"}):
            raise ValueError("Original input does not reproduce the specified discrepancy")
        if expected_error is not None:
            expected_name = (
                expected_error
                if isinstance(expected_error, str)
                else expected_error.__module__ + "." + expected_error.__qualname__
            )
            if signature.get("error_type") != expected_name:
                raise ValueError("Original input does not reproduce the specified error class")
        if error_match is not None and not re.search(error_match, signature.get("message", "")):
            raise ValueError("Original input does not reproduce the specified error signature")
        # Preserve a UTF-8/16/32 BOM as a byte prefix. Never decode or rewrite records.
        bom = next(
            (
                prefix
                for prefix in [
                    b"\xff\xfe\x00\x00",
                    b"\x00\x00\xfe\xff",
                    b"\xef\xbb\xbf",
                    b"\xff\xfe",
                    b"\xfe\xff",
                ]
                if original.startswith(prefix)
            ),
            b"",
        )
        payload, granularity = original[len(bom) :], 2
        while payload:
            if calls >= max_calls - 1:
                status = "BUDGET_REACHED"
                break
            if time.monotonic() - start >= total_timeout:
                status = "TIME_LIMIT"
                break
            size = max(1, (len(payload) + granularity - 1) // granularity)
            accepted = False
            for offset in range(0, len(payload), size):
                if calls >= max_calls - 1 or time.monotonic() - start >= total_timeout:
                    status = (
                        "TIME_LIMIT"
                        if time.monotonic() - start >= total_timeout
                        else "BUDGET_REACHED"
                    )
                    break
                reduced = payload[:offset] + payload[offset + size :]
                if _matches(probe(bom + reduced), signature, error_match):
                    payload, best, accepted = reduced, bom + reduced, True
                    granularity = max(2, granularity - 1)
                    break
            if status != "COMPLETE":
                break
            if accepted:
                continue
            if granularity >= len(payload):
                break
            granularity = min(len(payload), granularity * 2)
        reproduced = True  # best was accepted only after a successful observation
        if calls < max_calls and time.monotonic() - start < total_timeout:
            reproduced = _matches(probe(best), signature, error_match)
            if not reproduced:
                status = "UNSTABLE"
    report = ReductionReport(
        status,
        len(original),
        len(best),
        calls,
        reproduced,
        time.monotonic() - start,
        signature,
        versions,
        options,
        best,
    )
    if target:
        target.mkdir(parents=True, exist_ok=True)
        (target / "minimal.csv").write_bytes(best)
        data = report.to_dict()
        data.update(
            old_ref=old_ref,
            new_ref=new_ref,
            difference_ref=difference_ref,
            error_match=error_match,
            reader_timeout=reader_timeout,
        )
        (target / "report.json").write_text(json.dumps(data, indent=2, allow_nan=False))
        (target / "reproduce.py").write_text("""from pathlib import Path
from csvrepro import check_reproduction

if __name__ == "__main__":
    assert check_reproduction(Path(__file__).parent), "Discrepancy no longer reproduced"
    print("Specified reader discrepancy reproduced")
""")
        (target / "test_regression.py").write_text("""from pathlib import Path
from csvrepro import check_reproduction

def test_reader_discrepancy():
    assert check_reproduction(Path(__file__).parent)
""")
    return report


def check_reproduction(directory):
    target = Path(directory)
    data = json.loads((target / "report.json").read_text())
    old = resolve(data["old_ref"]) if data.get("old_ref") else None
    differs = resolve(data["difference_ref"]) if data.get("difference_ref") else None
    result = _probe(
        target / "minimal.csv", old, resolve(data["new_ref"]), differs, data["reader_timeout"]
    )
    return _matches(result, data["signature"], data.get("error_match"))
