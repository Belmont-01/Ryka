"""
Ryka — checker.py
Copyright (c) 2026 Ryan Kyalo. All Rights Reserved.
Contact: kenshiryan421@gmail.com

Pre-upload data health check. Runs before processing to catch
common data problems and give the user a concrete fix.
"""

import warnings
from dataclasses import dataclass
from typing import List, Tuple

import pandas as pd


@dataclass
class Check:
    severity: str   # "error", "warning", "info"
    message: str
    suggestion: str


def _date_parseability_scores(df: pd.DataFrame) -> List[Tuple[str, float]]:
    """
    Returns [(column, parse_success_fraction)] sorted best-to-worst.

    Used to give the user a helpful hint when they accidentally map a
    non-date column (like "Name") as the date column.
    """
    scores: List[Tuple[str, float]] = []
    for col in df.columns:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            parsed = pd.to_datetime(df[col], errors="coerce")
        score = 1.0 - float(parsed.isna().mean())  # fraction parseable
        scores.append((str(col), score))
    return sorted(scores, key=lambda x: x[1], reverse=True)


def run_health_check(df: pd.DataFrame, date_col: str, value_col: str, entity_col: str) -> List[Check]:
    checks: List[Check] = []

    # 1) Row count
    if len(df) < 5:
        checks.append(Check(
            severity="warning",
            message=f"Only {len(df)} rows found.",
            suggestion="Ryka works best with at least 5-10 rows of history per entity.",
        ))

    # 2) Date column parseability
    if date_col in df.columns:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            parsed = pd.to_datetime(df[date_col], errors="coerce")

        unparseable_pct = parsed.isna().mean() * 100
        if unparseable_pct > 10:
            checks.append(Check(
                severity="error",
                message=f"{unparseable_pct:.0f}% of dates in '{date_col}' could not be parsed.",
                suggestion="Check for mixed date formats and standardize the column, or choose the correct date column.",
            ))

            # Helpful hint: show best candidate columns by parse success rate
            scores = _date_parseability_scores(df)
            top = scores[:5]
            hint = ", ".join([f"{c} ({s*100:.0f}%)" for c, s in top])
            checks.append(Check(
                severity="info",
                message=f"Possible date columns (parse success): {hint}",
                suggestion="Try selecting one of these as your Date column in the sidebar mapping.",
            ))

    # 3) Value column numeric coercion
    if value_col in df.columns:
        cleaned = (
            df[value_col].astype(str)
            .str.replace(r"[$,€£₹]", "", regex=True)
            .str.replace(",", "", regex=False)
        )
        numeric = pd.to_numeric(cleaned, errors="coerce")
        non_numeric_pct = numeric.isna().mean() * 100
        if non_numeric_pct > 80:
            checks.append(Check(
                severity="error",
                message=f"{non_numeric_pct:.0f}% of values in '{value_col}' are not numeric.",
                suggestion=f"Confirm '{value_col}' is the correct value column and remove text mixed into it.",
            ))

    # 4) Duplicate date/entity rows
    if date_col in df.columns and entity_col in df.columns:
        dupes = df.duplicated(subset=[date_col, entity_col]).sum()
        if dupes > 0:
            checks.append(Check(
                severity="warning",
                message=f"Found {dupes} duplicate date/entity combinations.",
                suggestion="Ryka uses the first occurrence — consider aggregating duplicates before upload (sum/mean).",
            ))

    # 5) Wide-format detection (heuristic)
    date_like_columns = sum(
        1 for c in df.columns
        if any(m in str(c).lower() for m in
               ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])
    )
    if date_like_columns >= 3:
        checks.append(Check(
            severity="warning",
            message="Your file looks like it may be in wide format (one column per period).",
            suggestion="Reshape to long format: one row per date/entity/value combination.",
        ))

    # 6) Entity cardinality + thin entities
    if entity_col in df.columns:
        unique_entities = df[entity_col].nunique()
        if unique_entities > 15:
            checks.append(Check(
                severity="warning",
                message=f"'{entity_col}' has {unique_entities} unique groups.",
                suggestion="Dashboards over 15 groups get crowded — consider filtering to top segments.",
            ))

        counts = df.groupby(entity_col).size()
        thin_entities = counts[counts < 3]
        if len(thin_entities) > 0:
            checks.append(Check(
                severity="info",
                message=f"{len(thin_entities)} group(s) have fewer than 3 data points.",
                suggestion="Trends and forecasts for these groups may be unreliable until more data is added.",
            ))

    return checks
