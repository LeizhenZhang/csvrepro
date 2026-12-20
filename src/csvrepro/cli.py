import argparse
from importlib import metadata

from .reduce import minimize_csv, resolve


def main():
    parser = argparse.ArgumentParser(description="Minimize a trusted local CSV reader discrepancy")
    parser.add_argument("source")
    parser.add_argument("--parser", choices=["pandas"])
    parser.add_argument("--old-reader", metavar="MODULE:CALLABLE")
    parser.add_argument("--new-reader", metavar="MODULE:CALLABLE")
    parser.add_argument("--output", default="reproduction")
    parser.add_argument(
        "--expected-error", help="Fully qualified exception class, e.g. builtins.ValueError"
    )
    parser.add_argument("--error-match", help="Required message regular expression")
    parser.add_argument("--max-calls", type=int, default=200)
    parser.add_argument("--total-timeout", type=float, default=30)
    parser.add_argument("--reader-timeout", type=float, default=1)
    args = parser.parse_args()
    if bool(args.parser) == bool(args.new_reader):
        parser.error("Choose --parser pandas or --new-reader MODULE:CALLABLE")
    new_ref = args.new_reader or "csvrepro.adapters:pandas_reader"
    versions = {"new": "unreported", "old": "unreported" if args.old_reader else "not_used"}
    if args.parser:
        try:
            versions["new"] = metadata.version("pandas")
        except metadata.PackageNotFoundError:
            parser.error("Pandas adapter requires installation of csvrepro[pandas]")
    report = minimize_csv(
        args.source,
        new_reader=resolve(new_ref),
        old_reader=resolve(args.old_reader) if args.old_reader else None,
        output_dir=args.output,
        old_ref=args.old_reader,
        new_ref=new_ref,
        expected_error=args.expected_error,
        error_match=args.error_match,
        max_calls=args.max_calls,
        total_timeout=args.total_timeout,
        reader_timeout=args.reader_timeout,
        reader_versions=versions,
    )
    print(report.to_json())
    return 0 if report.reproduced else 1
