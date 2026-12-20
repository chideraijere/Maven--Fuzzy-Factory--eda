# %% [markdown]
# # Maven Fuzzy Factory: E-commerce Sales and Customer Behaviour EDA
# **AnalystLab Africa Experience Lab, Week 2, Track 2 (Data Science)**
#
# Set `DATA_DIR` below to the folder holding the six CSV files, then run all cells.

# %%
import os, warnings
import numpy as np, pandas as pd
import matplotlib.pyplot as plt, seaborn as sns
from scipy import stats
warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid", palette="deep")
pd.set_option("display.float_format", lambda x: f"{x:,.2f}")

try:
    display
except NameError:                      # running as a plain script
    display = print
DATA_DIR = os.environ.get("DATA_DIR", "data")      # folder with the CSVs
FIG_DIR = os.environ.get("FIG_DIR", "figures")
TAB_DIR = os.environ.get("TAB_DIR", "tables")
os.makedirs(FIG_DIR, exist_ok=True); os.makedirs(TAB_DIR, exist_ok=True)
stats_out = {}

def save(fig, name):
    fig.tight_layout(); fig.savefig(f"{FIG_DIR}/{name}.png", dpi=150); plt.show()

# %% [markdown]
# ## Task 1: Data exploration
# ### 1.1 Load the datasets

# %%
def load(*names):
    for n in names:
        p = os.path.join(DATA_DIR, n)
        if os.path.exists(p):
            return pd.read_csv(p)
    raise FileNotFoundError(f"None of {names} found in {DATA_DIR}")

sessions  = load("website_sessions.csv", "website_sessions_1.csv")
pageviews = load("website_pageviews.csv", "website_pageviews_1.csv")
orders    = load("orders_mav.csv", "orders.csv")
items     = load("order_items.csv")
refunds   = load("order_item_refunds.csv")
products  = load("products.csv")
tables = {"sessions": sessions, "pageviews": pageviews, "orders": orders,
          "order_items": items, "refunds": refunds, "products": products}

# %% [markdown]
# ### 1.2 Shape, columns and data types

# %%
for name, df in tables.items():
    print(f"\n=== {name}: {df.shape[0]:,} rows x {df.shape[1]} columns")
    print(df.dtypes.to_string())

# %% [markdown]
# ### 1.3 Missing values and duplicates

# %%
summary = pd.DataFrame({
    n: {"rows": len(d), "duplicate_rows": int(d.duplicated().sum()),
        "columns_with_nulls": int((d.isna().sum() > 0).sum()),
        "total_nulls": int(d.isna().sum().sum())}
    for n, d in tables.items()}).T
display(summary)
for n, d in tables.items():
    nulls = d.isna().sum()
    nulls = nulls[nulls > 0]
    if len(nulls):
        print(f"\n{n}: null counts\n{nulls.to_string()}")

# %% [markdown]
# Nulls in `utm_source`, `utm_campaign`, `utm_content` and `http_referer` are **meaningful**:
# a session with no UTM source and no referer is **direct** traffic, and a session with a referer but no UTM
# is **organic search**. They are labelled, not dropped.

# %% [markdown]
# ### 1.4 Relationships between the datasets
# - `sessions.website_session_id` is the key; `pageviews.website_session_id` and `orders.website_session_id` are foreign keys
# - `orders.order_id` is the key; `order_items.order_id` and `refunds.order_id` are foreign keys
# - `order_items.order_item_id` is the key; `refunds.order_item_id` is a foreign key
# - `products.product_id` is the key; `order_items.product_id` and `orders.primary_product_id` are foreign keys

# %%
checks = {
 "sessions.website_session_id unique": sessions.website_session_id.is_unique,
 "orders.order_id unique": orders.order_id.is_unique,
 "order_items.order_item_id unique": items.order_item_id.is_unique,
 "products.product_id unique": products.product_id.is_unique,
 "orders -> sessions (orphans)": int((~orders.website_session_id.isin(sessions.website_session_id)).sum()),
 "pageviews -> sessions (orphans)": int((~pageviews.website_session_id.isin(sessions.website_session_id)).sum()),
 "order_items -> orders (orphans)": int((~items.order_id.isin(orders.order_id)).sum()),
 "order_items -> products (orphans)": int((~items.product_id.isin(products.product_id)).sum()),
 "refunds -> order_items (orphans)": int((~refunds.order_item_id.isin(items.order_item_id)).sum()),
}
for k, v in checks.items(): print(f"{k:40s} {v}")

# %% [markdown]
# ### 1.5 Clean and prepare

# %%
for d in (sessions, pageviews, orders, items, refunds, products):
    d["created_at"] = pd.to_datetime(d["created_at"])
for d in tables.values():
    d.drop_duplicates(inplace=True)

camp = sessions.utm_campaign.fillna("n/a")
sessions["channel"] = np.select(
    [sessions.utm_source.isna() & sessions.http_referer.isna(),
     sessions.utm_source.isna() & sessions.http_referer.notna()],
    ["direct", "organic search"],
    default=sessions.utm_source.fillna("") + " / " + camp)
sessions["utm_source"] = sessions["utm_source"].fillna("(none)")
sessions["traffic_type"] = np.where(sessions.is_repeat_session == 1, "returning", "new")
sessions["month"] = sessions.created_at.dt.to_period("M").dt.to_timestamp()

orders["month"] = orders.created_at.dt.to_period("M").dt.to_timestamp()
orders["hour"] = orders.created_at.dt.hour
orders["weekday"] = orders.created_at.dt.day_name()

# one master table: every session flagged converted or not, with order info
sess = sessions.merge(orders[["website_session_id", "order_id", "price_usd", "items_purchased"]],
                      on="website_session_id", how="left")
sess["converted"] = sess.order_id.notna().astype(int)

# order items with product names and refund flag
it = items.merge(products[["product_id", "product_name"]], on="product_id", how="left")
it = it.merge(refunds[["order_item_id", "refund_amount_usd"]], on="order_item_id", how="left")
it["refunded"] = it.refund_amount_usd.notna().astype(int)
it["refund_amount_usd"] = it.refund_amount_usd.fillna(0)
print("Prepared:", sess.shape, it.shape, orders.shape)

# %% [markdown]
# ## Task 2: Exploratory data analysis
# ### Headline KPIs

# %%
total_orders = orders.order_id.nunique()
total_revenue = orders.price_usd.sum()
total_sessions = sessions.website_session_id.nunique()
conv_rate = total_orders / total_sessions
aov = orders.price_usd.mean()
refund_n, refund_v = len(refunds), refunds.refund_amount_usd.sum()
kpi = pd.Series({"Sessions": total_sessions, "Orders": total_orders, "Revenue (USD)": total_revenue,
                 "Conversion rate": conv_rate, "Avg order value (USD)": aov,
                 "Refunded items": refund_n, "Refund value (USD)": refund_v,
                 "Refund value as % of revenue": refund_v / total_revenue})
print(kpi.drop(["Conversion rate", "Refund value as % of revenue"]).map("{:,.2f}".format).to_string())
print(f"Conversion rate: {conv_rate:.2%}\nRefund value as % of revenue: {refund_v / total_revenue:.2%}")

# %% [markdown]
# ### Q1. How does revenue change over time?

# %%
monthly = (orders.groupby("month").agg(orders=("order_id", "nunique"), revenue=("price_usd", "sum"))
           .join(sessions.groupby("month").website_session_id.nunique().rename("sessions")))
monthly["conv_rate"] = monthly.orders / monthly.sessions
monthly["aov"] = monthly.revenue / monthly.orders
monthly["conv_rate_pct"] = monthly.conv_rate * 100
monthly["revenue_mom_pct"] = monthly.revenue.pct_change() * 100
display(monthly[["sessions", "orders", "revenue", "conv_rate_pct", "aov", "revenue_mom_pct"]].tail(12))

fig, ax = plt.subplots(figsize=(11, 4.5))
ax.plot(monthly.index, monthly.revenue, marker="o", ms=3)
ax.set(title="Monthly revenue (USD)", xlabel="", ylabel="Revenue")
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"${v:,.0f}"))
save(fig, "01_monthly_revenue")

# %% [markdown]
# ### Q2. Which products generate the highest sales?

# %%
prod = (it.groupby("product_name").agg(units=("order_item_id", "count"), revenue=("price_usd", "sum"),
        refunded_units=("refunded", "sum"), refund_value=("refund_amount_usd", "sum"))
        .sort_values("revenue", ascending=False))
prod["revenue_share_pct"] = prod.revenue / prod.revenue.sum() * 100
prod["refund_rate_pct"] = prod.refunded_units / prod.units * 100
display(prod)

fig, ax = plt.subplots(figsize=(9, 4))
sns.barplot(x=prod.revenue, y=prod.index, ax=ax, color="#3b82a0")
ax.set(title="Revenue by product (USD)", xlabel="Revenue", ylabel="")
save(fig, "02_revenue_by_product")

# %% [markdown]
# ### Q3. Patterns in customer purchasing behaviour

# %%
print("Items per order:\n", orders.items_purchased.value_counts(normalize=True).sort_index().mul(100).round(1).to_string())
print("\nPrimary-item mix (% of orders):\n",
      orders.merge(products, left_on="primary_product_id", right_on="product_id")
      .product_name.value_counts(normalize=True).mul(100).round(1).to_string())
cross = it[it.is_primary_item == 0].product_name.value_counts().head(5)
print("\nMost common add-on (cross-sell) products:\n", cross.to_string())

order_user = orders.merge(sessions[["website_session_id", "is_repeat_session"]], on="website_session_id")
print("\nOrders from returning sessions: %.1f%%" % (order_user.is_repeat_session.mean() * 100))

wk = orders.groupby("weekday").size().reindex(["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"])
hr = orders.groupby("hour").size()
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
wk.plot.bar(ax=axes[0], color="#3b82a0", title="Orders by weekday")
hr.plot.bar(ax=axes[1], color="#d98c3f", title="Orders by hour of day")
save(fig, "03_purchase_timing")

# %% [markdown]
# ### Q4. Which marketing channels attract the most sessions?

# %%
ch = (sess.groupby("channel").agg(sessions=("website_session_id", "count"), orders=("converted", "sum")))
ch["share_pct"] = ch.sessions / ch.sessions.sum() * 100
ch["conv_rate_pct"] = ch.orders / ch.sessions * 100
ch = ch.sort_values("sessions", ascending=False)
display(ch)

fig, ax = plt.subplots(figsize=(9, 4.5))
sns.barplot(x=ch.sessions, y=ch.index, ax=ax, color="#3b82a0")
ax.set(title="Sessions by marketing channel", xlabel="Sessions", ylabel="")
save(fig, "04_sessions_by_channel")

# %% [markdown]
# ### Q5. Mobile vs desktop traffic

# %%
dev = sess.groupby("device_type").agg(sessions=("website_session_id", "count"), orders=("converted", "sum"))
dev["share_pct"] = dev.sessions / dev.sessions.sum() * 100
dev["conv_rate_pct"] = dev.orders / dev.sessions * 100
display(dev)

dm = sess.groupby(["month", "device_type"]).size().unstack(fill_value=0)
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
dm.plot(ax=axes[0], title="Monthly sessions by device")
dev.conv_rate_pct.plot.bar(ax=axes[1], color=["#3b82a0", "#d98c3f"], title="Conversion rate by device (%)", rot=0)
save(fig, "05_device_comparison")

# %% [markdown]
# ### Q6. What proportion of sessions result in orders?

# %%
print(f"Overall session-to-order conversion: {conv_rate:.2%}")
fig, ax = plt.subplots(figsize=(11, 4))
ax.plot(monthly.index, monthly.conv_rate * 100, marker="o", ms=3, color="#2a9d8f")
ax.set(title="Monthly session-to-order conversion rate (%)", ylabel="%")
save(fig, "06_conversion_trend")

# %% [markdown]
# ### Q7. Which products have the highest refund activity?

# %%
display(prod[["units", "refunded_units", "refund_rate_pct", "refund_value"]].sort_values("refund_rate_pct", ascending=False))
fig, ax = plt.subplots(figsize=(9, 4))
sns.barplot(x=prod.refund_rate_pct.sort_values(ascending=False), y=prod.refund_rate_pct.sort_values(ascending=False).index,
            ax=ax, color="#c0504d")
ax.set(title="Refund rate by product (% of units sold)", xlabel="%", ylabel="")
save(fig, "07_refund_rate_by_product")

# %% [markdown]
# ### Q8. New vs returning sessions

# %%
nr = sess.groupby("traffic_type").agg(sessions=("website_session_id", "count"), orders=("converted", "sum"),
                                       revenue=("price_usd", "sum"))
nr["conv_rate_pct"] = nr.orders / nr.sessions * 100
nr["rev_per_session"] = nr.revenue / nr.sessions
nr["aov"] = nr.revenue / nr.orders
display(nr)
fig, axes = plt.subplots(1, 2, figsize=(10, 4))
nr.conv_rate_pct.plot.bar(ax=axes[0], color=["#d98c3f", "#3b82a0"], title="Conversion rate (%)", rot=0)
nr.rev_per_session.plot.bar(ax=axes[1], color=["#d98c3f", "#3b82a0"], title="Revenue per session (USD)", rot=0)
save(fig, "08_new_vs_returning")

# %% [markdown]
# ### Extra: on-site behaviour from pageviews (landing pages, bounce, checkout funnel)
# Note: converting sessions must pass through the cart, shipping, billing and thank-you pages, so raw
# "pages viewed" is mechanically tied to conversion. The analysis below therefore looks at landing pages and funnel steps instead.

# %%
pv_sorted = pageviews.sort_values(["website_session_id", "website_pageview_id"])
pv_count = pv_sorted.groupby("website_session_id").size().rename("pageviews")
landing = pv_sorted.groupby("website_session_id").pageview_url.first().rename("landing_page")
sess = sess.merge(pv_count, on="website_session_id", how="left").merge(landing, on="website_session_id", how="left")
sess["bounced"] = (sess.pageviews == 1).astype(int)
print(f"Bounce rate (single-page sessions): {sess.bounced.mean():.1%}")

lp = (sess.groupby("landing_page").agg(sessions=("website_session_id", "count"), conv_rate_pct=("converted", lambda x: x.mean() * 100),
      bounce_rate_pct=("bounced", lambda x: x.mean() * 100)).sort_values("sessions", ascending=False))
lp["first_seen"] = sess.groupby("landing_page").created_at.min().dt.date
lp["last_seen"] = sess.groupby("landing_page").created_at.max().dt.date
display(lp)

# checkout funnel: share of sessions reaching each step, overall and by device
steps = {
    "Products page": pageviews.pageview_url == "/products",
    "Product detail page": pageviews.pageview_url.str.startswith("/the-"),
    "Cart": pageviews.pageview_url == "/cart",
    "Shipping": pageviews.pageview_url == "/shipping",
    "Billing": pageviews.pageview_url.isin(["/billing", "/billing-2"]),
    "Order placed": pageviews.pageview_url == "/thank-you-for-your-order",
}
for name, mask in steps.items():
    sess[name] = sess.website_session_id.isin(pageviews.loc[mask, "website_session_id"].unique())
funnel = sess[list(steps)].mean().mul(100).to_frame("all_sessions_pct")
funnel = funnel.join(sess.groupby("device_type")[list(steps)].mean().mul(100).T)
funnel["step_conv_pct"] = funnel.all_sessions_pct / funnel.all_sessions_pct.shift(1) * 100
for d in ("desktop", "mobile"):
    funnel[f"{d}_step_conv_pct"] = funnel[d] / funnel[d].shift(1) * 100
display(funnel)

fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.5))
funnel[["desktop", "mobile"]].plot.bar(ax=axes[0], title="% of sessions reaching each funnel step")
axes[0].set_xticklabels(funnel.index, rotation=30, ha="right")
axes[0].set_xlabel("")
lp_plot = lp[lp.sessions > 1000].sort_values("conv_rate_pct")
lp_plot.conv_rate_pct.plot.barh(ax=axes[1], color="#3b82a0", title="Conversion rate by landing page (%)")
axes[1].set_ylabel("")
save(fig, "11_funnel_and_landing_pages")

# %% [markdown]
# ## Task 3: Statistical analysis
# ### 3.1 Descriptive statistics

# %%
display(orders[["price_usd", "items_purchased"]].describe())
display(monthly[["sessions", "orders", "revenue", "aov", "conv_rate"]].describe())
stats_out.update(aov_skew=float(orders.price_usd.skew()), aov_median=float(orders.price_usd.median()), aov_mean=float(aov))
print("AOV skewness: %.2f | median %.2f | mean %.2f" % (orders.price_usd.skew(), orders.price_usd.median(), aov))

# %% [markdown]
# ### 3.2 Relationship between website traffic and orders

# %%
r, p = stats.pearsonr(monthly.sessions, monthly.orders)
rho, p2 = stats.spearmanr(monthly.sessions, monthly.orders)
stats_out.update(pearson_r=r, pearson_p=p, spearman_rho=rho, spearman_p=p2)
print(f"Monthly sessions vs orders: Pearson r={r:.3f} (p={p:.2g}), Spearman rho={rho:.3f} (p={p2:.2g})")
fig, ax = plt.subplots(figsize=(6.5, 5))
sns.regplot(x="sessions", y="orders", data=monthly, ax=ax, scatter_kws={"s": 25})
ax.set(title=f"Monthly sessions vs orders (r = {r:.2f})")
save(fig, "09_sessions_vs_orders")

# %% [markdown]
# ### 3.3 Compare sales performance across periods

# %%
monthly["year"] = monthly.index.year
yearly = monthly.groupby("year").agg(sessions=("sessions", "sum"), orders=("orders", "sum"),
                                     revenue=("revenue", "sum"), months=("revenue", "size"))
yearly["revenue_growth_pct"] = yearly.revenue.pct_change() * 100
yearly.loc[yearly.months < 12, "revenue_growth_pct"] = np.nan   # partial years are not comparable
yearly.loc[yearly.months.shift(1) < 12, "revenue_growth_pct"] = np.nan
yearly["conv_rate_pct"] = yearly.orders / yearly.sessions * 100
display(yearly)

full = yearly[yearly.months == 12].index
if len(full) >= 2:
    a, b = full[0], full[-1]
    t, pt = stats.mannwhitneyu(monthly[monthly.year == a].revenue, monthly[monthly.year == b].revenue)
    stats_out.update(mw_years=[int(a), int(b)], mw_u=float(t), mw_p=float(pt))
    print(f"Mann-Whitney U on monthly revenue, {a} vs {b}: U={t:.1f}, p={pt:.3g}")

mid = monthly.index[len(monthly) // 2]
h1, h2 = monthly[monthly.index < mid].conv_rate, monthly[monthly.index >= mid].conv_rate
t, pt = stats.ttest_ind(h1, h2, equal_var=False)
stats_out.update(welch_t=float(t), welch_p=float(pt))
print(f"Welch t-test, monthly conversion rate first vs second half of the data: t={t:.2f}, p={pt:.3g}")

# chi-square tests on conversion
for col in ("device_type", "traffic_type"):
    ct = pd.crosstab(sess[col], sess.converted)
    chi, pc, _, _ = stats.chi2_contingency(ct)
    stats_out[f"chi2_{col}"] = [float(chi), float(pc)]
    print(f"Conversion vs {col}: chi2={chi:.1f}, p={pc:.3g}")

# %% [markdown]
# ### 3.4 Product sales vs refunds

# %%
rr, rp = stats.spearmanr(prod.units, prod.refunded_units) if len(prod) > 2 else (np.nan, np.nan)
stats_out.update(prod_spearman=float(rr), prod_spearman_p=float(rp))
print(f"Units sold vs refunded units across {len(prod)} products: Spearman rho={rr:.2f}, p={rp:.3g}")
print("Note: with only a handful of products this correlation is indicative, not conclusive.")
fig, ax = plt.subplots(figsize=(6.5, 5))
sns.scatterplot(x="units", y="refunded_units", data=prod.reset_index(), s=120, ax=ax)
for n, row in prod.iterrows():
    ax.annotate(n[:22], (row.units, row.refunded_units), textcoords="offset points", xytext=(6, 4), fontsize=8)
ax.set(title="Units sold vs units refunded, by product")
save(fig, "10_sales_vs_refunds")

# %% [markdown]
# ## Task 4: Interpretation and recommendations
# The figures below are computed from the data, so the text updates with the dataset.

# %%
core = monthly.iloc[1:-1]   # first and last months are partial (data runs 19 Mar 2012 to 19 Mar 2015)
best_m, worst_m = core.revenue.idxmax(), core.revenue.idxmin()
full = yearly[yearly.months == 12]
yoy = (full.revenue.iloc[-1] / full.revenue.iloc[-2] - 1) * 100
top_prod = prod.index[0]
prim_share = (orders.primary_product_id == products.set_index("product_name").loc[top_prod, "product_id"]).mean() * 100
big = ch[ch.sessions >= 5000]
top_ch = ch.index[0]; best_ch, worst_ch = big.conv_rate_pct.idxmax(), big.conv_rate_pct.idxmin()
hi_ref = prod.refund_rate_pct.idxmax(); top_ref_val = prod.refund_value.idxmax()
d_best = dev.conv_rate_pct.idxmax(); d_worst = dev.conv_rate_pct.idxmin()
gap = (funnel.desktop_step_conv_pct - funnel.mobile_step_conv_pct).dropna()
ws = gap.idxmax()
big_lp = lp[lp.sessions > 5000]
lp_best, lp_worst = big_lp.conv_rate_pct.idxmax(), big_lp.conv_rate_pct.idxmin()
ret = nr.loc["returning"]; new = nr.loc["new"]
ndec = monthly[monthly.index.month.isin([11, 12])].revenue.sum() / monthly[monthly.index.year.isin(full.index)].revenue.sum() * 100
insights = [
 f"1. Revenue grew strongly: ${total_revenue:,.0f} from {total_orders:,} orders (AOV ${aov:,.2f}), with {full.index[-1]} revenue "
 f"{yoy:+.0f}% on {full.index[-2]}. Peak month was {best_m:%b %Y} (${core.revenue.max():,.0f}) and the weakest full month {worst_m:%b %Y} "
 f"(${core.revenue.min():,.0f}). Action: set targets against this growth curve and fund the Q4 peak early.",
 f"2. Seasonality is strong: November and December carry {ndec:.0f}% of revenue across the two full years. "
 f"Action: build stock, support capacity and campaign budgets ahead of October.",
 f"3. {top_prod} generates {prod.revenue_share_pct.iloc[0]:.1f}% of item revenue and is the primary item in {prim_share:.0f}% of orders; "
 f"{cross.index[0]} is the most common add-on. Action: bundle the top add-on with the flagship at checkout to lift AOV.",
 f"4. '{top_ch}' supplies {ch.share_pct.iloc[0]:.1f}% of sessions at {ch.conv_rate_pct.iloc[0]:.2f}% conversion, so the business depends heavily on one paid channel. "
 f"'{best_ch}' converts best ({big.conv_rate_pct.max():.2f}%) while '{worst_ch}' converts worst ({big.conv_rate_pct.min():.2f}%). "
 f"Action: move budget from the weakest channels towards high-intent brand and organic traffic and reduce single-channel risk.",
 f"5. Desktop converts at {dev.conv_rate_pct.max():.2f}% vs {dev.conv_rate_pct.min():.2f}% on mobile ({dev.conv_rate_pct.max() / dev.conv_rate_pct.min():.1f}x gap) "
 f"although mobile is {dev.share_pct.get('mobile', 0):.0f}% of traffic. The biggest mobile drop-off is at '{ws}' (step conversion {funnel.loc[ws, 'mobile_step_conv_pct']:.0f}% vs {funnel.loc[ws, 'desktop_step_conv_pct']:.0f}% on desktop). "
 f"Action: fix that step of the mobile journey first, and review mobile bids until conversion improves.",
 f"6. Landing pages differ a lot: {lp_best} converts at {big_lp.conv_rate_pct.max():.2f}% vs {lp_worst} at {big_lp.conv_rate_pct.min():.2f}% "
 f"(bounce {big_lp.loc[lp_worst, 'bounce_rate_pct']:.0f}%). Landing pages were launched at different dates, so this is directional. Action: send more traffic to the best performer and keep testing.",
 f"7. Refunds total ${refund_v:,.0f} ({refund_v / total_revenue:.1%} of revenue). {hi_ref} has the highest refund rate ({prod.refund_rate_pct.max():.1f}%), "
 f"and {top_ref_val} accounts for the most refunded value (${prod.refund_value.max():,.0f}). Returning sessions convert at {ret.conv_rate_pct:.2f}% vs {new.conv_rate_pct:.2f}% for new visitors. "
 f"Action: investigate product quality or expectation gaps behind refunds and invest in retention.",
]
print("\n".join(insights))
with open("insights.md", "w") as f:
    f.write("# Business insights and recommendations\n\n" + "\n\n".join(insights) + "\n")

# %% [markdown]
# ### Save result tables for the report

# %%
import json
for name, tbl in {"kpi": kpi, "monthly": monthly, "yearly": yearly, "products": prod, "channels": ch, "devices": dev,
                  "new_vs_returning": nr, "landing_pages": lp, "funnel": funnel, "weekday": wk, "hour": hr,
                  "addons": cross, "data_quality": summary}.items():
    tbl.to_csv(f"{TAB_DIR}/{name}.csv")
json.dump(stats_out, open(f"{TAB_DIR}/stats.json", "w"), indent=2)
print("Saved", len(os.listdir(TAB_DIR)), "files to", TAB_DIR)
