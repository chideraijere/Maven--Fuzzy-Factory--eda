"""Builds reports/EDA_Report.pdf from the saved tables, figures and insights (run track2_eda.py first)."""
import json, os
import pandas as pd
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, Table, TableStyle, PageBreak, KeepTogether

T, F = "tables", "figures"
OUT = os.environ.get("REPORT_OUT", "reports/EDA_Report.pdf")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
rd = lambda n, **k: pd.read_csv(f"{T}/{n}.csv", **k)
kpi = rd("kpi", index_col=0).iloc[:, 0]
monthly = rd("monthly", index_col=0, parse_dates=True); yearly = rd("yearly", index_col=0)
prod = rd("products", index_col=0); ch = rd("channels", index_col=0); dev = rd("devices", index_col=0)
nr = rd("new_vs_returning", index_col=0); lp = rd("landing_pages", index_col=0); fun = rd("funnel", index_col=0)
wk = rd("weekday", index_col=0).iloc[:, 0]; hr = rd("hour", index_col=0).iloc[:, 0]; add = rd("addons", index_col=0).iloc[:, 0]
dq = rd("data_quality", index_col=0)
st = json.load(open(f"{T}/stats.json"))
insights = [l for l in open("insights.md").read().split("\n") if l[:2] in [f"{i}." for i in range(1, 10)]]

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontSize=15, textColor=colors.HexColor("#1f3b57"), spaceBefore=10, spaceAfter=6)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontSize=12, textColor=colors.HexColor("#1f3b57"), spaceBefore=8, spaceAfter=4, keepWithNext=1)
B = ParagraphStyle("B", parent=ss["BodyText"], fontSize=10, leading=14, spaceAfter=5)
S = ParagraphStyle("S", parent=B, fontSize=8.5, leading=11, textColor=colors.HexColor("#555555"))
P = lambda t, st_=B: Paragraph(t, st_)
usd = lambda v: f"${v:,.0f}"

def fig(name, width=16.5 * cm, cap=None):
    w, h = Image.open(f"{F}/{name}.png").size
    items = [RLImage(f"{F}/{name}.png", width=width, height=width * h / w)]
    if cap: items.append(P(cap, S))
    return KeepTogether(items)

def table(df, colw=None, fs=8):
    data = [list(df.columns)] + df.values.tolist()
    t = Table(data, colWidths=colw, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b57")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), fs), ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f5f8")]), ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return t

story = []
# ---- cover / summary
story += [Spacer(1, 2 * cm), P("Maven Fuzzy Factory", ParagraphStyle("t0", parent=H1, fontSize=24)),
          P("E-commerce Sales and Customer Behaviour: Exploratory Data Analysis", ParagraphStyle("t1", parent=H1, fontSize=15)),
          P("AnalystLab Africa Experience Lab, Week 2, Track 2 (Data Science)<br/>Prepared by Ijere Rita Chidera", B), Spacer(1, 0.6 * cm)]
story += [P("Executive summary", H1),
 P(f"Maven Fuzzy Factory sold {kpi['Orders']:,.0f} orders worth {usd(kpi['Revenue (USD)'])} from {kpi['Sessions']:,.0f} website sessions between "
   f"19 March 2012 and 19 March 2015. Overall {kpi['Conversion rate']:.2%} of sessions ended in an order, the average order value was "
   f"${kpi['Avg order value (USD)']:.2f}, and {usd(kpi['Refund value (USD)'])} ({kpi['Refund value as % of revenue']:.1%} of revenue) was refunded."),
 P("The business grew quickly and improved its conversion rate over time. The main opportunities are the mobile experience, over-reliance on a single paid "
   "search channel, landing-page testing, cross-selling, and the refund rate on the two highest-volume products. The seven insights are listed in Section 4.")]
kp = pd.DataFrame({"Metric": ["Sessions", "Orders", "Revenue", "Conversion rate", "Avg order value", "Refunded items", "Refund value"],
    "Value": [f"{kpi['Sessions']:,.0f}", f"{kpi['Orders']:,.0f}", usd(kpi['Revenue (USD)']), f"{kpi['Conversion rate']:.2%}",
              f"${kpi['Avg order value (USD)']:.2f}", f"{kpi['Refunded items']:,.0f}", usd(kpi['Refund value (USD)'])]})
story += [Spacer(1, 4), table(kp, [6 * cm, 4 * cm], 9)]

# ---- 1 data
story += [PageBreak(), P("1. Data exploration and preparation", H1),
 P("Six tables were loaded with pandas: website sessions, website pageviews, orders, order items, order item refunds and products. "
   "Field meanings were taken from the supplied data dictionary.")]
d = dq.reset_index().rename(columns={"index": "Table"})
d.columns = ["Table", "Rows", "Duplicate rows", "Columns with nulls", "Total nulls"]
d["Rows"] = d["Rows"].map("{:,}".format); d["Total nulls"] = d["Total nulls"].map("{:,}".format)
story += [table(d, [4 * cm, 3 * cm, 3.3 * cm, 3.6 * cm, 3 * cm], 8.5), Spacer(1, 6),
 P("<b>Missing values.</b> The only nulls are in website sessions: <i>utm_source</i>, <i>utm_campaign</i> and <i>utm_content</i> are empty for 83,328 sessions and "
   "<i>http_referer</i> for 39,917. These nulls carry meaning. A session with no UTM tags and no referrer is <b>direct</b> traffic, and one with a referrer but no UTM tags is "
   "<b>organic search</b>, so they were labelled rather than dropped. <b>Duplicates:</b> none found in any table."),
 P("<b>Keys and relationships.</b> Primary keys: website_session_id, website_pageview_id, order_id, order_item_id, order_item_refund_id, product_id. "
   "Foreign keys: pageviews and orders link to sessions by website_session_id; order items and refunds link to orders by order_id; refunds link to order items by order_item_id; "
   "order items link to products by product_id. Integrity checks found no orphan records in any relationship."),
 P("<b>Cleaning and preparation.</b> Timestamps were converted to datetimes, a traffic channel (source / campaign, direct, organic) and a new/returning flag were derived, "
   "and a session-level table was built by left-joining orders onto sessions so every session is flagged converted or not. Order items were joined to product names and refunds. "
   "Revenue is taken from orders.price_usd. The first and last calendar months are partial (data runs 19 Mar 2012 to 19 Mar 2015) and are excluded when naming peak and lowest months.")]

# ---- 2 EDA
y = yearly.reset_index()
yt = pd.DataFrame({"Year": y.year, "Months": y.months, "Sessions": y.sessions.map("{:,.0f}".format), "Orders": y.orders.map("{:,.0f}".format),
    "Revenue": y.revenue.map(usd), "Conv. rate": y.conv_rate_pct.map("{:.2f}%".format)})
core = monthly.iloc[1:-1]; q4 = monthly[monthly.index.month.isin([11, 12]) & monthly.index.year.isin([2013, 2014])].revenue.sum() / monthly[monthly.index.year.isin([2013, 2014])].revenue.sum()
story += [PageBreak(), P("2. Exploratory data analysis", H1), P("Q1. How does revenue change over time?", H2),
 P(f"Revenue rose from {usd(yearly.revenue.iloc[1])} in 2013 to {usd(yearly.revenue.iloc[2])} in 2014 ({yearly.revenue.iloc[2] / yearly.revenue.iloc[1] - 1:+.0%}), "
   f"driven by more traffic and a higher conversion rate. The strongest full month was {core.revenue.idxmax():%B %Y} ({usd(core.revenue.max())}). "
   f"November and December together produced {q4:.0%} of revenue in 2013 and 2014, so the business is clearly seasonal."),
 table(yt, [2 * cm, 2 * cm, 3 * cm, 2.5 * cm, 3.3 * cm, 2.6 * cm]), P("2012 covers 19 March to 31 December and 2015 covers 1 January to 19 March, so only 2013 and 2014 are full years.", S),
 fig("01_monthly_revenue")]

p = prod.reset_index()
pt = pd.DataFrame({"Product": p.product_name, "Units": p.units.map("{:,.0f}".format), "Revenue": p.revenue.map(usd), "Share": p.revenue_share_pct.map("{:.1f}%".format),
    "Refund rate": p.refund_rate_pct.map("{:.2f}%".format)})
story += [P("Q2. Which products generate the highest sales?", H2),
 P(f"{prod.index[0]} dominates with {prod.revenue_share_pct.iloc[0]:.1f}% of item revenue. The other three products contribute between {prod.revenue_share_pct.iloc[1:].min():.0f}% and {prod.revenue_share_pct.iloc[1:].max():.0f}% each."),
 table(pt, [5.5 * cm, 2.2 * cm, 3 * cm, 2.2 * cm, 2.8 * cm]), fig("02_revenue_by_product", 12 * cm)]

story += [P("Q3. What are the patterns in customer purchasing behaviour?", H2),
 P(f"Most orders contain one item (76%), while 24% contain two. {add.index[0]} is by far the most common add-on item ({add.iloc[0]:,.0f} units), which makes it the natural cross-sell. "
   f"Orders are placed most on {wk.idxmax()} and least on {wk.idxmin()}; the busiest hour of the day is {int(hr.idxmax()):02d}:00. "
   f"Returning-visitor sessions generate 19% of orders. The AOV distribution is right-skewed (median ${st['aov_median']:.2f}, mean ${st['aov_mean']:.2f}) because two-item orders pull the mean up."),
 fig("03_purchase_timing")]

c = ch.reset_index().head(8)
ct = pd.DataFrame({"Channel": c.channel, "Sessions": c.sessions.map("{:,.0f}".format), "Share": c.share_pct.map("{:.1f}%".format), "Conv. rate": c.conv_rate_pct.map("{:.2f}%".format)})
story += [P("Q4. Which marketing channels attract the most sessions?", H2),
 P(f"{ch.index[0]} supplies {ch.share_pct.iloc[0]:.1f}% of all sessions, so traffic depends heavily on one paid channel. Brand and organic traffic converts better "
   f"(bsearch brand {ch.loc['bsearch / brand', 'conv_rate_pct']:.2f}%, gsearch brand {ch.loc['gsearch / brand', 'conv_rate_pct']:.2f}%, organic {ch.loc['organic search', 'conv_rate_pct']:.2f}%) "
   f"than the main non-brand campaign ({ch.conv_rate_pct.iloc[0]:.2f}%). The socialbook pilot converts at only {ch.loc['socialbook / pilot', 'conv_rate_pct']:.2f}%."),
 table(ct, [6 * cm, 3 * cm, 2.5 * cm, 3 * cm]), fig("04_sessions_by_channel", 13 * cm)]

story += [P("Q5. How does traffic differ between mobile and desktop?", H2),
 P(f"Desktop provides {dev.loc['desktop', 'share_pct']:.1f}% of sessions and mobile {dev.loc['mobile', 'share_pct']:.1f}%. Desktop converts at {dev.loc['desktop', 'conv_rate_pct']:.2f}% "
   f"against {dev.loc['mobile', 'conv_rate_pct']:.2f}% on mobile, a gap of {dev.loc['desktop', 'conv_rate_pct'] / dev.loc['mobile', 'conv_rate_pct']:.1f} times. "
   f"The funnel analysis in Section 3 shows where mobile visitors drop off."), fig("05_device_comparison")]

story += [P("Q6. What proportion of sessions result in orders?", H2),
 P(f"{kpi['Conversion rate']:.2%} of sessions result in an order. The monthly rate climbed from about {monthly.conv_rate_pct.iloc[1:4].mean():.0f}% in the first months of 2012 to around {monthly.conv_rate_pct.iloc[-3:-1].mean():.0f}% in early 2015, "
   f"which shows steady improvement in the site and marketing mix."), fig("06_conversion_trend", 14 * cm)]

rf = prod.reset_index().sort_values("refund_rate_pct", ascending=False)
rt = pd.DataFrame({"Product": rf.product_name, "Units": rf.units.map("{:,.0f}".format), "Refunded": rf.refunded_units.map("{:,.0f}".format),
    "Refund rate": rf.refund_rate_pct.map("{:.2f}%".format), "Refund value": rf.refund_value.map(usd)})
story += [P("Q7. Which products have the highest refund activity?", H2),
 P(f"{rf.product_name.iloc[0]} has the highest refund rate ({rf.refund_rate_pct.iloc[0]:.2f}%), followed by {rf.product_name.iloc[1]} ({rf.refund_rate_pct.iloc[1]:.2f}%). "
   f"Because it sells the most units, {prod.refund_value.idxmax()} accounts for the largest refunded value ({usd(prod.refund_value.max())})."),
 table(rt, [5.5 * cm, 2.2 * cm, 2.5 * cm, 2.8 * cm, 3 * cm]), fig("07_refund_rate_by_product", 12 * cm)]

n = nr.reset_index()
story += [P("Q8. Are there differences between new and returning sessions?", H2),
 P(f"Returning sessions are {nr.loc['returning', 'sessions'] / nr.sessions.sum():.1%} of traffic but convert better ({nr.loc['returning', 'conv_rate_pct']:.2f}% vs "
   f"{nr.loc['new', 'conv_rate_pct']:.2f}%) and earn more per session (${nr.loc['returning', 'rev_per_session']:.2f} vs ${nr.loc['new', 'rev_per_session']:.2f}). "
   f"Order values are almost identical, so the difference comes from conversion, not basket size."), fig("08_new_vs_returning", 12 * cm)]

# ---- 3 stats
fn = fun.reset_index().rename(columns={"index": "Step"})
ft = pd.DataFrame({"Funnel step": fn.iloc[:, 0], "Desktop reach": fn.desktop.map("{:.1f}%".format), "Mobile reach": fn.mobile.map("{:.1f}%".format),
    "Desktop step conv.": fn.desktop_step_conv_pct.map(lambda v: "" if pd.isna(v) else f"{v:.0f}%"),
    "Mobile step conv.": fn.mobile_step_conv_pct.map(lambda v: "" if pd.isna(v) else f"{v:.0f}%")})
l = lp.reset_index()
lt = pd.DataFrame({"Landing page": l.landing_page, "Sessions": l.sessions.map("{:,.0f}".format), "Conv. rate": l.conv_rate_pct.map("{:.2f}%".format),
    "Bounce rate": l.bounce_rate_pct.map("{:.1f}%".format), "Live from": l.first_seen, "Live to": l.last_seen})
story += [PageBreak(), P("3. Statistical analysis", H1), P("3.1 Descriptive statistics", H2),
 P(f"Order value ranges from $29.99 to $109.98 with a median of ${st['aov_median']:.2f} and a mean of ${st['aov_mean']:.2f} (skewness {st['aov_skew']:.2f}). "
   f"Monthly sessions average {monthly.sessions.mean():,.0f} and monthly revenue {usd(monthly.revenue.mean())}, with very wide spread because the business grew so much."),
 P("3.2 Website traffic and orders", H2),
 P(f"Monthly sessions and orders are almost perfectly related (Pearson r = {st['pearson_r']:.3f}, Spearman rho = {st['spearman_rho']:.3f}, p &lt; 0.001). "
   f"More traffic reliably produces more orders, so traffic growth and conversion improvement are the two levers for revenue."), fig("09_sessions_vs_orders", 9 * cm),
 P("3.3 Comparing periods and groups", H2),
 P(f"Monthly revenue in 2014 was significantly higher than in 2013 (Mann-Whitney U = {st['mw_u']:.0f}, p = {st['mw_p']:.1e}). The monthly conversion rate in the second half "
   f"of the data was significantly higher than in the first half (Welch t = {st['welch_t']:.2f}, p = {st['welch_p']:.1e}). Conversion differs significantly by device "
   f"(chi-square = {st['chi2_device_type'][0]:,.0f}, p &lt; 0.001) and between new and returning sessions (chi-square = {st['chi2_traffic_type'][0]:.0f}, p &lt; 0.001). "
   f"With samples this large, even small differences are statistically significant, so effect sizes matter more than p-values."),
 P("Checkout funnel by device", H2),
 P("The funnel shows where each device loses customers. Mobile is weaker at every step, with the largest gap at the product detail page."),
 table(ft, [4.2 * cm, 2.8 * cm, 2.8 * cm, 3.2 * cm, 3.2 * cm]), Spacer(1, 6),
 P("Landing pages", H2),
 P("Landing pages were launched at different dates and served different traffic, so the comparison below is directional rather than a controlled test."),
 table(lt, [3 * cm, 2.6 * cm, 2.6 * cm, 2.6 * cm, 2.8 * cm, 2.8 * cm]), fig("11_funnel_and_landing_pages"),
 P("3.4 Product sales and refunds", H2),
 P(f"Across the four products, units sold and refunded units are positively related (Spearman rho = {st['prod_spearman']:.2f}), but with only four products this is indicative, not conclusive. "
   f"Refund rate is a better comparison than counts: the two most refunded products by rate are not the two best sellers in the same order."), fig("10_sales_vs_refunds", 9 * cm)]

# ---- 4 insights
story += [PageBreak(), P("4. Business insights and recommendations", H1)]
for i in insights: story.append(P(i))
story += [P("5. Limitations", H1),
 P("The data is one company's history to March 2015 and the first and last months are partial. Landing-page and channel comparisons are observational, not randomised experiments, "
   "and some channels and pages ran in different periods. Four products give very little power for product-level statistics. Refunds are linked to the original purchase, so recent orders "
   "may not yet show their refunds. Revenue is gross price; margin (cogs_usd) was not analysed in this assignment."),
 P("6. Next steps", H1),
 P("Test the mobile product-page and checkout experience, run a controlled landing-page test, trial a flagship-plus-add-on bundle, review the refund drivers for the two highest-refund products, "
   "and plan campaigns and stock ahead of the November to December peak.")]

def foot(c, d):
    c.saveState(); c.setFont("Helvetica", 8); c.setFillColor(colors.grey)
    c.drawString(2 * cm, 1.2 * cm, "Maven Fuzzy Factory EDA | AnalystLab Africa Experience Lab Week 2 | #AnalystLabAfrica"); c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {d.page}"); c.restoreState()
SimpleDocTemplate(OUT, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=2 * cm,
                  title="Maven Fuzzy Factory EDA Report", author="Ijere Rita Chidera").build(story, onFirstPage=foot, onLaterPages=foot)
print("wrote", OUT)
