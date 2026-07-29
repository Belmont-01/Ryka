"""
Ryka — app.py
Copyright (c) 2026 Ryan Kyalo. All Rights Reserved.
Contact: kenshiryan421@gmail.com

Main Streamlit app — UI, layout, all rendering.
"""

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

import theme
import auth
import processor
import checker
import reporter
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


st.set_page_config(page_title="Ryka Analytics", page_icon="📊", layout="wide")

# ----------------------------------------------------------------
# UI Theme Selector (Query Param Driven)
# ----------------------------------------------------------------
st.sidebar.markdown("### 🎨 Accent Theme")
theme_options = list(theme.ACCENT_THEMES.keys())
query_theme = st.query_params.get("theme", theme_options[0])

# Validate query param
current_idx = theme_options.index(query_theme) if query_theme in theme_options else 0

# Callback to update query params smoothly without interrupting the render
def update_theme_query():
    st.query_params["theme"] = st.session_state.accent_radio

accent_choice = st.sidebar.radio(
    "Accent Theme",
    options=theme_options,
    index=current_idx,
    label_visibility="collapsed",
    horizontal=True,
    key="accent_radio",
    on_change=update_theme_query
)

accent_primary = theme.ACCENT_THEMES[accent_choice]["primary"]
accent_hover = theme.ACCENT_THEMES[accent_choice]["hover"]
accent_shadow = theme.ACCENT_THEMES[accent_choice]["shadow"]

st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&display=swap');

    .stApp {{ background-color: {theme.BG_APP}; }}
    [data-testid="stSidebar"] {{
        background-color: {theme.BG_SIDEBAR};
        border-right: 1px solid {theme.BORDER};
    }}
    
    /* Metric Cards with Hover Lift and Dynamic Glow */
    [data-testid="stMetric"] {{
        background-color: {theme.BG_SURFACE};
        border-left: 2px solid {accent_primary};
        padding: 1rem;
        border-radius: 4px;
        transition: all 0.25s ease-in-out;
    }}
    [data-testid="stMetric"]:hover {{
        background-color: #12151F;
        border-left: 2px solid {accent_hover};
        transform: translateY(-3px);
        box-shadow: 0 6px 12px rgba(0,0,0,0.3);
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
    
    /* Buttons with Dynamic Hover Brightening */
    .stButton > button {{
        background-color: {accent_primary};
        color: white;
        border: none;
        border-radius: 4px;
        transition: all 0.2s ease;
    }}
    .stButton > button:hover {{
        background-color: {accent_hover};
        color: white;
        transform: translateY(-1px);
        box-shadow: 0 4px 8px {accent_shadow};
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
        border-left: 2px solid {accent_primary};
        padding: 1.25rem;
        border-radius: 4px;
        color: {theme.TEXT_BODY};
        line-height: 1.7;
    }}
</style>
""", unsafe_allow_html=True)

auth.check_password()


@st.cache_data(show_spinner="Reading file…")
def _load_bytes(file_bytes: bytes, file_name: str) -> pd.DataFrame:
    buf = io.BytesIO(file_bytes)
    buf.name = file_name
    return processor.load_file(buf)


@st.cache_data(show_spinner="Reading and combining files…")
def _load_multiple_cached(file_tuples):
    file_objs = []
    for name, data in file_tuples:
        buf = io.BytesIO(data)
        buf.name = name
        file_objs.append(buf)
    return processor.load_multiple_files(file_objs)


niche = niche_selector()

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
file_bytes = None
file_name = None

if data_source == "Upload File(s)":
    uploaded_files = st.sidebar.file_uploader(
        "Upload CSV, Excel, or JSON — select multiple to combine",
        type=["csv", "xlsx", "xls", "json"],
        accept_multiple_files=True,
        help="Works best when all files share the same columns — e.g. monthly exports from the same platform.",
    ) or []

    if uploaded_files:
        file_tuples = tuple((f.name, f.getvalue()) for f in uploaded_files)
        raw_df, load_report, loaded_frames = _load_multiple_cached(file_tuples)
        schema_warnings = processor.get_schema_mismatches(loaded_frames)

elif data_source == "Demo Data":
    with open(niche.sample_path, "rb") as f:
        file_bytes = f.read()
    file_name = niche.sample_path.split("/")[-1]
    st.sidebar.caption(f"Demo dataset: {file_name}")

elif data_source == "Google Drive":
    drive_url = st.sidebar.text_input("Google Drive file link")
    if st.sidebar.button("Refresh now"):
        gdrive.fetch_drive_file.clear()
    if drive_url:
        try:
            drive_file = gdrive.load_from_drive(drive_url)
            file_bytes = drive_file.getvalue()
            file_name = drive_file.name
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
            file_bytes = shaped.to_csv(index=False).encode("utf-8")
            file_name = "shopify_export.csv"
        except shopify_connector.ShopifyError as e:
            st.sidebar.error(str(e))

if raw_df is None and file_bytes is not None:
    try:
        raw_df = _load_bytes(file_bytes, file_name)
    except Exception as e:
        st.error(f"Could not read file: {e}")
        st.stop()

# ----------------------------------------------------------------
# Header
# ----------------------------------------------------------------
col1, col2 = st.columns([3, 1])
with col1:
    st.markdown(
        f'<div style="font-family:{theme.FONT_MONO}; font-size:26px; color:{theme.TEXT_PRI};">RYKA</div>'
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

if raw_df is None or raw_df.empty:
    st.info("👈 Upload one or more files, or load demo data, to get started.")
    st.markdown(theme.section_label_html("How it works", color=accent_primary), unsafe_allow_html=True)
    st.markdown("""
    1. Upload any CSV, Excel, or JSON file — select multiple at once to combine them
    2. Ryka auto-detects your columns — or you can map them manually
    3. Get instant charts, outlier detection, forecasts, and plain-English insights
    4. Export a branded PDF report in one click
    """)
    st.markdown('<div class="ryka-footer">Built by Ryan Kyalo · Ryka Performance Intelligence · © 2026</div>', unsafe_allow_html=True)
    st.stop()

# Multi-file load report + schema warnings
if load_report:
    with st.sidebar.expander(f"📄 {len(load_report)} file(s) processed"):
        for item in load_report:
            icon = "✅" if item["status"] == "ok" else ("⚠️" if item["status"] == "empty" else "❌")
            line = f"{icon} {item['filename']} — {item['rows']} rows"
            if item["message"]:
                line += f" ({item['message']})"
            st.caption(line)

if schema_warnings:
    with st.expander(f"⚠️ Column mismatch detected across files", expanded=True):
        for w in schema_warnings:
            st.warning(w)
        st.caption("Ryka will still try to combine these files, but mismatched columns usually mean missing data in the final result.")

if load_report and len(load_report) > 1:
    dedupe = st.sidebar.checkbox(
        "Remove exact duplicate rows across files",
        value=False,
        help="Use this if your files have overlapping date ranges — e.g. two exports both include the last week of a month.",
    )
    if dedupe:
        before = len(raw_df)
        compare_cols = [c for c in raw_df.columns if c != "_source_file"]
        raw_df = raw_df.drop_duplicates(subset=compare_cols)
        removed = before - len(raw_df)
        if removed > 0:
            st.sidebar.caption(f"Removed {removed} duplicate row(s).")

if len(raw_df) > 200_000:
    st.warning(
        f"Combined dataset has {len(raw_df):,} rows. Ryka is optimized for typical "
        "business reporting volumes — consider pre-aggregating to daily/weekly "
        "summaries for best performance."
    )

# Column mapping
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

# Health check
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

try:
    df = processor.process_data(raw_df, date_col, value_col, entity_col, window)
except Exception as e:
    st.error(f"Error processing data: {e}")
    st.stop()

if df.empty:
    st.error("No valid rows remain after cleaning. Check your date and value columns.")
    st.stop()

st.sidebar.markdown("---")
st.sidebar.markdown("### 🎛️ Filters")
all_entities = sorted(df["entity"].unique())
selected_entities = st.sidebar.multiselect(f"{niche.entity_label}s", all_entities, default=all_entities)
chart_type = st.sidebar.radio("Chart Type", ["Line", "Bar"])
show_forecast = st.sidebar.checkbox("Show Forecast")
forecast_periods = st.sidebar.slider("Forecast periods", 1, 8, 4) if show_forecast else 0

df_filtered = df[df["entity"].isin(selected_entities)] if selected_entities else df

if df_filtered.empty:
    st.warning("No data matches the current filters.")
    st.stop()

date_range_str = f"{df_filtered['date'].min().strftime('%b %d, %Y')} — {df_filtered['date'].max().strftime('%b %d, %Y')}"
st.markdown(f"<div style='color:{theme.TEXT_MUT}; font-size:0.85rem;'>{date_range_str}</div>", unsafe_allow_html=True)

summary = processor.build_summary(df_filtered)
insight_text = processor.generate_insight_text(summary, niche.entity_label, niche.value_label)

# Row 1: Metric cards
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

# Row 2: Charts
st.markdown("---")
col_left, col_right = st.columns([2, 1])

# Build dynamic chart colors: inject the user's accent as the PRIMARY chart color
default_palette = theme.CHART_COLORS.copy()
if accent_primary in default_palette:
    default_palette.remove(accent_primary)
dynamic_chart_colors = [accent_primary] + default_palette

with col_left:
    st.markdown(theme.section_label_html("Trend", color=accent_primary), unsafe_allow_html=True)

    chart_data = df_filtered.copy()
    chart_data["metric"] = "actual"

    if show_forecast:
        forecast_df = processor.forecast_next_periods(df_filtered, forecast_periods, window * 2)
        if not forecast_df.empty:
            chart_data = pd.concat([chart_data, forecast_df], ignore_index=True)

    color_range = dynamic_chart_colors[: max(len(all_entities), 1)]

    base = alt.Chart(chart_data).encode(
        x=alt.X("date:T", title="Date"),
        y=alt.Y("value:Q", title=niche.value_label),
        color=alt.Color("entity:N", scale=alt.Scale(range=color_range), title=niche.entity_label),
        tooltip=["date:T", "entity:N", "value:Q", "metric:N"]
    )

    if chart_type == "Line":
        hover = alt.selection_point(on="mouseover", nearest=True, fields=["entity"], empty=False)
        lines_background = base.mark_line(point=False, strokeWidth=2).encode(
            opacity=alt.condition(alt.datum.metric == "forecast", alt.value(0.2), alt.value(0.3))
        )
        points = base.mark_circle(opacity=0, size=200).add_params(hover)
        lines_highlight = base.mark_line(point=True, strokeWidth=5).transform_filter(hover)
        chart = (lines_background + points + lines_highlight).properties(height=400)
    else:
        mark = base.mark_bar().encode(
            opacity=alt.condition(alt.datum.metric == "forecast", alt.value(0.45), alt.value(1.0))
        )
        chart = mark.properties(height=400)

    chart = chart.configure_view(stroke=theme.BORDER).configure_axis(
        gridColor=theme.BORDER, labelColor=theme.TEXT_BODY, titleColor=theme.TEXT_PRI
    )
    st.altair_chart(chart, use_container_width=True)

with col_right:
    st.markdown(theme.section_label_html("Period Change", color=accent_primary), unsafe_allow_html=True)
    change_chart = alt.Chart(summary).mark_bar().encode(
        y=alt.Y("entity:N", sort="-x", title=None),
        x=alt.X("change_pct:Q", title="Change %"),
        color=alt.condition(alt.datum.change_pct > 0, alt.value(theme.GREEN), alt.value(theme.RED)),
        tooltip=["entity:N", "change_pct:Q"],
    ).properties(height=400).configure_view(stroke=theme.BORDER)
    st.altair_chart(change_chart, use_container_width=True)

# Row 3: Insight banner
st.markdown("---")
st.markdown(theme.section_label_html("Insights", color=accent_primary), unsafe_allow_html=True)
insight_html = re.sub(r"\*\*(.*?)\*\*", rf"<strong style='color:{theme.TEXT_PRI}'>\1</strong>", insight_text)
insight_html = insight_html.replace("\n\n", "<br><br>")
st.markdown(f'<div class="ryka-insight">{insight_html}</div>', unsafe_allow_html=True)

# Row 4: Recent activity + export
st.markdown("---")
col_a, col_b = st.columns([3, 1])
with col_a:
    st.markdown(theme.section_label_html("Recent Activity", color=accent_primary), unsafe_allow_html=True)
    st.dataframe(
        df_filtered.sort_values("date", ascending=False).head(10)[["date", "entity", "value", "pct_change", "is_outlier"]],
        use_container_width=True, hide_index=True,
    )
with col_b:
    st.markdown(theme.section_label_html("Export", color=accent_primary), unsafe_allow_html=True)
    csv_bytes = df_filtered.to_csv(index=False).encode("utf-8")
    st.download_button("📥 Export CSV", csv_bytes, f"ryka_export_{datetime.now().strftime('%Y%m%d')}.csv", "text/csv")

    if st.button("📄 Generate PDF Report"):
        try:
            fig, ax = plt.subplots(figsize=(8, 3))
            for entity in all_entities:
                sub = df_filtered[df_filtered["entity"] == entity]
                ax.plot(sub["date"], sub["value"], label=entity)
            ax.legend(fontsize=6)
            ax.set_facecolor("#0F1219")
            fig.patch.set_facecolor("#0F1219")
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                fig.savefig(tmp.name, dpi=150, bbox_inches="tight")
                chart_path = tmp.name
            plt.close(fig)

            pdf_bytes = reporter.generate_pdf(
                summary, insight_text, date_range_str, niche.entity_label, niche.value_label, chart_path
            )
            st.download_button(
                "⬇️ Download PDF", pdf_bytes,
                f"ryka_report_{datetime.now().strftime('%Y%m%d')}.pdf", "application/pdf",
            )
        except Exception as e:
            st.error(f"PDF generation failed: {e}")

# Row 5: Entity breakdown
st.markdown("---")
st.markdown(theme.section_label_html(f"{niche.entity_label} Breakdown", color=accent_primary), unsafe_allow_html=True)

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
st.markdown('<div class="ryka-footer">Built by Ryan Kyalo · Ryka Performance Intelligence · © 2026</div>', unsafe_allow_html=True)