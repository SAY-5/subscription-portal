"""Async HTTP load harness for the subscription portal API.

The harness is intentionally hand-rolled (httpx + asyncio.Semaphore) rather
than locust so the CI smoke run has no extra long-tail dependencies and so
percentile math is reproducible byte-for-byte across machines.

Run it against an already-running Django process — for CI:

    poetry run python manage.py runserver 0.0.0.0:8001 &  # in apps/api
    BENCH_BASE_URL=http://localhost:8001 python bench/load.py --users 10 --duration 30

It seeds a stable demo user via the existing ``seed_demo`` management command
before sampling, so the workload is identical run-to-run.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import statistics
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import httpx

# Endpoints exercised by the workload. Weights mirror a realistic mix —
# customers list orders far more often than they mutate them.
WORKLOAD = [
    ("list_orders", 6),
    ("skip_order", 2),
    ("reschedule_order", 2),
]


@dataclass
class Sample:
    op: str
    latency_ms: float
    status: int
    ok: bool


@dataclass
class Stats:
    count: int = 0
    errors: int = 0
    durations_ms: list[float] = field(default_factory=list)


def _percentile(sorted_values: list[float], p: float) -> float:
    if not sorted_values:
        return 0.0
    # Nearest-rank percentile — simple, deterministic, no interpolation surprises.
    k = max(0, min(len(sorted_values) - 1, int(round((p / 100.0) * (len(sorted_values) - 1)))))
    return sorted_values[k]


async def _login(client: httpx.AsyncClient, base_url: str, email: str, password: str) -> str:
    r = await client.post(
        f"{base_url}/api/auth/token/",
        json={"email": email, "password": password},
        timeout=10.0,
    )
    r.raise_for_status()
    return r.json()["access"]


async def _list_orders(client: httpx.AsyncClient, base_url: str, token: str) -> Sample:
    t0 = time.perf_counter()
    r = await client.get(
        f"{base_url}/api/me/orders",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10.0,
    )
    dt = (time.perf_counter() - t0) * 1000.0
    return Sample("list_orders", dt, r.status_code, 200 <= r.status_code < 300)


async def _skip(client: httpx.AsyncClient, base_url: str, token: str, order_id: int) -> Sample:
    t0 = time.perf_counter()
    r = await client.post(
        f"{base_url}/api/me/orders/{order_id}/skip",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10.0,
    )
    dt = (time.perf_counter() - t0) * 1000.0
    # 400 from skipping a terminal order is a domain-valid response, not an error.
    ok = r.status_code in (200, 400)
    return Sample("skip_order", dt, r.status_code, ok)


async def _reschedule(
    client: httpx.AsyncClient, base_url: str, token: str, order_id: int
) -> Sample:
    target = "2030-01-01T12:00:00Z"
    t0 = time.perf_counter()
    r = await client.post(
        f"{base_url}/api/me/orders/{order_id}/reschedule",
        headers={"Authorization": f"Bearer {token}"},
        json={"scheduled_for": target},
        timeout=10.0,
    )
    dt = (time.perf_counter() - t0) * 1000.0
    ok = r.status_code in (200, 400)
    return Sample("reschedule_order", dt, r.status_code, ok)


async def _user_loop(
    client: httpx.AsyncClient,
    base_url: str,
    token: str,
    order_ids: list[int],
    deadline: float,
    samples: list[Sample],
    rng: random.Random,
) -> None:
    weights = [w for _, w in WORKLOAD]
    ops = [op for op, _ in WORKLOAD]
    while time.perf_counter() < deadline:
        op = rng.choices(ops, weights=weights, k=1)[0]
        try:
            if op == "list_orders":
                s = await _list_orders(client, base_url, token)
            elif op == "skip_order":
                s = await _skip(client, base_url, token, rng.choice(order_ids))
            else:
                s = await _reschedule(client, base_url, token, rng.choice(order_ids))
        except (TimeoutError, httpx.HTTPError) as exc:  # network / timeout
            s = Sample(op, 10_000.0, 0, False)
            sys.stderr.write(f"net error during {op}: {exc}\n")
        samples.append(s)


async def run_bench(base_url: str, users: int, duration_s: int, email: str, password: str) -> dict:
    rng = random.Random(0xC0DE)
    samples: list[Sample] = []
    limits = httpx.Limits(max_connections=users * 2, max_keepalive_connections=users)
    async with httpx.AsyncClient(limits=limits, timeout=10.0) as client:
        token = await _login(client, base_url, email, password)
        # Discover this user's existing orders so the workload doesn't 404.
        r = await client.get(
            f"{base_url}/api/me/orders?limit=50",
            headers={"Authorization": f"Bearer {token}"},
        )
        r.raise_for_status()
        order_ids = [o["id"] for o in r.json().get("results", [])]
        if not order_ids:
            raise RuntimeError("seed produced no orders; did seed_demo run?")

        deadline = time.perf_counter() + duration_s
        tasks = [
            asyncio.create_task(
                _user_loop(client, base_url, token, order_ids, deadline, samples, rng)
            )
            for _ in range(users)
        ]
        await asyncio.gather(*tasks)

    return _summarise(samples, users, duration_s)


def _summarise(samples: list[Sample], users: int, duration_s: int) -> dict:
    total = len(samples)
    errors = sum(1 for s in samples if not s.ok)
    by_op: dict[str, Stats] = {}
    for s in samples:
        bucket = by_op.setdefault(s.op, Stats())
        bucket.count += 1
        if not s.ok:
            bucket.errors += 1
        bucket.durations_ms.append(s.latency_ms)

    op_results = {}
    for op, st in by_op.items():
        sorted_ms = sorted(st.durations_ms)
        op_results[op] = {
            "count": st.count,
            "errors": st.errors,
            "p50_ms": round(_percentile(sorted_ms, 50), 2),
            "p95_ms": round(_percentile(sorted_ms, 95), 2),
            "p99_ms": round(_percentile(sorted_ms, 99), 2),
            "mean_ms": round(statistics.fmean(sorted_ms), 2) if sorted_ms else 0.0,
            "max_ms": round(max(sorted_ms), 2) if sorted_ms else 0.0,
        }

    overall_sorted = sorted(s.latency_ms for s in samples)
    return {
        "users": users,
        "duration_s": duration_s,
        "total_requests": total,
        "errors": errors,
        "error_rate": round(errors / total, 5) if total else 0.0,
        "throughput_rps": round(total / duration_s, 2) if duration_s else 0.0,
        "p50_ms": round(_percentile(overall_sorted, 50), 2),
        "p95_ms": round(_percentile(overall_sorted, 95), 2),
        "p99_ms": round(_percentile(overall_sorted, 99), 2),
        "by_op": op_results,
        "ts": datetime.now(UTC).isoformat(),
    }


def render_text(result: dict) -> str:
    lines = [
        f"users={result['users']:<4} duration_s={result['duration_s']:<4} "
        f"reqs={result['total_requests']:<6} rps={result['throughput_rps']:<8} "
        f"err_rate={result['error_rate']:<7} "
        f"p50={result['p50_ms']:<7}ms p95={result['p95_ms']:<7}ms p99={result['p99_ms']:<7}ms",
        "",
        f"{'op':<22} {'count':>7} {'err':>5} {'p50':>8} {'p95':>8} {'p99':>8} {'mean':>8}",
        "-" * 70,
    ]
    for op, st in sorted(result["by_op"].items()):
        lines.append(
            f"{op:<22} {st['count']:>7} {st['errors']:>5} "
            f"{st['p50_ms']:>7}ms {st['p95_ms']:>7}ms {st['p99_ms']:>7}ms {st['mean_ms']:>7}ms"
        )
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--base-url",
        default=os.environ.get("BENCH_BASE_URL", "http://localhost:8001"),
    )
    ap.add_argument("--users", type=int, default=100)
    ap.add_argument("--duration", type=int, default=300)
    ap.add_argument("--email", default=os.environ.get("BENCH_EMAIL", "bench@example.com"))
    ap.add_argument(
        "--password",
        default=os.environ.get("BENCH_PASSWORD", "bench-password-123"),
    )
    ap.add_argument(
        "--out-dir",
        default=str(Path(__file__).parent / "results"),
    )
    args = ap.parse_args()

    result = asyncio.run(
        run_bench(args.base_url, args.users, args.duration, args.email, args.password)
    )

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fname = result["ts"].replace(":", "-") + ".json"
    out_path = out_dir / fname
    out_path.write_text(json.dumps(asdict_safe(result), indent=2))

    print(render_text(result))
    print(f"\nwrote {out_path}")
    return 0


def asdict_safe(obj):
    if hasattr(obj, "__dataclass_fields__"):
        return asdict(obj)
    return obj


if __name__ == "__main__":
    raise SystemExit(main())
