"""
Ryka — app.py
Copyright (c) 2026 Ryan Kyalo. All Rights Reserved.
Contact: kenshiryan421@gmail.com

Main Streamlit app — UI, layout, all rendering.

This version adds:
- Visual-only interactivity (Altair): hover highlight + brush zoom on trend chart
- Stateful interactivity (Streamlit): "Pin entity" quick filter buttons that
  update metrics/table/charts reliably without needing chart-click event capture
- Landing-style guidance (when no data loaded)
- Custom font styling for metrics (JetBrains Mono)
- Embed mode (?embed=true)
- Last refreshed timestamp
- CSV template download
- Optional multi-file ingestion + schema mismatch warnings + dedupe toggle
- Excel multi-sheet selector (single file)
- Period comparison expander (recent vs prior window)
- PDF export CTA text via branding
"""

import datetime as dt
import io
import re
import tempfile
from datetime import datetime

import altair as alt
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

import auth
import branding
import checker
import processor
import reporter
import theme
from niches import niche_selector

try:
    from connectors import gdrive
    _GDRIVE_IMPORTED = True
except ImportError:
    _GDRIVE_IMPORTED = False

try:
    from connectors import shopify as shopify_connector
    _SHOPIFY_IMPORTED = True
except ImportError:
    _SHOPIFY_IMPORTED = False


# -------------------------------
# Page config + embed mode
# -------------------------------
st.set_page_config(page_title="Ryka Analytics", page_icon="📊", layout="wide")

if st.query_params.get("embed", "false") == "true":
    st.markdown(
        "<style>header, [data-testid='stSidebar']{display:none;}</style>",
        unsafe_allow_html=True,
    )

# -------------------------------
# Global styling (Ryka design)
# -------------------------------
st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&display=swap');

    /* Hide Streamlit chrome (SaaS feel) */
    #MainMenu {{ visibility: hidden; }}
    footer {{ visibility: hidden; }}
    header {{ visibility: hidden; }}
    .block-container {{ padding-top: 2rem; }}

    .stApp {{ background-color: {theme.BG_APP}; }}

    [data-testid="stSidebar"] {{
        background-color: {theme.BG_SIDEBAR};
        border-right: 1px solid {theme.BORDER};
    }}

    [data-testid="stMetric"] {{
        background-color: {theme.BG_SURFACE};
        border-left: 2px solid {theme.PURPLE};
        padding: 1rem;
        border-radius: 4px;
    }}

    [data-testid="stMetric"] label {{
        color: {theme.TEXT_MUT} !important;
        font-size: 9px !important;
        text-transform: uppercase !important;
        letter-spacing: 0.1em !important;
    }}

    [data-testid="stMetricValue"] {{
        color: {theme.TEXT_PRI} !important;
        font-family: {theme.FONT_MONO} !important;
        font-weight: 600;
        letter-spacing: -0.01em;
        font-variant-numeric: tabular-nums;
    }}

    .stButton > button {{
        background-color: {theme.PURPLE};
        color: white;
        border: none;
        border-radius: 4px;
    }}

    .ryka-footer {{
        text-align: center;
        padding: 2rem;
        color: {theme.TEXT_MUT};
        font-size: 0.8rem;
        border-top: 1px solid {theme.BORDER};
        margin-top: 3rem;
    }}

    .ryka-insight {{
        background-color: {theme.BG_SURFACE};
        border-left: 2px solid {theme.PURPLE};
        padding: 1.25rem;
        border-radius: 4px;
        color: {theme.TEXT_BODY};
        line-height: 1.7;
    }}

    .ryka-card {{
        background-color: {theme.BG_SURFACE};
        border: 1px solid {theme.BORDER};
        border-radius: 6px;
        padding: 1rem;
    }}

    .ryka-muted {{
        color: {theme.TEXT_MUT};
    }}
</style>
""", unsafe_allow_html=True)

auth.check_password()
brand = branding.get_branding()


# -------------------------------
# Cached loaders
# -------------------------------
@st.cache_data(show_spinner="Reading file…")
def _load_bytes(file_bytes: bytes, file_name: str, sheet_name: str | None = None) -> pd.DataFrame:
    buf = io.BytesIO(file_bytes)
    buf.name = file_name
    return processor.load_file(buf, sheet_name=sheet_name)


@st.cache_data(show_spinner="Reading and combining files…")
def _load_multiple_cached(file_tuples):
    file_objs = []
    for name, data in file_tuples:
        buf = io.BytesIO(data)
        buf.name = name
        file_objs.append(buf)
    return processor.load_multiple_files(file_objs)


# -------------------------------
# Sidebar: niche + data source
# -------------------------------
niche = niche_selector()
st.sidebar.caption(f"🕐 Last refreshed: {dt.datetime.now().strftime('%b %d, %I:%M %p')}")

st.sidebar.markdown("---")
st.sidebar.markdown("### 📁 Data Source")

source_options = ["Upload File(s)", "Demo Data"]
if _GDRIVE_IMPORTED and gdrive.is_available():
    source_options.append("Google Drive")
if _SHOPIFY_IMPORTED and shopify_connector.is_available():
    source_options.append("Shopify")

data_source = st.sidebar.radio("Source", source_options, label_visibility="collapsed")

raw_df = None
load_report = None
schema_warnings = []
file_name = None
file_bytes = None

# -------------------------------
# Upload / demo / connectors
# -------------------------------
selected_sheet = None

if data_source == "Upload File(s)":
    # Download template (reduces demo friction)
    template_cols = [
        niche.date_candidates[0] if niche.date_candidates else "date",
        niche.entity_candidates[0] if niche.entity_candidates else "entity",
        niche.value_candidates[0] if niche.value_candidates else "value",
    ]
    template_df = pd.DataFrame([
        {template_cols[0]: "2024-01-01", template_cols[1]: "Example A", template_cols[2]: 100},
        {template_cols[0]: "2024-01-08", template_cols[1]: "Example A", template_cols[2]: 110},
    ])
    st.sidebar.download_button(
        "📋 Download CSV template",
        template_df.to_csv(index=False).encode("utf-8"),
        f"ryka_{niche.id}_template.csv",
        "text/csv",
        help="A starting point — matching column names helps Ryka auto-detect your data.",
    )

    uploaded_files = st.sidebar.file_uploader(
        "Upload CSV, Excel, or JSON — select multiple to combine",
        type=["csv", "xlsx", "xls", "json"],
        accept_multiple_files=True,
        help="Works best when all files share the same columns — e.g. monthly exports from the same platform.",
    ) or []

    # Excel multi-sheet selector (only when a single workbook is uploaded)
    if len(uploaded_files) == 1 and uploaded_files[0].name.lower().endswith((".xlsx", ".xls")):
        try:
            buf = io.BytesIO(uploaded_files[0].getvalue())
            sheets = processor.list_excel_sheets(buf)
        except Exception:
            sheets = []

        if len(sheets) > 1:
            selected_sheet = st.sidebar.selectbox("Workbook sheet", sheets, help="Pick the sheet containing your actual data.")

    if uploaded_files:
        if len(uploaded_files) == 1 and selected_sheet:
            f = uploaded_files[0]
            try:
                raw_df = _load_bytes(f.getvalue(), f.name, sheet_name=selected_sheet)
                load_report = [{
                    "filename": f.name, "status": "ok",
                    "rows": len(raw_df), "message": f"Sheet: {selected_sheet}",
                }]
            except Exception as e:
                st.sidebar.error(f"Could not read sheet: {e}")
        else:
            file_tuples = tuple((f.name, f.getvalue()) for f in uploaded_files)
            raw_df, load_report, loaded_frames = _load_multiple_cached(file_tuples)
            schema_warnings = processor.get_schema_mismatches(loaded_frames)

elif data_source == "Demo Data":
    with open(niche.sample_path, "rb") as f:
        file_bytes = f.read()
    file_name = niche.sample_path.split("/")[-1]
    st.sidebar.caption(f"Demo dataset: {file_name}")
    raw_df = _load_bytes(file_bytes, file_name)

elif data_source == "Google Drive":
    drive_url = st.sidebar.text_input("Google Drive file link")
    if st.sidebar.button("Refresh now"):
        gdrive.fetch_drive_file.clear()
    if drive_url:
        try:
            drive_file = gdrive.load_from_drive(drive_url)
            file_bytes = drive_file.getvalue()
            file_name = drive_file.name
            raw_df = _load_bytes(file_bytes, file_name)
            st.sidebar.success(f"Synced: {file_name}")
        except gdrive.GDriveError as e:
            st.sidebar.error(str(e))

elif data_source == "Shopify":
    shop = st.sidebar.text_input("Shop domain", placeholder="my-store")
    token = st.sidebar.text_input("Admin API token", type="password")
    days_back = st.sidebar.slider("Days of history", 30, 365, 90)
    view_mode = st.sidebar.radio("View by", ["Store total", "Top products"])
    if shop and token:
        try:
            orders = shopify_connector.fetch_orders_df(shop, token, days_back)
            shaped = (
                shopify_connector.to_product_revenue(orders)
                if view_mode == "Top products"
                else shopify_connector.to_daily_revenue(orders)
            )
            raw_df = shaped
            load_report = [{
                "filename": "Shopify API", "status": "ok",
                "rows": len(raw_df), "message": f"{days_back} days",
            }]
        except shopify_connector.ShopifyError as e:
            st.sidebar.error(str(e))


# -------------------------------
# Header
# -------------------------------
col1, col2 = st.columns([3, 1])
with col1:
    st.markdown(
        f'<div style="font-family:{theme.FONT_MONO}; font-size:26px; color:{theme.TEXT_PRI};">{brand["wordmark"]}</div>'
        f'<div style="font-size:12px; color:{theme.TEXT_MUT};">{niche.tagline}</div>',
        unsafe_allow_html=True,
    )

with col2:
    if data_source == "Demo Data":
        badge = "🟢 Demo"
    elif load_report and len(load_report) > 1:
        badge = f"🟣 Live · {len(load_report)} files"
    else:
        badge = "🟣 Live"
    st.markdown(f"<div style='text-align:right; padding-top:1rem;'>{badge}</div>", unsafe_allow_html=True)

st.markdown("---")


# -------------------------------
# Landing guidance (no data)
# -------------------------------
if raw_df is None or raw_df.empty:
    st.markdown("## Ryka Analytics")
    st.caption("Upload a file and get trends, outliers, and forecasts in seconds.")

    c1, c2 = st.columns([2, 1])
    with c1:
        st.markdown("""
**What Ryka does**
- Cleans and standardizes your data (CSV/Excel/JSON)
- Finds trends by entity (store/platform/product)
- Flags unusual spikes/drops (outliers)
- Generates plain-English insights
- Exports a client-ready PDF report
        """)
    with c2:
        st.markdown("**Start now**")
        st.markdown("- Choose **Demo Data** to explore instantly")
        st.markdown("- Or upload your own file(s)")

    st.markdown("---")
    st.markdown("### Pro tip")
    st.markdown("If your file has multiple sheets, upload the Excel file and choose the correct sheet in the sidebar.")
    st.markdown(f'<div class="ryka-footer">{brand["footer_text"]}</div>', unsafe_allow_html=True)
    st.stop()


# -------------------------------
# Multi-file load report + schema warnings + dedupe
# -------------------------------
if load_report:
    with st.sidebar.expander(f"📄 {len(load_report)} source(s) processed"):
        for item in load_report:
            icon = "✅" if item["status"] == "ok" else ("⚠️" if item["status"] == "empty" else "❌")
            line = f"{icon} {item['filename']} — {item['rows']} rows"
            if item.get("message"):
                line += f" ({item['message']})"
            st.caption(line)

if schema_warnings:
    with st.expander("⚠️ Column mismatch detected across uploaded files", expanded=True):
        for w in schema_warnings:
            st.warning(w)
        st.caption("Ryka will still combine these files, but mismatches often mean missing values in the final dataset.")

if load_report and len(load_report) > 1:
    dedupe = st.sidebar.checkbox(
        "Remove exact duplicate rows across files",
        value=False,
        help="Use if your exports overlap in date range.",
    )
    if dedupe:
        before = len(raw_df)
        compare_cols = [c for c in raw_df.columns if c != "_source_file"]
        raw_df = raw_df.drop_duplicates(subset=compare_cols)
        removed = before - len(raw_df)
        if removed > 0:
            st.sidebar.caption(f"Removed {removed} duplicate row(s).")


# -------------------------------
# Column mapping
# -------------------------------
st.sidebar.markdown("---")
st.sidebar.markdown("### 🧭 Column Mapping")

mapping_columns = [c for c in raw_df.columns if c != "_source_file"]
guessed_date = processor.guess_column(mapping_columns, niche.date_candidates) or mapping_columns[0]
guessed_value = processor.guess_column(mapping_columns, niche.value_candidates) or mapping_columns[-1]
guessed_entity = processor.guess_column(mapping_columns, niche.entity_candidates)

date_col = st.sidebar.selectbox("Date column", mapping_columns, index=mapping_columns.index(guessed_date))
value_col = st.sidebar.selectbox(
    "Value column", mapping_columns,
    index=mapping_columns.index(guessed_value) if guessed_value in mapping_columns else 0,
)
entity_options = ["(none — treat as single group)"] + mapping_columns
entity_default_idx = entity_options.index(guessed_entity) if guessed_entity in mapping_columns else 0
entity_choice = st.sidebar.selectbox("Entity/group column", entity_options, index=entity_default_idx)

if entity_choice == "(none — treat as single group)":
    raw_df = raw_df.copy()
    raw_df["_entity"] = niche.entity_label
    entity_col = "_entity"
else:
    entity_col = entity_choice

window = st.sidebar.slider("Rolling window (periods)", 2, 12, 4)


# -------------------------------
# Health check
# -------------------------------
checks = checker.run_health_check(raw_df, date_col, value_col, entity_col)
errors = [c for c in checks if c.severity == "error"]
warnings_list = [c for c in checks if c.severity == "warning"]
infos = [c for c in checks if c.severity == "info"]

if checks:
    with st.expander(f"🩺 Data Health Check ({len(checks)} item(s))", expanded=bool(errors)):
        for c in errors:
            st.error(f"**{c.message}**\n\n💡 {c.suggestion}")
        for c in warnings_list:
            st.warning(f"**{c.message}**\n\n💡 {c.suggestion}")
        for c in infos:
            st.info(f"**{c.message}**\n\n💡 {c.suggestion}")

if errors:
    st.error("Please fix the issues above before continuing.")
    st.stop()


# -------------------------------
# Process data
# -------------------------------
try:
    df = processor.process_data(raw_df, date_col, value_col, entity_col, window)
except Exception as e:
    st.error(f"Error processing data: {e}")
    st.stop()

if df.empty:
    st.error("No valid rows remain after cleaning. Check your date and value columns.")
    st.stop()


# -------------------------------
# Filters + pinned entity (stateful)
# -------------------------------
st.sidebar.markdown("---")
st.sidebar.markdown("### 🎛️ Filters")

all_entities = sorted(df["entity"].unique())
selected_entities = st.sidebar.multiselect(f"{niche.entity_label}s", all_entities, default=all_entities)

chart_type = st.sidebar.radio("Chart Type", ["Line", "Bar"])
show_forecast = st.sidebar.checkbox("Show Forecast")
forecast_periods = st.sidebar.slider("Forecast periods", 1, 8, 4) if show_forecast else 0

if "pinned_entities" not in st.session_state:
    st.session_state["pinned_entities"] = []

pinned = st.session_state.get("pinned_entities", [])
if pinned:
    df_filtered = df[df["entity"].isin(pinned)]
else:
    df_filtered = df[df["entity"].isin(selected_entities)] if selected_entities else df

if df_filtered.empty:
    st.warning("No data matches the current filters.")
    st.stop()

date_range_str = f"{df_filtered['date'].min().strftime('%b %d, %Y')} — {df_filtered['date'].max().strftime('%b %d, %Y')}"
st.markdown(f"<div style='color:{theme.TEXT_MUT}; font-size:0.85rem;'>{date_range_str}</div>", unsafe_allow_html=True)

summary = processor.build_summary(df_filtered)
insight_text = processor.generate_insight_text(summary, niche.entity_label, niche.value_label)


# -------------------------------
# Row 1: Metric cards
# -------------------------------
st.markdown("---")
c1, c2, c3, c4 = st.columns(4)
titles = niche.metric_card_titles

with c1:
    st.metric(titles[0], f"{df_filtered['value'].mean():,.1f}")
with c2:
    top = summary.iloc[0]
    st.metric(titles[1], str(top["entity"]), delta=f"{top['change_pct']:+.1f}%")
with c3:
    trailing = summary.iloc[-1]
    st.metric(titles[2], str(trailing["entity"]), delta=f"{trailing['change_pct']:+.1f}%")
with c4:
    st.metric(titles[3], int(df_filtered["is_outlier"].sum()))


# -------------------------------
# Quick Filter (Pin buttons)
# -------------------------------
st.markdown("---")
st.markdown(theme.section_label_html("Quick Filter"), unsafe_allow_html=True)

# Show top entities by absolute change first (more useful)
try:
    ranked_entities = summary.reindex(summary["change_pct"].abs().sort_values(ascending=False).index)["entity"].tolist()
except Exception:
    ranked_entities = all_entities

show_n = min(8, len(ranked_entities))
cols = st.columns(4)
for i, ent in enumerate(ranked_entities[:show_n]):
    with cols[i % 4]:
        if st.button(f"📌 {ent}", use_container_width=True):
            st.session_state["pinned_entities"] = [ent]
            st.rerun()

c_clear, c_note = st.columns([1, 3])
with c_clear:
    if st.button("Clear pin", use_container_width=True):
        st.session_state["pinned_entities"] = []
        st.rerun()
with c_note:
    if pinned:
        st.markdown(f"<div class='ryka-muted'>Pinned to: <b>{', '.join(pinned)}</b></div>", unsafe_allow_html=True)
    else:
        st.markdown(f"<div class='ryka-muted'>Tip: pin an entity to focus the entire dashboard instantly.</div>", unsafe_allow_html=True)


# -------------------------------
# Row 2: Charts (Trend + Change)
# -------------------------------
st.markdown("---")
col_left, col_right = st.columns([2, 1])

with col_left:
    st.markdown(theme.section_label_html("Trend (hover to focus · drag to zoom)"), unsafe_allow_html=True)

    chart_data = df_filtered.copy()
    chart_data["metric"] = "actual"

    if show_forecast:
        forecast_df = processor.forecast_next_periods(df_filtered, forecast_periods, window * 2)
        if not forecast_df.empty:
            chart_data = pd.concat([chart_data, forecast_df], ignore_index=True)

    color_range = theme.CHART_COLORS[: max(len(all_entities), 1)]

    # Visual-only interactivity:
    # - hover highlights one entity, fades others
    # - brush on overview chart controls the x-domain of the main chart
    hover = alt.selection_point(fields=["entity"], on="mouseover", nearest=True, empty="none")
    brush = alt.selection_interval(encodings=["x"])

    base = alt.Chart(chart_data).encode(
        x=alt.X("date:T", title="Date", scale=alt.Scale(domain=brush)),
        y=alt.Y("value:Q", title=niche.value_label),
        color=alt.Color("entity:N", scale=alt.Scale(range=color_range), title=niche.entity_label),
        opacity=alt.condition(alt.datum.metric == "forecast", alt.value(0.45), alt.value(1.0)),
        tooltip=[
            alt.Tooltip("date:T", title="Date"),
            alt.Tooltip("entity:N", title=niche.entity_label),
            alt.Tooltip("value:Q", title=niche.value_label, format=",.2f"),
            alt.Tooltip("metric:N", title="Type"),
        ],
    )

    if chart_type == "Line":
        main = base.mark_line(point=True).encode(
            opacity=alt.condition(hover, alt.value(1.0), alt.value(0.15))
        ).add_params(hover)
    else:
        main = base.mark_bar().encode(
            opacity=alt.condition(hover, alt.value(1.0), alt.value(0.25))
        ).add_params(hover)

    overview = alt.Chart(chart_data).mark_area(opacity=0.22).encode(
        x=alt.X("date:T", title=None),
        y=alt.Y("value:Q", title=None),
        color=alt.Color("entity:N", scale=alt.Scale(range=color_range), legend=None),
    ).properties(height=70).add_params(brush)

    trend_chart = alt.vconcat(
        main.properties(height=320),
        overview
    ).configure_view(stroke=theme.BORDER).configure_axis(
        gridColor=theme.BORDER, labelColor=theme.TEXT_BODY, titleColor=theme.TEXT_PRI
    )

    st.altair_chart(trend_chart, use_container_width=True)

with col_right:
    st.markdown(theme.section_label_html("Period Change"), unsafe_allow_html=True)

    change_chart = alt.Chart(summary).mark_bar().encode(
        y=alt.Y("entity:N", sort="-x", title=None),
        x=alt.X("change_pct:Q", title="Change %"),
        color=alt.condition(alt.datum.change_pct > 0, alt.value(theme.GREEN), alt.value(theme.RED)),
        tooltip=[
            alt.Tooltip("entity:N", title=niche.entity_label),
            alt.Tooltip("change_pct:Q", title="Change %", format="+.1f"),
        ],
    ).properties(height=410).configure_view(stroke=theme.BORDER).configure_axis(
        gridColor=theme.BORDER, labelColor=theme.TEXT_BODY, titleColor=theme.TEXT_PRI
    )

    st.altair_chart(change_chart, use_container_width=True)


# -------------------------------
# Period comparison (recent vs prior)
# -------------------------------
st.markdown("---")
with st.expander("📊 Recent vs. Prior Period Comparison"):
    compare_window = st.slider("Compare last N periods vs. the N periods before that", 2, 12, 4, key="compare_window")
    comparison = processor.compare_periods(df_filtered, n_periods=compare_window)

    for _, row in comparison.iterrows():
        if row["insufficient_data"]:
            st.caption(f"**{row['entity']}** — not enough history yet for a fair comparison.")
            continue
        col_a, col_b, col_c = st.columns([2, 1, 1])
        with col_a:
            st.markdown(f"**{row['entity']}**")
        with col_b:
            st.metric("Recent Avg", f"{row['recent_avg']:,.1f}")
        with col_c:
            st.metric("vs. Prior", f"{row['change_pct']:+.1f}%")


# -------------------------------
# Row 3: Insight banner
# -------------------------------
st.markdown("---")
st.markdown(theme.section_label_html("Insights"), unsafe_allow_html=True)

insight_html = re.sub(r"\*\*(.*?)\*\*", rf"<strong style='color:{theme.TEXT_PRI}'>\1</strong>", insight_text)
insight_html = insight_html.replace("\n\n", "<br><br>")
st.markdown(f'<div class="ryka-insight">{insight_html}</div>', unsafe_allow_html=True)


# -------------------------------
# Row 4: Recent activity + export
# -------------------------------
st.markdown("---")
col_a, col_b = st.columns([3, 1])

with col_a:
    st.markdown(theme.section_label_html("Recent Activity"), unsafe_allow_html=True)
    st.dataframe(
        df_filtered.sort_values("date", ascending=False).head(12)[
            ["date", "entity", "value", "pct_change", "is_outlier"]
        ],
        use_container_width=True,
        hide_index=True,
    )

with col_b:
    st.markdown(theme.section_label_html("Export"), unsafe_allow_html=True)

    csv_bytes = df_filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        "📥 Export CSV",
        csv_bytes,
        f"ryka_export_{datetime.now().strftime('%Y%m%d')}.csv",
        "text/csv",
    )

    if st.button("📄 Generate PDF Report"):
        try:
            fig, ax = plt.subplots(figsize=(8, 3))
            for entity in sorted(df_filtered["entity"].unique()):
                sub = df_filtered[df_filtered["entity"] == entity].sort_values("date")
                ax.plot(sub["date"], sub["value"], label=entity)

            ax.legend(fontsize=6)
            ax.set_facecolor("#0F1219")
            fig.patch.set_facecolor("#0F1219")

            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                fig.savefig(tmp.name, dpi=150, bbox_inches="tight")
                chart_path = tmp.name
            plt.close(fig)

            pdf_bytes = reporter.generate_pdf(
                summary,
                insight_text,
                date_range_str,
                niche.entity_label,
                niche.value_label,
                chart_image_path=chart_path,
                cta_text=brand.get("pdf_cta"),
            )

            st.download_button(
                "⬇️ Download PDF",
                pdf_bytes,
                f"ryka_report_{datetime.now().strftime('%Y%m%d')}.pdf",
                "application/pdf",
            )
        except Exception as e:
            st.error(f"PDF generation failed: {e}")


# -------------------------------
# Row 5: Entity breakdown
# -------------------------------
st.markdown("---")
st.markdown(theme.section_label_html(f"{niche.entity_label} Breakdown"), unsafe_allow_html=True)

for _, row in summary.iterrows():
    col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
    with col1:
        st.markdown(f"**{row['entity']}**")
        color = theme.GREEN if row["change_pct"] >= 0 else theme.RED
        pct_width = min(abs(row["change_pct"]), 100)
        st.markdown(
            f'<div style="background-color:{theme.BORDER}; border-radius:4px; height:8px; width:100%;">'
            f'<div style="background-color:{color}; border-radius:4px; height:100%; width:{pct_width}%;"></div></div>',
            unsafe_allow_html=True,
        )
    with col2:
        st.metric("Start", f"{row['start_value']:,.1f}")
    with col3:
        st.metric("End", f"{row['end_value']:,.1f}")
    with col4:
        st.metric("Change", f"{row['change_pct']:+.1f}%")


st.markdown("---")
st.markdown(f'<div class="ryka-footer">{brand["footer_text"]}</div>', unsafe_allow_html=True)