-- Weekly metrics per client. Weeks run Monday to Sunday: move to the next Sunday (or stay), then back 6 days.
-- Division by zero is guarded: CTR and CPC are NULL when there are no impressions or clicks.
SELECT
    client_id,
    date(date, 'weekday 0', '-6 days') AS week_start,
    SUM(impressions) AS impressions,
    SUM(clicks) AS clicks,
    ROUND(SUM(spend_usd), 2) AS spend_usd,
    ROUND(100.0 * SUM(clicks) / NULLIF(SUM(impressions), 0), 2) AS ctr_pct,
    ROUND(SUM(spend_usd) / NULLIF(SUM(clicks), 0), 2) AS cpc_usd
FROM campaign_daily
GROUP BY client_id, week_start
ORDER BY client_id, week_start;
