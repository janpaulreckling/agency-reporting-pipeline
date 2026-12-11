"""Normalize campaign rows, load them into SQLite and build weekly metrics.

Bad rows are rejected with a reason instead of crashing the whole run,
so a single malformed record does not stop a report.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

REQUIRED = ("client_id", "campaign_id", "date", "impressions", "clicks", "spend_usd")
SQL_DIR = Path(__file__).parent


@dataclass
class LoadResult:
    accepted: int = 0
    rejected: list[tuple[int, str]] = field(default_factory=list)


def validate_row(row: dict) -> str | None:
    """Return a rejection reason, or None if the row is usable."""
    missing = [k for k in REQUIRED if row.get(k) in (None, "")]
    if missing:
        return f"missing fields: {', '.join(missing)}"
    try:
        impressions = int(row["impressions"])
        clicks = int(row["clicks"])
        spend = float(row["spend_usd"])
    except (TypeError, ValueError):
        return "non-numeric impressions, clicks or spend_usd"
    if impressions < 0 or clicks < 0 or spend < 0:
        return "negative value"
    if clicks > impressions:
        return "clicks exceed impressions"
    return None


def load_rows(conn: sqlite3.Connection, rows: list[dict]) -> LoadResult:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS campaign_daily (
            client_id TEXT NOT NULL,
            campaign_id TEXT NOT NULL,
            date TEXT NOT NULL,
            impressions INTEGER NOT NULL,
            clicks INTEGER NOT NULL,
            spend_usd REAL NOT NULL,
            PRIMARY KEY (client_id, campaign_id, date)
        );
        """
    )
    result = LoadResult()
    for idx, row in enumerate(rows):
        reason = validate_row(row)
        if reason:
            result.rejected.append((idx, reason))
            continue
        conn.execute(
            "INSERT OR REPLACE INTO campaign_daily VALUES (?, ?, ?, ?, ?, ?)",
            (
                row["client_id"],
                row["campaign_id"],
                row["date"],
                int(row["impressions"]),
                int(row["clicks"]),
                float(row["spend_usd"]),
            ),
        )
        result.accepted += 1
    conn.commit()
    return result


def weekly_metrics(conn: sqlite3.Connection) -> list[dict]:
    """Run metrics.sql and return one dict per client and week."""
    sql = (SQL_DIR / "metrics.sql").read_text(encoding="utf-8")
    cur = conn.execute(sql)
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]
