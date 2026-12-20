"""Reduce raw CSV bytes while preserving a specified local reader discrepancy."""

__version__ = "0.1.0"

from .reduce import ReductionReport, check_reproduction, minimize_csv

__all__ = ["ReductionReport", "check_reproduction", "minimize_csv"]
