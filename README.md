# Amazon Segment Profitability: AWS vs Retail

**Question:** Amazon is known as a shop, so where does its profit actually come from? And what is the AI build-out doing to its cash?

**Answer in one line:** AWS was 18% of Amazon's FY2025 sales but 57% of its operating income. Retail swung from a $10.6bn loss in FY2022 to a $34.4bn profit in FY2025. Capex for the AI build-out has now outgrown operating cash flow, pushing trailing free cash flow to minus $42.4bn.

Built with **Excel (formula-driven FY2026 estimate with editable drivers), SQL (window functions and tie-out controls in DuckDB) and Python (pandas, matplotlib)** on Amazon's reported results, FY2022 to Q3 2026.

| US$ billion | FY2022 | FY2023 | FY2024 | FY2025 | Q3 2026 |
| --- | --- | --- | --- | --- | --- |
| Net sales | 514.0 | 574.8 | 638.0 | 716.9 | 201.9 |
| Operating income | 12.2 | 36.9 | 68.6 | 80.0 | 28.1 |
| AWS operating margin | 28.5% | 27.1% | 37.0% | 35.4% | 38.7% |
| North America operating margin | -0.9% | 4.2% | 6.4% | 6.9% | 7.7% |
| International operating margin | -6.6% | -2.0% | 2.7% | 2.9% | 3.7% |
| Capex | 63.6 | 52.7 | 83.0 | 131.8 | 215.2 (TTM) |
| Free cash flow (as reported) | -11.6 | 36.8 | 38.2 | 11.2 | -42.4 (TTM) |

## Key findings

1. **AWS is the profit engine.** In FY2025 it earned $45.6bn of Amazon's $80.0bn operating income on 18% of sales. Its margin reached 38.7% in Q3 2026.
2. **AWS growth is speeding up.** Sales grew 19.7% in FY2025 and 39.3% year on year in Q3 2026, the fastest in the period studied.
3. **Retail turned around.** North America and International together moved from a $10.6bn operating loss in FY2022 to $34.4bn profit in FY2025. North America's margin went from -0.9% to 6.9%.
4. **The high-margin parts of retail grow fastest.** In Q3 2026, advertising grew 10.9% and third-party seller services 9.4%, while Amazon's own online store sales grew 1.6%.
5. **The AI build-out is consuming the cash.** Capex rose from $52.7bn (FY2023) to $215.2bn over the twelve months to Sep 2026, 128% of operating cash flow. Trailing free cash flow turned negative at -$42.4bn.
6. **Run-rate check.** Nine months of actuals plus a Q4 built from Q3 growth and margins gives FY2026 operating income of about $110.9bn (13.5% margin). The implied Q4 operating income of $31.6bn sits inside Amazon's own guidance of $28.5-33.5bn. Implied Q4 sales of $238.0bn sit just below the guided $240-247bn, so the sales side of the model is slightly conservative.

![Sales vs profit mix](charts/01_sales_vs_profit_mix.png)
![Segment margins](charts/02_segment_margins.png)
![Cash flow vs capex](charts/03_cash_flow_vs_capex.png)
![Q3 2026 product lines](charts/04_q3_2026_product_lines.png)

## What is inside

| Folder | What it does |
| --- | --- |
| `data/raw/` | Segment results (FY2022-FY2025, Q3 and nine months 2025-2026), cash flow, Q3 product-line sales. US$ million |
| `excel/Amazon_Segment_Profitability.xlsx` | Segments and Cash Flow (inputs) -> Margins & Mix (formulas) -> FY2026 Estimate (yellow drivers per segment) |
| `sql/analysis.sql` | Margin trend, share of sales vs profit (window SUM), retail turnaround, YoY growth, product-line mix, capex intensity, segment tie-out control |
| `python/build.py` | Rebuilds every chart, SQL output and the Excel model |
| `outputs/` | SQL results and the FY2026 run-rate estimate |
| `INTERVIEW_NOTES.md` | How to explain the project in 60 seconds |

## Controls

- North America + International + AWS equals consolidated net sales and operating income for every period. Zero difference.
- Excel, SQL and Python give the same numbers. The Excel file is recalculated in Excel before publishing, with no formula errors.

## Reproduce

```bash
pip install pandas openpyxl matplotlib duckdb
python python/build.py
```

## Sources and disclaimer

Amazon results releases: [Q4 and FY2023](https://ir.aboutamazon.com/news-release/news-release-details/2024/Amazon-com-Announces-Fourth-Quarter-Results/default.aspx), [Q4 and FY2025](https://ir.aboutamazon.com/news-release/news-release-details/2026/Amazon-com-Announces-Fourth-Quarter-Results/default.aspx), [Q3 2026](https://ir.aboutamazon.com/news-release/news-release-details/2026/Amazon-com-Announces-Third-Quarter-Results/default.aspx), read on 29 Nov 2026. Free cash flow is as Amazon reports it: operating cash flow minus capex net of proceeds and incentives.

Independent analysis of public data by [Ritik Srivastava](https://github.com/ritik21sr-ux) for learning and portfolio purposes. It is not investment advice and is not affiliated with or endorsed by Amazon.
