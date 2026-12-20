# csvrepro

Shrink raw CSV bytes while preserving a specified trusted reader failure or a specific difference between two readers. Each deletion is accepted only after rerunning the predicate; the original file is never rewritten.

```python
from csvrepro import minimize_csv
report = minimize_csv("large.csv", old_reader=old_read, new_reader=new_read,
    old_ref="reader_adapters:old_read", new_ref="reader_adapters:new_read",
    output_dir="reproduction", reader_versions={"old": "1.0", "new": "2.0"},
    reader_options={"encoding": "latin-1", "separator": ";"})
print(report.to_json())
```

Each callback accepts a file path. Configure actual reader options in the importable adapter; `reader_options` and `reader_versions` are descriptive metadata, not silently applied keyword arguments. For different installed versions, adapters may invoke explicitly configured local executables/environments. This release does not switch library versions itself. The reader references in exported files must resolve to the exact supplied top-level callables.

By default the old reader must succeed and the new reader must raise the same fully qualified exception class **and exact message** as on the original input. `expected_error` additionally constrains that class; `error_match` explicitly selects a stable message regex instead of exact-message matching. A new syntax error, failure of the old reader or a missing witness is rejected. Single-reader mode omits `old_reader`. For value discrepancies, provide `differs(old_result, new_result)`; both readers must succeed and that predicate must hold. Exports in this mode also require `difference_ref`.

```sh
csvrepro large.csv --parser pandas --output reproduction
csvrepro large.csv --old-reader adapters:old_read --new-reader adapters:new_read --error-match 'quoted newline'
python reproduction/reproduce.py
pytest reproduction/test_regression.py
```

The optional default pandas adapter requires `csvrepro[pandas]`; the core has no pandas dependency. Exported tests assert the **presence of the specified discrepancy**, so they pass while the regression is reproducible. Reverse the assertion when turning the witness into a repaired-reader regression test. Reports contain reader references/metadata, original/reduced byte counts, predicate-call count, elapsed time, completion state and locked signature. The four outputs are `minimal.csv`, `reproduce.py`, `test_regression.py` and `report.json`.

The reducer uses bounded raw-byte deletion and preserves UTF-8/16/32 BOM prefixes. It never parses CSV or rewrites lines/quotes/encodings. A required quoted newline or delimiter survives because removing it fails the predicate, not because a CSV rewriter guessed its meaning. Tests cover UTF-8 BOM, embedded CRLF, mixed line endings, semicolons and Latin-1 data, plus rejection of changed errors and old-reader failure. Shrinking does not anonymize data and does not prove a globally shortest file.

`max_calls` bounds predicate invocations, `total_timeout` bounds the campaign, and `reader_timeout` bounds a combined old/new/predicate attempt. The last observed verified candidate is retained on budget exhaustion; a final recheck runs if budget/time remain. UNSTABLE means that final recheck failed. Version 0.1 requires POSIX `fork` so trusted local closures can run in a child with a hard timeout. Only that child is terminated; readers that spawn independent processes must manage them. Process startup/cleanup adds small overhead to wall-time limits. In-memory mutations in child callbacks do not persist in the parent. This is not a sandbox for untrusted code.

Run `examples/reduce_bytes.py` for an offline synthetic failure. Local development release. Licensed under the MIT License. See [LICENSE](LICENSE).

Source: https://github.com/LeizhenZhang/csvrepro
