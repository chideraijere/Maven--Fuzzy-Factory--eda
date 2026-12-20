# Maven Fuzzy Factory: E-commerce Sales and Customer Behaviour EDA

**AnalystLab Africa Experience Lab, Week 2, Track 2 (Data Science)** | Ijere Rita Chidera | #AnalystLabAfrica

Exploratory data analysis of an online toy store's website traffic, orders, products and refunds (19 Mar 2012 to 19 Mar 2015) using Python, pandas, matplotlib, seaborn and SciPy.

## Headline numbers

| Metric | Value |
|---|---|
| Website sessions | 472,871 |
| Orders | 32,313 |
| Revenue | $1,938,510 |
| Session-to-order conversion | 6.83% |
| Average order value | $59.99 |
| Refunds | 1,731 items, $85,339 (4.4% of revenue) |

## Key insights

- Revenue grew strongly: $1,938,510 from 32,313 orders (AOV $59.99), with 2014 revenue +174% on 2013. Peak month was Dec 2014 ($144,823) and the weakest full month Apr 2012 ($4,949). Action: set targets against this growth curve and fund the Q4 peak early.
- Seasonality is strong: November and December carry 30% of revenue across the two full years. Action: build stock, support capacity and campaign budgets ahead of October.
- The Original Mr. Fuzzy generates 62.5% of item revenue and is the primary item in 74% of orders; The Hudson River Mini bear is the most common add-on. Action: bundle the top add-on with the flagship at checkout to lift AOV.
- 'gsearch / nonbrand' supplies 59.8% of sessions at 6.66% conversion, so the business depends heavily on one paid channel. 'bsearch / brand' converts best (8.86%) while 'socialbook / pilot' converts worst (1.08%). Action: move budget from the weakest channels towards high-intent brand and organic traffic and reduce single-channel risk.
- Desktop converts at 8.50% vs 3.09% on mobile (2.8x gap) although mobile is 31% of traffic. The biggest mobile drop-off is at 'Product detail page' (step conversion 68% vs 85% on desktop). Action: fix that step of the mobile journey first, and review mobile bids until conversion improves.
- Landing pages differ a lot: /lander-5 converts at 10.17% vs /lander-3 at 3.39% (bounce 50%). Landing pages were launched at different dates, so this is directional. Action: send more traffic to the best performer and keep testing.
- Refunds total $85,339 (4.4% of revenue). The Birthday Sugar Panda has the highest refund rate (6.0%), and The Original Mr. Fuzzy accounts for the most refunded value ($61,838). Returning sessions convert at 7.83% vs 6.64% for new visitors. Action: investigate product quality or expectation gaps behind refunds and invest in retention.

## What is in this repo

| Path | Contents |
|---|---|
| `Track2_EDA_Maven_Fuzzy_Factory.ipynb` | Full notebook with outputs (data exploration, 8 EDA questions, statistics, insights) |
| `track2_eda.py` | The same analysis as a Python script |
| `build_report.py` | Builds the PDF report from the saved tables and figures |
| `reports/EDA_Report.pdf` | EDA report |
| `figures/` | 11 charts (PNG) |
| `tables/` | Result tables (CSV) and test statistics (JSON) |
| `insights.md` | Business insights and recommendations |
| `docs/` | Video script and social post drafts |
| `data/` | Put the CSV files here (see `data/README.md`) |

## How the assignment tasks are covered

- **Task 1, data exploration:** load six tables, shapes and dtypes, nulls and duplicates, key and orphan checks, cleaning, session-level master table.
- **Task 2, EDA:** revenue over time, top products, purchasing patterns, marketing channels, mobile vs desktop, conversion, refunds by product, new vs returning sessions. Extra: landing pages and the checkout funnel by device.
- **Task 3, statistics:** descriptive statistics, sessions vs orders correlation, period comparisons (Mann-Whitney, Welch t-test), chi-square tests, sales vs refunds, 11 visualisations.
- **Task 4, interpretation:** seven evidence-based insights with recommendations.

## Run it

```bash
pip install -r requirements.txt
# add the CSVs to data/
jupyter notebook Track2_EDA_Maven_Fuzzy_Factory.ipynb     # Run All
# or
python track2_eda.py && python build_report.py
```

## Notes and limitations

- The first and last calendar months are partial and are excluded when naming peak and lowest months; only 2013 and 2014 are full years.
- Missing UTM values are meaningful (direct and organic traffic), so they are labelled rather than dropped.
- Landing-page and channel comparisons are observational, not controlled experiments.
- Only four products exist, so product-level correlations are indicative only.
