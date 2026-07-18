# Case Study: Ryka Performance Intelligence Dashboard

## The Problem

A small retail business with three locations — Downtown, Uptown, and an
Online store — was tracking weekly revenue in a spreadsheet. The owner
knew instinctively that the Online store was growing, but had no clear
picture of how fast, whether any weeks were statistical anomalies, or how
the three locations compared on a consistent basis.

The data existed. The insights didn't.

Their specific questions were:
- Which location is actually growing, and by how much over the period?
- Were there any weeks where revenue moved in a way that can't be
  explained by normal variation?
- What does the next month look like if current trends hold?

---

## The Approach

Rather than building a one-off report in Excel, I built a configurable
analytics pipeline using Python, pandas, and Streamlit. The goal was a
tool that could answer these questions for *any* dataset the client
provided, not just the first one.

**Data preparation.** The source was a CSV export from their POS system —
48 rows, three stores, 16 weeks. One issue immediately: the Online store
had a promotional week in November that inflated that week's revenue by
roughly 2.6x. Any rolling average that included that week without
accounting for it would distort the trend line in both directions. The
pipeline detects and flags these statistically unusual periods
automatically (using z-score on rolling daily returns) so they don't
silently corrupt the analysis.

**Analysis layer.** For each store:
- 3-week moving average (smooths week-to-week noise without over-smoothing short trends)
- Period-over-period percentage change
- Rolling volatility (standard deviation of weekly changes)
- Outlier detection at ±2 standard deviations

**Forecast.** A simple linear trend projection for the next 5 weeks,
fitted on recent non-outlier data points so the promo spike doesn't skew
the projected direction.

---

## The Findings

| Location | Start Revenue | End Revenue | Period Change |
|----------|--------------|-------------|---------------|
| Online   | $1,748.78    | $3,922.36   | +124.3%       |
| Downtown | $4,236.57    | $4,771.88   | +12.6%        |
| Uptown   | $3,133.19    | $2,895.01   | −10.8%        |

**Online is growing fast, but that growth is volatile.** Average weekly
swing of 17.0% compared to 4–8% for the physical locations. The
promotional week in November was flagged as a statistical outlier (z-score
of 3.2) — without flagging this, the trend line would project growth
that's being partly driven by a one-time event rather than organic demand.

**Downtown is the stable performer.** Consistent 12.6% growth with low
volatility. If resource allocation is being considered, this location
represents the most predictable return.

**Uptown needs attention.** The only location with a negative period
change, and the trend is gradual rather than a single bad week — which
rules out a one-time event and suggests a structural issue worth
investigating (competitive pressure, staffing, local footfall).

---

## The Deliverable

A live dashboard the client can access from any browser, updated by
uploading a new CSV export from their POS system. No Excel formulas to
maintain. No charts to rebuild each week. A PDF report exportable in one
click for sharing with stakeholders.

**Time to first insight after upload: under 5 seconds.**

---

## What This Demonstrates

- Translating a real business question into an analytical pipeline
- Handling messy real-world data (outlier detection, missing value
  treatment, numeric coercion from POS export formats)
- Building a reusable tool, not a one-time report — the same dashboard
  works for any CSV with a date and numeric column
- Communicating findings in plain English rather than charts alone

---

## Tech Stack

Python · pandas · numpy · Streamlit · Altair · fpdf2 · matplotlib

---

*Ryka is available as a configurable analytics dashboard for small
businesses and content creators. [Live demo →](https://ryka-analytics.streamlit.app)*
