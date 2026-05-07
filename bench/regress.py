"""Compare a fresh bench result against a checked-in baseline.

Fails (exit 1) if any of these drift > BENCH_DRIFT_PCT (default 30%) above
baseline:

  - overall p95 latency
  - overall p99 latency
  - error_rate (any rise above 1% absolute)
  - throughput_rps drop > BENCH_DRIFT_PCT below baseline

The baseline lives at ``bench/baseline.json`` and is rotated by the
maintainer when intentional perf shifts are accepted.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

DEFAULT_DRIFT = float(os.environ.get("BENCH_DRIFT_PCT", "30")) / 100.0


def _drift_pct(baseline: float, current: float) -> float:
    if baseline <= 0:
        return 0.0
    return (current - baseline) / baseline


def compare(baseline: dict, current: dict, max_drift: float = DEFAULT_DRIFT) -> list[str]:
    issues: list[str] = []
    for key in ("p95_ms", "p99_ms"):
        b = baseline.get(key, 0.0)
        c = current.get(key, 0.0)
        d = _drift_pct(b, c)
        if d > max_drift:
            issues.append(
                f"{key}: {c:.1f} > baseline {b:.1f} ({d * 100:+.1f}%, allowed {max_drift * 100:.0f}%)"
            )
    # Throughput regression — only fail if it dropped.
    b_rps = baseline.get("throughput_rps", 0.0)
    c_rps = current.get("throughput_rps", 0.0)
    if b_rps > 0 and c_rps < b_rps * (1 - max_drift):
        issues.append(
            f"throughput_rps: {c_rps:.1f} < baseline {b_rps:.1f} ({(c_rps - b_rps) / b_rps * 100:+.1f}%)"
        )
    # Error-rate gate — strictly absolute (1pp).
    b_err = baseline.get("error_rate", 0.0)
    c_err = current.get("error_rate", 0.0)
    if c_err > b_err + 0.01:
        issues.append(f"error_rate: {c_err:.4f} > baseline {b_err:.4f} + 0.01")
    return issues


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--baseline",
        default=str(Path(__file__).parent / "baseline.json"),
    )
    ap.add_argument(
        "--current",
        required=True,
        help="path to the freshly written bench result JSON",
    )
    ap.add_argument("--drift", type=float, default=DEFAULT_DRIFT)
    args = ap.parse_args()

    baseline = json.loads(Path(args.baseline).read_text())
    current = json.loads(Path(args.current).read_text())
    issues = compare(baseline, current, args.drift)
    if issues:
        sys.stderr.write("bench regression detected:\n")
        for it in issues:
            sys.stderr.write(f"  - {it}\n")
        return 1
    print("bench within drift budget")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
