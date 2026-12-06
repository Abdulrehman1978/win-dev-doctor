"""Benchmark per-check execution latency and CLI startup time."""

from __future__ import annotations

import subprocess
import sys
import time

from win_dev_doctor.registry import discover_checks


def main() -> None:
    t0 = time.perf_counter()
    subprocess.run([sys.executable, "-m", "win_dev_doctor", "--version"], check=True, capture_output=True)
    startup_ms = (time.perf_counter() - t0) * 1000
    print(f"CLI startup (--version): {startup_ms:.1f} ms\n")

    rows: list[tuple[float, str]] = []
    for chk in discover_checks():
        c0 = time.perf_counter()
        chk.run()
        rows.append(((time.perf_counter() - c0) * 1000, chk.id))

    for ms, check_id in sorted(rows, reverse=True):
        print(f"  {check_id:<18} {ms:7.1f} ms")
    print(f"\nTotal check time: {sum(ms for ms, _ in rows):.1f} ms")


if __name__ == "__main__":
    main()
