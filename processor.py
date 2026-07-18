"""
Ryka — processor.py
Copyright (c) 2026 Ryan Kyalo. All Rights Reserved.
Contact: kenshiryan421@gmail.com

Data loading, cleaning, and analysis engine.
"""

import json
import warnings
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd


def load_file(uploaded_file) -> pd.DataFrame:
    """Loads CSV/Excel/JSON based on file extension. Accepts a
    Streamlit UploadedFile or any file-like object with a .name."""
    name = getattr(uploaded_file, "name", "file.csv").lower()

    if name.endswith(".csv"):
        return pd.read_csv(uploaded_file)
    elif name.endswith((".xlsx", ".xls")):
        return pd.read_excel(uploaded_file)
    elif name.endswith(".json"):
        raw = uploaded_file.read()
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")
        data = json.loads(raw)
        if isinstance(data, dict):
            for key in ("data", "records", "rows"):
                if key in data and isinstance(data[key], list):
                    return pd.DataFrame(data[key])
            return pd.DataFrame([data])
        return pd.DataFrame(data)
    else:
        raise ValueError(f"Unsupported file type: {name}")


def load_multiple_files(file_objs: List) -> Tuple[pd.DataFrame, List[dict], List[Tuple[str, pd.DataFrame]]]:
    """
    Loads and concatenates multiple uploaded files into one raw
    DataFrame. Assumes all files share the same column structure —
    the common case for repeated exports from the same platform or
    template (e.g. monthly Shopify exports, weekly analytics pulls).

    Each file_obj must expose .name and be readable bytes (matches
    Streamlit's UploadedFile interface, or io.BytesIO with .name set).

    Files that fail to load, or load with zero rows, are skipped and
    reported rather than silently dropped or crashing the whole batch
    — one bad file among five good ones should not block the other four.

    Returns:
        combined_df: concatenated DataFrame with an added _source_file
                     column so rows can be traced back to their origin
        report: list of dicts — {"filename", "status", "rows", "message"}
                status is one of "ok", "empty", "error"
        loaded_frames: list of (filename, df) for successfully loaded
                       files — used separately to check schema consistency
    """
    frames = []
    loaded_frames = []
    report = []

    for f in file_objs:
        name = getattr(f, "name", "unknown")
        try:
            df = load_file(f)
        except Exception as exc:
            report.append({
                "filename": name, "status": "error",
                "rows": 0, "message": str(exc),
            })
            continue

        if df.empty:
            report.append({
                "filename": name, "status": "empty",
                "rows": 0, "message": "File loaded but contained no rows.",
            })
            continue

        loaded_frames.append((name, df))
        tagged = df.copy()
        tagged["_source_file"] = name
        frames.append(tagged)
        report.append({
            "filename": name, "status": "ok",
            "rows": len(df), "message": "",
        })

    combined = pd.concat(frames, ignore_index=True, sort=False) if frames else pd.DataFrame()
    return combined, report, loaded_frames


def get_schema_mismatches(loaded_frames: List[Tuple[str, pd.DataFrame]]) -> List[str]:
    """
    Compares column sets across successfully loaded files and returns
    human-readable warnings for mismatches — catches a common
    multi-file mistake, e.g. one export uses 'revenue' and another
    uses 'revenue_usd', which would otherwise silently produce a
    combined DataFrame full of unexpected NaN columns.
    """
    if len(loaded_frames) < 2:
        return []

    reference_name, reference_df = loaded_frames[0]
    reference_cols = set(reference_df.columns)
    warnings_out = []

    for name, df in loaded_frames[1:]:
        cols = set(df.columns)
        if cols != reference_cols:
            missing = reference_cols - cols
            extra = cols - reference_cols
            msg = f"'{name}' has different columns than '{reference_name}'."
            if missing:
                msg += f" Missing: {', '.join(sorted(missing))}."
            if extra:
                msg += f" Extra: {', '.join(sorted(extra))}."
            warnings_out.append(msg)

    return warnings_out


def guess_column(columns: List[str], candidates: List[str]) -> Optional[str]:
    """Best-effort default column mapping. Case-insensitive exact
    match first, then substring match, against a priority list."""
    columns_lower = {c.lower(): c for c in columns}

    for candidate in candidates:
        if candidate.lower() in columns_lower:
            return columns_lower[candidate.lower()]

    for candidate in candidates:
        for col_lower, col_original in columns_lower.items():
            if candidate.lower() in col_lower:
                return col_original

    return None


def _strip_currency(series: pd.Series) -> pd.Series:
    """
    Strips currency symbols/commas from a numeric-looking column
    before coercion.

    Checks is_numeric_dtype rather than dtype == object, since
    pandas 3.0+ may store string columns under a 'string' dtype
    instead of plain 'object' — checking for object specifically
    caused currency-formatted numeric strings to silently skip
    cleaning and collapse to NaN.
    """
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")

    cleaned = (
        series.astype(str)
        .str.replace(r"[$,€£₹]", "", regex=True)
        .str.strip()
    )
    return pd.to_numeric(cleaned, errors="coerce")


def process_data(
    df: pd.DataFrame,
    date_col: str,
    value_col: str,
    entity_col: str,
    window: int = 4,
) -> pd.DataFrame:
    """
    Cleans and enriches raw data into Ryka's standard schema.

    Works identically whether df came from one file or was combined
    from several — sorting happens here, per-entity, before any
    rolling computation, so file upload order never affects
    correctness of trend, moving average, or outlier calculations.

    Returns a DataFrame with columns:
      date, entity, value, ma, pct_change, volatility, zscore, is_outlier
    """
    out = df[[date_col, entity_col, value_col]].copy()
    out.columns = ["date", "entity", "value"]

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        out["date"] = pd.to_datetime(out["date"], errors="coerce")

    out["entity"] = out["entity"].astype(str)
    out["value"] = _strip_currency(out["value"])

    out = out.dropna(subset=["date"])

    # CRITICAL: sort by [entity, date] BEFORE any rolling calculation —
    # this is also what makes multi-file uploads safe. Regardless of
    # which order files were uploaded/concatenated in, every entity's
    # timeline gets correctly reordered before any stat is computed.
    out = out.sort_values(["entity", "date"]).reset_index(drop=True)

    out["value"] = out.groupby("entity")["value"].transform(lambda s: s.ffill().bfill())

    out["ma"] = out.groupby("entity")["value"].transform(
        lambda s: s.rolling(window=window, min_periods=1).mean()
    )

    out["pct_change"] = out.groupby("entity")["value"].pct_change() * 100

    out["volatility"] = out.groupby("entity")["pct_change"].transform(
        lambda s: s.rolling(window=window, min_periods=2).std()
    )

    def _zscore(s: pd.Series) -> pd.Series:
        mean = s.mean()
        std = s.std()
        if std == 0 or pd.isna(std):
            return pd.Series(np.zeros(len(s)), index=s.index)
        return (s - mean) / std

    out["zscore"] = out.groupby("entity")["value"].transform(_zscore)
    out["is_outlier"] = out["zscore"].abs() >= 2.0

    return out


def build_summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row per entity: start/end value, period change %,
    avg volatility, outlier count."""
    rows = []
    for entity, group in df.groupby("entity"):
        group = group.sort_values("date")
        start_value = group["value"].iloc[0]
        end_value = group["value"].iloc[-1]
        change_pct = (
            ((end_value - start_value) / start_value * 100)
            if start_value not in (0, None) and not pd.isna(start_value)
            else 0.0
        )
        rows.append({
            "entity": entity,
            "start_value": start_value,
            "end_value": end_value,
            "change_pct": change_pct,
            "avg_volatility": group["volatility"].mean(skipna=True),
            "outlier_count": int(group["is_outlier"].sum()),
            "periods": len(group),
        })

    summary = pd.DataFrame(rows)
    return summary.sort_values("change_pct", ascending=False).reset_index(drop=True)


def forecast_next_periods(df: pd.DataFrame, periods: int = 4, window: int = 8) -> pd.DataFrame:
    """
    Linear trend fitted on recent NON-OUTLIER points only, anchored
    to the last actual value so forecasts don't jump discontinuously
    from a raw regression intercept. Gap is the median date
    difference per entity, so weekly/monthly/irregular data all work.
    """
    forecasts = []

    for entity, group in df.groupby("entity"):
        group = group.sort_values("date")
        clean = group[~group["is_outlier"]].tail(window)

        if len(clean) < 2:
            continue

        date_diffs = group["date"].diff().dropna()
        if date_diffs.empty:
            continue
        gap = date_diffs.median()

        x = np.arange(len(clean))
        y = clean["value"].values
        slope, _intercept = np.polyfit(x, y, 1)

        last_actual_date = group["date"].iloc[-1]
        last_actual_value = group["value"].iloc[-1]

        for i in range(1, periods + 1):
            projected = last_actual_value + slope * i
            forecasts.append({
                "date": last_actual_date + gap * i,
                "entity": entity,
                "value": projected,
                "metric": "forecast",
            })

    return pd.DataFrame(forecasts)


def generate_insight_text(
    summary_df: pd.DataFrame, entity_label: str = "Group", value_label: str = "Value"
) -> str:
    """Template-based plain-English summary. Returns markdown with
    **bold** entity names — app.py converts this to <strong> tags."""
    if summary_df.empty:
        return "Not enough data to generate insights yet."

    lines = []

    top = summary_df.iloc[0]
    lines.append(
        f"📈 **{top['entity']}** is leading with a "
        f"{'gain' if top['change_pct'] >= 0 else 'decline'} of "
        f"**{top['change_pct']:+.1f}%** over the period."
    )

    trailing = summary_df.iloc[-1]
    if trailing["entity"] != top["entity"]:
        lines.append(
            f"⚠️ **{trailing['entity']}** is trailing at "
            f"**{trailing['change_pct']:+.1f}%** — worth a closer look."
        )

    most_volatile = summary_df.sort_values("avg_volatility", ascending=False).iloc[0]
    if pd.notna(most_volatile["avg_volatility"]) and most_volatile["avg_volatility"] > 0:
        lines.append(
            f"🌊 **{most_volatile['entity']}** shows the most volatility "
            f"in {value_label.lower()}, averaging "
            f"**{most_volatile['avg_volatility']:.1f}%** swings period to period."
        )

    total_outliers = int(summary_df["outlier_count"].sum())
    if total_outliers > 0:
        lines.append(
            f"🔍 Detected **{total_outliers} outlier period(s)** across all "
            f"{entity_label.lower()}s — these may be promotions, spikes, or data issues worth verifying."
        )
    else:
        lines.append("✅ No significant outliers detected — patterns look consistent.")

    return "\n\n".join(lines)