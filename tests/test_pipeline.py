import sqlite3

import pytest

from reporting.client import ApiError, ReportingClient
from reporting.pipeline import load_rows, validate_row, weekly_metrics


def good(**over):
    row = {
        "client_id": "c1",
        "campaign_id": "k1",
        "date": "2026-03-02",
        "impressions": "1000",
        "clicks": "20",
        "spend_usd": "40.5",
    }
    row.update(over)
    return row


def test_validate_accepts_good_row():
    assert validate_row(good()) is None


@pytest.mark.parametrize(
    "over, reason",
    [
        ({"clicks": ""}, "missing fields: clicks"),
        ({"impressions": "abc"}, "non-numeric"),
        ({"spend_usd": "-1"}, "negative"),
        ({"clicks": "2000"}, "clicks exceed impressions"),
    ],
)
def test_validate_rejects_bad_rows(over, reason):
    assert reason in validate_row(good(**over))


def test_load_keeps_good_rows_and_reports_bad_ones():
    conn = sqlite3.connect(":memory:")
    result = load_rows(conn, [good(), good(clicks="x"), good(campaign_id="k2")])
    assert result.accepted == 2
    assert [idx for idx, _ in result.rejected] == [1]


def test_reload_is_idempotent():
    conn = sqlite3.connect(":memory:")
    load_rows(conn, [good()])
    load_rows(conn, [good()])
    assert conn.execute("SELECT COUNT(*) FROM campaign_daily").fetchone()[0] == 1


def test_weekly_metrics_groups_by_monday_and_guards_zero_division():
    conn = sqlite3.connect(":memory:")
    load_rows(
        conn,
        [
            good(date="2026-03-02", impressions="1000", clicks="20", spend_usd="40"),  # Mon
            good(campaign_id="k2", date="2026-03-06", impressions="1000", clicks="30", spend_usd="60"),  # Fri, same week
            good(campaign_id="k3", date="2026-03-09", impressions="0", clicks="0", spend_usd="0"),  # next week
        ],
    )
    rows = {r["week_start"]: r for r in weekly_metrics(conn)}
    assert rows["2026-03-02"]["clicks"] == 50
    assert rows["2026-03-02"]["ctr_pct"] == 2.5
    assert rows["2026-03-02"]["cpc_usd"] == 2.0
    assert rows["2026-03-09"]["ctr_pct"] is None
    assert rows["2026-03-09"]["cpc_usd"] is None
    assert "2026-02-23" not in rows


def test_client_retries_on_429_then_succeeds():
    responses = [(429, b"{}"), (503, b"{}"), (200, b'{"rows": []}')]
    sleeps = []
    client = ReportingClient(
        base_url="https://example.invalid",
        api_key="test",
        transport=lambda req: responses.pop(0),
        sleep=sleeps.append,
    )
    assert client.fetch_daily("c1", "2026-03-01", "2026-03-07") == []
    assert sleeps == [1.0, 2.0]


def test_client_gives_up_on_4xx_without_retry():
    client = ReportingClient(
        base_url="https://example.invalid",
        api_key="test",
        transport=lambda req: (401, b"{}"),
        sleep=lambda s: pytest.fail("must not retry 401"),
    )
    with pytest.raises(ApiError, match="HTTP 401"):
        client.fetch_daily("c1", "2026-03-01", "2026-03-07")


def test_client_rejects_unexpected_payload():
    client = ReportingClient(
        base_url="https://example.invalid",
        api_key="test",
        transport=lambda req: (200, b'{"data": []}'),
    )
    with pytest.raises(ApiError, match="unexpected payload"):
        client.fetch_daily("c1", "2026-03-01", "2026-03-07")
