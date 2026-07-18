"""
Ryka — checker.py
Copyright (c) 2026 Ryan Kyalo. All Rights Reserved.
Contact: kenshiryan421@gmail.com

Pre-upload data health check.
"""

from dataclasses import dataclass
from typing import List

import pandas as pd
import warnings


@dataclass
class Check:
    severity: str
    message: str
    suggestion: str


def run_health_check(df: pd.DataFrame, date_col: str, value_col: str, entity_col: str) -> List[Check]:
    checks: List[Check] = []

    if len(df) < 5:
        checks.append(Check(
            severity="warning",
            message=f"Only {len(df)} rows found.",
            suggestion="Ryka works best with at least 5-10 rows of history per entity.",
        ))

    if date_col in df.columns:
        with warnings.catch_warnings():
             warnings.simplefilter("ignore", UserWarning)
             parsed = pd.to_datetime(df[date_col], errors="coerce")
        unparseable_pct = parsed.isna().mean() * 100
        if unparseable_pct > 10:
            checks.append(Check(
                severity="error",
                message=f"{unparseable_pct:.0f}% of dates in '{date_col}' could not be parsed.",
                suggestion="Check for mixed date formats and standardize the column.",
            ))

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
                suggestion=f"Confirm '{value_col}' is the correct column and remove text mixed into it.",
            ))

    if date_col in df.columns and entity_col in df.columns:
        dupes = df.duplicated(subset=[date_col, entity_col]).sum()
        if dupes > 0:
            checks.append(Check(
                severity="warning",
                message=f"Found {dupes} duplicate date/entity combinations.",
                suggestion="Ryka uses the first occurrence — consider aggregating duplicates before upload.",
            ))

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
