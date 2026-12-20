# Online Retail Sales Analysis

An end-to-end analysis of one year of transactions from a UK-based online gift retailer, built with Python. The project cleans messy transaction data, measures revenue, products, countries, customers and timing, and ends with clear business recommendations.

![Dashboard](images/dashboard.png)

## Business questions

1. How much revenue was made, and how did it change month to month?
2. Which products drive revenue?
3. Which countries buy the most?
4. How dependent is the business on its top customers?
5. When do customers buy (day and hour)?
6. How much is lost to returns and cancellations?

## Key findings

| Metric | Value |
|---|---|
| Net revenue (sales minus returns) | £9.77M |
| Orders / identified customers | 19,773 / 4,334 |
| Average order value | £518 (median £302) |
| Return rate | 4.6% of gross sales |
| Share of revenue from the UK | 84.8% |
| Share of revenue from September to November | 36% |
| Top 20% of customers' share of revenue | about 74% |

1. **Revenue is strongly seasonal.** November was about 2.3 times an average month from January to August.
2. **The UK is the business**, but international orders are larger on average (about £813 vs £487).
3. **A small group of customers carries the revenue**, while 65% of customers order more than once.
4. **Sales follow office hours.** 74% of sales happen between 10:00 and 15:59, and there are no Saturday transactions.
5. **No single product dominates.** The top 10 products make only 8.2% of revenue across about 3,800 products.

Full write-up with charts: [`reports/Online_Retail_Sales_Report.pdf`](reports/Online_Retail_Sales_Report.pdf)

## A data quality lesson

Two single orders (80,995 paper craft birds and 74,215 storage jars) were placed and then cancelled in full. A naive analysis that ignores cancellations ranks these as the top product and makes their buyers the top customers. This project separates **sales** from **returns** and ranks everything by **net revenue** to avoid that mistake.

## How the data was cleaned

| Step | Rule |
|---|---|
| 1 | Trim spaces and quotes, parse dates |
| 2 | Remove 5,268 exact duplicate rows |
| 3 | Remove postage, fees and manual adjustments (not products) |
| 4 | Use one description per product code |
| 5 | Split into sales (positive quantity and price) and returns (cancelled invoices starting with "C") |
| 6 | Remove zero-price rows and stock write-offs that are not real sales |

About 25% of sales lines have no `CustomerID`, so customer-level results cover identified customers only. The cleaning logic lives in [`src/retail_utils.py`](src/retail_utils.py).

## Repository structure

```
online-retail-sales-analysis/
├── README.md
├── requirements.txt
├── LICENSE
├── data/
│   └── README.md                       # how to get the dataset (not stored here)
├── src/
│   └── retail_utils.py                 # cleaning functions
├── notebooks/
│   └── online_retail_analysis.ipynb    # full analysis with charts
├── images/                             # charts used in the notebook and README
└── reports/
    ├── Online_Retail_Sales_Report.pdf  # professional summary report
    └── summary_metrics.csv
```

## How to run it

1. Clone the repository and install the requirements:
   ```bash
   git clone https://github.com/<your-username>/online-retail-sales-analysis.git
   cd online-retail-sales-analysis
   pip install -r requirements.txt
   ```
2. Download the dataset and save it as `data/Online_Retail.csv` (see [`data/README.md`](data/README.md)).
3. Open `notebooks/online_retail_analysis.ipynb` in Jupyter and choose **Kernel > Restart & Run All**.

## Tools

Python, pandas, matplotlib, seaborn, Jupyter Notebook.

## Limitations

- December 2011 contains only 9 days of data, so it should not be compared with other months.
- One year of data cannot confirm that the seasonal pattern repeats every year.
- Cancelled invoices cannot always be matched to the original order, so returns are netted by product and month.
- There is no cost data, so the analysis covers revenue, not profit.

## Data source

[UCI Machine Learning Repository: Online Retail dataset](https://archive.ics.uci.edu/dataset/352/online+retail) (Chen, D., 2015). Transactions from 1 December 2010 to 9 December 2011.

## Author

**Ijere Rita Chidera**, Data Analyst
