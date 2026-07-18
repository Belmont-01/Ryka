# Case Study: Ryka — From a Single Dashboard to a Configurable Analytics Platform

**Built by Ryan Kyalo** · [Live Demo](https://ryka-analytics.streamlit.app) · [GitHub](https://github.com/Belmont-01/Ryka)

---

## The Problem

A small retail business with three locations — Downtown, Uptown, and an
Online store — was tracking weekly revenue in a spreadsheet. The owner
knew instinctively that the Online store was growing, but had no clear
picture of how fast, whether any weeks were statistical anomalies, or
how the three locations compared on a consistent basis.

The data existed. The insights didn't.

Their specific questions were:
- Which location is actually growing, and by how much over the period?
- Were there any weeks where revenue moved in a way that can't be
  explained by normal variation?
- What does next month look like if current trends hold?

I built a tool to answer that. Then I realized the harder, more
valuable problem wasn't *this client's* data — it was that almost
every small business owner, content creator, and freelancer has the
exact same gap: real data, no way to read it. So I rebuilt the tool
as a configurable platform instead of a one-off script.

---

## Phase 1: Prove the Core Analytics Work

The first version answered the retail store's questions directly.
Given a CSV export from their POS system — 48 rows, three stores,
16 weeks — the pipeline:

- Computed a 3-week moving average per store (smooths noise without
  over-smoothing short-term trends)
- Calculated period-over-period percentage change
- Measured rolling volatility (standard deviation of weekly changes)
- Flagged outlier weeks using z-score detection (±2 standard deviations)

That last point mattered more than it sounds. The Online store had a
promotional week that inflated revenue by roughly 2.6x. A naive moving
average that included that week without flagging it would have
distorted the trend line in both directions — making growth look
artificially explosive right after the spike, then artificially flat
once the window rolled past it. Catching and flagging statistical
outliers *before* they corrupt downstream calculations is the
difference between a dashboard that looks impressive and one that's
actually correct.

The output was a live Streamlit dashboard: metric cards, trend charts,
a plain-English insight summary, and a one-click PDF export — all
wrapped in a password-gated deployment so it could be shared safely
with the client.

---

## Phase 2: Generalizing Beyond One Client, One Format, One File

Once the core analytics engine worked, the real question became: does
this only work for *this* retail store's *one* CSV format, or does it
generalize? I rebuilt Ryka around three principles:

**1. File-agnostic by design.**
Ryka accepts CSV, Excel, or JSON — and auto-detects which column is
the date, which is the value, and which is the grouping entity (store,
platform, product, whatever applies). Column-guessing uses a priority
list of common naming conventions, but falls back gracefully to manual
mapping when a file doesn't match any pattern.

**2. Niche-aware, not one-size-fits-all.**
A content creator tracking platform engagement and a retail store
tracking weekly revenue are solving the same *statistical* problem —
trend, change, volatility, outliers — but they don't think in the same
vocabulary. Ryka now ships with configurable niche presets
(**Ryka for Creators**, **Ryka for Retail**, and a generic fallback)
that swap labels, sample data, and column-guessing priorities without
duplicating a single line of analysis code. Adding a new niche is a
config change, not a rebuild.

**3. Multi-file ingestion without sacrificing correctness.**
Real businesses don't keep one clean file forever — they export
monthly, or per-platform, or per-location. Ryka now accepts multiple
files at once (5–7+ simultaneously, tested), combines them into a
single dataset, and — critically — re-sorts by entity and date
*before* any rolling calculation runs. This detail matters: computing
a moving average per file and then stitching results together would
silently corrupt the trend at every file boundary. Combining raw data
first and analyzing once, in a single pass, means file upload order
never affects the correctness of a moving average, an outlier flag,
or a forecast — verified specifically with a cross-file outlier
detection test using a spike deliberately placed at a file boundary.

The platform also gained:
- **Automated data health checks** that run before processing —
  catching unparseable dates, wide-format files, duplicate rows, and
  sparse entities, with a plain-English suggested fix for each
- **A Shopify connector** pulling live order data via the Admin API,
  with correct cursor-based pagination and timezone normalization
  (a common integration bug: Shopify timestamps carry timezone
  offsets that silently break naive date comparisons if not handled)
- **A Google Drive connector** using a service-account model, so a
  non-technical client shares one file once and Ryka keeps pulling
  fresh data on a cache-refresh cycle — no repeated manual uploads,
  no OAuth login flow for the end client to navigate

---

## Engineering Discipline

A dashboard that produces a wrong number quietly is worse than one
that crashes loudly — the wrong number gets trusted and acted on. So
Ryka is built with a test suite (55 tests, covering the processing
engine, health checks, PDF sanitization, niche configuration, and both
API connectors) that runs clean on a fresh clone with zero manual
setup beyond `pip install`.

A few of the specific correctness issues the test suite catches and
guards against:
- Missing values must be forward/backward-filled *per entity* — never
  zero-filled, which would fabricate a fake data point and distort
  every downstream statistic
- Rolling averages and z-scores must be computed *per entity*, never
  globally — mixing store or platform timelines together silently
  produces meaningless trend lines
- Currency-formatted strings (`"$4,200.00"`) must be detected and
  cleaned correctly across pandas versions — a real compatibility bug
  surfaced during testing when a pandas upgrade changed how string
  columns are internally typed, and the original dtype check silently
  stopped cleaning currency symbols. The test suite caught it before
  it reached production.
- PDF exports sanitize all dynamic text (entity names, insight
  summaries, date ranges) before rendering, since fpdf2's built-in
  fonts don't support Unicode characters like em-dashes or smart
  quotes — a crash class that's easy to miss until a client's actual
  entity name contains one.

---

## Result

What started as a single retail client's revenue dashboard is now a
configurable platform that handles:

- **3 file formats** (CSV, Excel, JSON)
- **Multiple simultaneous file uploads**, combined and analyzed correctly
- **3 niche presets** with room to add more as pure configuration
- **2 live data connectors** (Shopify, Google Drive)
- **Automated PDF reporting** with branded, sanitized output
- **55 automated tests**, verified on every fresh deployment

The underlying statistical engine — the part that actually answers
"is this real growth or noise, and where are the outliers" — hasn't
changed since Phase 1. What changed is that it now works for anyone's
data, not just one client's spreadsheet.

---

## Tech Stack

Python · Streamlit · pandas · NumPy · Altair · Matplotlib · fpdf2 ·
openpyxl · Shopify Admin API · Google Drive API · pytest

---

## Try It

**Live demo:** [ryka-analytics.streamlit.app](https://ryka-analytics.streamlit.app)
**Source (proprietary license — inquiries welcome):** [github.com/Belmont-01/Ryka](https://github.com/Belmont-01/Ryka)

Have data you can't quite read yet? I offer a free, no-obligation
audit — send me a sample export and I'll show you what Ryka surfaces
in it.

**Ryan Kyalo** — kenshiryan421@gmail.com

© 2026 Ryan Kyalo. All Rights Reserved.