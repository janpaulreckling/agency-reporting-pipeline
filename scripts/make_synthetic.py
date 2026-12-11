"""Write synthetic campaign rows to data/synthetic_campaigns.json.

All clients, campaigns and numbers are invented. Seeded, so the file is reproducible.
Includes a few deliberately bad rows so the rejection path is exercised.
"""

import json
import random
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "synthetic_campaigns.json"


def main() -> None:
    rng = random.Random(42)
    rows = []
    start = date(2026, 3, 2)
    for client in ("client-alpha", "client-beta"):
        for campaign in ("search", "social"):
            for d in range(21):
                day = start + timedelta(days=d)
                impressions = rng.randint(800, 5000)
                clicks = rng.randint(5, max(6, impressions // 20))
                rows.append(
                    {
                        "client_id": client,
                        "campaign_id": f"{client}-{campaign}",
                        "date": day.isoformat(),
                        "impressions": impressions,
                        "clicks": clicks,
                        "spend_usd": round(clicks * rng.uniform(0.8, 2.4), 2),
                    }
                )
    rows.append({"client_id": "client-beta", "campaign_id": "broken", "date": "2026-03-05", "impressions": "x", "clicks": 1, "spend_usd": 1})
    rows.append({"client_id": "client-alpha", "campaign_id": "search-dup", "date": "2026-03-05", "impressions": 10, "clicks": 50, "spend_usd": 3})
    OUT.write_text(json.dumps({"rows": rows}, indent=2), encoding="utf-8")
    print(f"wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
