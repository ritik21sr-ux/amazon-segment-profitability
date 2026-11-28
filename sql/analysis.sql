-- Amazon segment profitability (DuckDB / PostgreSQL syntax), US$ million
-- Tables loaded by python/build.py:
--   segments(segment, metric, period, value_musd)   cash_flow(metric, period, value_musd)   product_lines(product_line, period, value_musd)

-- name: q1_segment_margin_trend
SELECT s.segment, s.period,
       s.value_musd                                   AS net_sales,
       o.value_musd                                   AS operating_income,
       ROUND(o.value_musd / s.value_musd, 4)          AS operating_margin
FROM segments s
JOIN segments o ON o.segment = s.segment AND o.period = s.period AND o.metric = 'Operating income'
WHERE s.metric = 'Net sales' AND s.segment <> 'Consolidated'
ORDER BY s.segment, s.period;

-- name: q2_share_of_sales_vs_profit
-- Each segment's share of consolidated sales and operating income (window SUM over segments)
SELECT segment, period,
       ROUND(SUM(CASE WHEN metric = 'Net sales' THEN value_musd END)
             / SUM(SUM(CASE WHEN metric = 'Net sales' THEN value_musd END)) OVER (PARTITION BY period), 4)        AS share_of_sales,
       ROUND(SUM(CASE WHEN metric = 'Operating income' THEN value_musd END)
             / SUM(SUM(CASE WHEN metric = 'Operating income' THEN value_musd END)) OVER (PARTITION BY period), 4) AS share_of_operating_income
FROM segments
WHERE segment <> 'Consolidated' AND period LIKE 'FY%'
GROUP BY segment, period
ORDER BY period, segment;

-- name: q3_retail_turnaround
-- North America + International combined ("retail") vs AWS operating income by year
SELECT period,
       SUM(CASE WHEN segment IN ('North America', 'International') AND metric = 'Operating income' THEN value_musd END) AS retail_operating_income,
       SUM(CASE WHEN segment = 'AWS' AND metric = 'Operating income' THEN value_musd END)                                AS aws_operating_income
FROM segments
WHERE period LIKE 'FY%'
GROUP BY period
ORDER BY period;

-- name: q4_q3_yoy_growth
SELECT segment, metric,
       MAX(CASE WHEN period = 'Q3_2025' THEN value_musd END) AS q3_2025,
       MAX(CASE WHEN period = 'Q3_2026' THEN value_musd END) AS q3_2026,
       ROUND(MAX(CASE WHEN period = 'Q3_2026' THEN value_musd END) / MAX(CASE WHEN period = 'Q3_2025' THEN value_musd END) - 1, 4) AS yoy_growth
FROM segments
GROUP BY segment, metric
ORDER BY metric, segment;

-- name: q5_product_line_growth
SELECT product_line,
       MAX(CASE WHEN period = 'Q3_2026' THEN value_musd END) AS q3_2026,
       ROUND(MAX(CASE WHEN period = 'Q3_2026' THEN value_musd END) / MAX(CASE WHEN period = 'Q3_2025' THEN value_musd END) - 1, 4) AS yoy_growth,
       ROUND(MAX(CASE WHEN period = 'Q3_2026' THEN value_musd END) / SUM(MAX(CASE WHEN period = 'Q3_2026' THEN value_musd END)) OVER (), 4) AS share_of_q3_sales
FROM product_lines
GROUP BY product_line
ORDER BY q3_2026 DESC;

-- name: q6_capex_intensity
SELECT o.period,
       o.value_musd                                AS operating_cash_flow,
       c.value_musd                                AS capex,
       f.value_musd                                AS free_cash_flow_reported,
       ROUND(c.value_musd / o.value_musd, 4)       AS capex_to_ocf
FROM cash_flow o
JOIN cash_flow c ON c.period = o.period AND c.metric = 'Purchases of property and equipment'
JOIN cash_flow f ON f.period = o.period AND f.metric = 'Free cash flow (as reported)'
WHERE o.metric = 'Operating cash flow'
ORDER BY o.period;

-- name: q7_segment_tie_out
-- Control: segments must add up to consolidated for every period and metric
SELECT period, metric,
       SUM(CASE WHEN segment <> 'Consolidated' THEN value_musd END) AS sum_of_segments,
       SUM(CASE WHEN segment = 'Consolidated' THEN value_musd END)  AS consolidated,
       SUM(CASE WHEN segment <> 'Consolidated' THEN value_musd END) - SUM(CASE WHEN segment = 'Consolidated' THEN value_musd END) AS difference
FROM segments
GROUP BY period, metric
ORDER BY period, metric;
