---
name: report-check
description: Check a reporting change end to end: tests, synthetic run, and a rejected-row review. Use before saying a change to the pipeline works.
---

# report-check

1. `pytest -q` must pass. Quote the summary line.
2. `python3 scripts/make_synthetic.py` regenerates the data (seeded, so output is stable).
3. `python3 scripts/run_report.py data/synthetic_campaigns.json` must show exactly the two
   intentionally bad rows as rejected (`non-numeric` and `clicks exceed impressions`).
   Any other rejection means a regression.
4. Report PASS or FAIL with the actual output. Do not claim a result that was not run.
