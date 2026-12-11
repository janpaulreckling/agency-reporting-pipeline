"""Load a rows file (same shape as the API payload) and print weekly metrics.

Usage: python3 scripts/run_report.py data/synthetic_campaigns.json
"""

import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from reporting.pipeline import load_rows, weekly_metrics  # noqa: E402


def main(path: str) -> None:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    conn = sqlite3.connect(":memory:")
    result = load_rows(conn, payload["rows"])
    print(f"accepted: {result.accepted}, rejected: {len(result.rejected)}")
    for idx, reason in result.rejected:
        print(f"  row {idx}: {reason}")
    print()
    print(f"{'client':<14}{'week':<12}{'clicks':>8}{'spend':>10}{'ctr%':>8}{'cpc$':>8}")
    for r in weekly_metrics(conn):
        print(
            f"{r['client_id']:<14}{r['week_start']:<12}{r['clicks']:>8}{r['spend_usd']:>10.2f}"
            f"{(r['ctr_pct'] or 0):>8.2f}{(r['cpc_usd'] or 0):>8.2f}"
        )


if __name__ == "__main__":
    main(sys.argv[1])
