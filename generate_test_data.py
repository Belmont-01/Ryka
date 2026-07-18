#!/usr/bin/env python3
"""
Ryka — generate_test_data.py
Copyright (c) 2026 Ryan Kyalo. All Rights Reserved.
Contact: kenshiryan421@gmail.com

Generates a full test_data/ folder covering all three niches (retail,
creators, generic) across all three supported formats (CSV, Excel,
JSON), plus deliberately "messy" edge-case files that exercise every
rule in checker.py and every cleaning step in processor.py — currency
stripping, missing-value fill, wide-format detection, duplicate rows,
high cardinality, and mixed date formats.

Run once from the Ryka root (venv activated):
    python generate_test_data.py
"""

import json
from pathlib import Path

import pandas as pd

ROOT = Path("test_data")


def _write_csv(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"Created {path}")


def _write_json_records(path: Path, records, wrap_in_data_key: bool = False):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"data": records} if wrap_in_data_key else records
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Created {path}")


def _write_excel(path: Path, df: pd.DataFrame):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(path, index=False, engine="openpyxl")
    print(f"Created {path}")


# ======================================================================
# RETAIL — clean baseline, all three formats
# ======================================================================

RETAIL_CLEAN_CSV = """
date,store,revenue
2024-05-05,Northgate,5200
2024-05-12,Northgate,5280
2024-05-19,Northgate,5350
2024-05-26,Northgate,5410
2024-06-02,Northgate,5480
2024-06-09,Northgate,5550
2024-06-16,Northgate,5600
2024-06-23,Northgate,5670
2024-06-30,Northgate,5740
2024-07-07,Northgate,5800
2024-07-14,Northgate,5860
2024-07-21,Northgate,5930
2024-05-05,Riverside,4100
2024-05-12,Riverside,4050
2024-05-19,Riverside,4000
2024-05-26,Riverside,3960
2024-06-02,Riverside,3900
2024-06-09,Riverside,3850
2024-06-16,Riverside,3800
2024-06-23,Riverside,3760
2024-06-30,Riverside,3700
2024-07-07,Riverside,3650
2024-07-14,Riverside,3600
2024-07-21,Riverside,3550
2024-05-05,Eastside,2800
2024-05-12,Eastside,2850
2024-05-19,Eastside,2900
2024-05-26,Eastside,2950
2024-06-02,Eastside,3000
2024-06-09,Eastside,3050
2024-06-16,Eastside,9800
2024-06-23,Eastside,3150
2024-06-30,Eastside,3200
2024-07-07,Eastside,3250
2024-07-14,Eastside,3300
2024-07-21,Eastside,3350
"""

_write_csv(ROOT / "retail" / "retail_clean.csv", RETAIL_CLEAN_CSV)

_retail_df = pd.read_csv(ROOT / "retail" / "retail_clean.csv")
_write_excel(ROOT / "retail" / "retail_clean.xlsx", _retail_df)
_write_json_records(
    ROOT / "retail" / "retail_clean.json",
    _retail_df.to_dict(orient="records"),
)


# ======================================================================
# RETAIL — messy currency formatting (tests _strip_currency)
# ======================================================================

RETAIL_CURRENCY_CSV = """
date,store,revenue
2024-01-07,Downtown,"$4,200.00"
2024-01-14,Downtown,"$4,230.50"
2024-01-21,Downtown,"$4,260.00"
2024-01-28,Downtown,"$4,300.75"
2024-02-04,Downtown,"$4,340.00"
2024-02-11,Downtown,"$4,370.25"
2024-01-07,Uptown,"$3,100.00"
2024-01-14,Uptown,"$3,090.00"
2024-01-21,Uptown,"$3,080.50"
2024-01-28,Uptown,"$3,070.00"
2024-02-04,Uptown,"$3,060.00"
2024-02-11,Uptown,"$3,050.25"
"""

_write_csv(ROOT / "retail" / "retail_currency_symbols.csv", RETAIL_CURRENCY_CSV)


# ======================================================================
# RETAIL — missing values (tests per-entity ffill/bfill, never fillna(0))
# ======================================================================

RETAIL_MISSING_CSV = """
date,store,revenue
2024-01-07,Downtown,4200
2024-01-14,Downtown,
2024-01-21,Downtown,
2024-01-28,Downtown,4350
2024-02-04,Downtown,4400
2024-02-11,Downtown,
2024-02-18,Downtown,4500
2024-01-07,Uptown,3100
2024-01-14,Uptown,3080
2024-01-21,Uptown,
2024-01-28,Uptown,
2024-02-04,Uptown,
2024-02-11,Uptown,2950
2024-02-18,Uptown,2900
"""

_write_csv(ROOT / "retail" / "retail_missing_values.csv", RETAIL_MISSING_CSV)


# ======================================================================
# RETAIL — wide format (should trigger checker's wide-format warning)
# ======================================================================

RETAIL_WIDE_CSV = """
store,Jan,Feb,Mar,Apr,May,Jun
Downtown,4200,4300,4400,4500,4600,4700
Uptown,3100,3080,3050,3020,3000,2980
Eastside,2500,2600,2700,2800,2900,3000
"""

_write_csv(ROOT / "retail" / "retail_wide_format.csv", RETAIL_WIDE_CSV)


# ======================================================================
# RETAIL — duplicate date/entity rows
# ======================================================================

RETAIL_DUPLICATES_CSV = """
date,store,revenue
2024-01-07,Downtown,4200
2024-01-07,Downtown,4250
2024-01-14,Downtown,4300
2024-01-14,Downtown,4300
2024-01-21,Downtown,4350
2024-01-07,Uptown,3100
2024-01-14,Uptown,3080
2024-01-21,Uptown,3050
"""

_write_csv(ROOT / "retail" / "retail_duplicate_rows.csv", RETAIL_DUPLICATES_CSV)


# ======================================================================
# RETAIL — high cardinality (18 stores > 15 triggers warning) +
# thin-entity info check (most stores have < 3 rows)
# ======================================================================

_stores = [f"Store {i:02d}" for i in range(1, 19)]
_rows = []
for i, store in enumerate(_stores):
    base = 2000 + (i * 150)
    _rows.append({"date": "2024-01-07", "store": store, "revenue": base})
    _rows.append({"date": "2024-01-14", "store": store, "revenue": base + 50})
    if i % 3 == 0:
        _rows.append({"date": "2024-01-21", "store": store, "revenue": base + 90})

_many_stores_df = pd.DataFrame(_rows)
_many_stores_path = ROOT / "retail" / "retail_many_stores.csv"
_many_stores_path.parent.mkdir(parents=True, exist_ok=True)
_many_stores_df.to_csv(_many_stores_path, index=False)
print(f"Created {_many_stores_path}")


# ======================================================================
# CREATORS — clean baseline, all three formats
# ======================================================================

CREATORS_CLEAN_CSV = """
date,platform,views
2025-02-03,YouTube,20000
2025-02-10,YouTube,20500
2025-02-17,YouTube,21000
2025-02-24,YouTube,21600
2025-03-03,YouTube,22300
2025-03-10,YouTube,23000
2025-03-17,YouTube,23800
2025-03-24,YouTube,24500
2025-02-03,Instagram,11000
2025-02-10,Instagram,10800
2025-02-17,Instagram,10600
2025-02-24,Instagram,10400
2025-03-03,Instagram,10200
2025-03-10,Instagram,10000
2025-03-17,Instagram,9800
2025-03-24,Instagram,9600
2025-02-03,TikTok,7000
2025-02-10,TikTok,7300
2025-02-17,TikTok,7600
2025-02-24,TikTok,26000
2025-03-03,TikTok,8100
2025-03-10,TikTok,8400
2025-03-17,TikTok,8700
2025-03-24,TikTok,9000
"""

_write_csv(ROOT / "creators" / "creators_clean.csv", CREATORS_CLEAN_CSV)

_creators_df = pd.read_csv(ROOT / "creators" / "creators_clean.csv")
_write_excel(ROOT / "creators" / "creators_clean.xlsx", _creators_df)
_write_json_records(
    ROOT / "creators" / "creators_clean.json",
    _creators_df.to_dict(orient="records"),
)


# ======================================================================
# CREATORS — mixed date formats (tests date-parse error threshold)
# ======================================================================

CREATORS_MIXED_DATES_CSV = """
date,platform,views
02/03/2025,YouTube,20000
Feb-10-2025,YouTube,20500
2025-02-17,YouTube,21000
17/02/2025,YouTube,21600
not a date,YouTube,22300
2025-03-10,YouTube,23000
03-17-2025,YouTube,23800
2025-03-24,YouTube,24500
"""

_write_csv(ROOT / "creators" / "creators_mixed_dates.csv", CREATORS_MIXED_DATES_CSV)


# ======================================================================
# CREATORS — sparse data (triggers low row-count warning)
# ======================================================================

CREATORS_SPARSE_CSV = """
date,platform,views
2025-03-01,YouTube,15000
2025-03-08,YouTube,15400
2025-03-01,TikTok,4000
"""

_write_csv(ROOT / "creators" / "creators_sparse.csv", CREATORS_SPARSE_CSV)


# ======================================================================
# GENERIC — SaaS MRR by plan tier (CSV)
# ======================================================================

GENERIC_SAAS_CSV = """
date,plan,mrr
2024-01-01,Starter,1200
2024-02-01,Starter,1350
2024-03-01,Starter,1420
2024-04-01,Starter,1500
2024-05-01,Starter,1610
2024-06-01,Starter,1700
2024-01-01,Pro,4200
2024-02-01,Pro,4500
2024-03-01,Pro,4800
2024-04-01,Pro,5100
2024-05-01,Pro,5400
2024-06-01,Pro,5750
2024-01-01,Enterprise,9000
2024-02-01,Enterprise,9000
2024-03-01,Enterprise,12500
2024-04-01,Enterprise,12500
2024-05-01,Enterprise,15800
2024-06-01,Enterprise,15800
"""

_write_csv(ROOT / "generic" / "generic_saas_mrr.csv", GENERIC_SAAS_CSV)


# ======================================================================
# GENERIC — fitness coach client metrics (JSON, wrapped in a "data" key
# — tests processor.load_file's dict-with-list-key JSON handling)
# ======================================================================

FITNESS_RECORDS = [
    {"date": "2024-01-01", "client": "Client A", "avg_weekly_steps": 42000},
    {"date": "2024-01-08", "client": "Client A", "avg_weekly_steps": 45000},
    {"date": "2024-01-15", "client": "Client A", "avg_weekly_steps": 47500},
    {"date": "2024-01-22", "client": "Client A", "avg_weekly_steps": 49000},
    {"date": "2024-01-01", "client": "Client B", "avg_weekly_steps": 30000},
    {"date": "2024-01-08", "client": "Client B", "avg_weekly_steps": 29500},
    {"date": "2024-01-15", "client": "Client B", "avg_weekly_steps": 28000},
    {"date": "2024-01-22", "client": "Client B", "avg_weekly_steps": 27500},
]

_write_json_records(
    ROOT / "generic" / "generic_fitness_clients.json",
    FITNESS_RECORDS,
    wrap_in_data_key=True,
)


# ======================================================================
# GENERIC — marketing agency KPIs (Excel)
# ======================================================================

_agency_df = pd.DataFrame({
    "date": pd.to_datetime([
        "2024-01-05", "2024-01-12", "2024-01-19", "2024-01-26",
        "2024-02-02", "2024-02-09", "2024-02-16", "2024-02-23",
    ] * 2),
    "channel": ["Google Ads"] * 8 + ["Facebook Ads"] * 8,
    "leads": [120, 135, 128, 142, 150, 158, 162, 170,
              80, 78, 75, 72, 70, 68, 65, 60],
})

_write_excel(ROOT / "generic" / "generic_agency_kpis.xlsx", _agency_df)

# ======================================================================
# MULTI-FILE TEST SET — split exports meant to be uploaded together
# ======================================================================

_multi_dir = ROOT / "multi_file"

RETAIL_JAN = """
date,store,revenue
2024-01-07,Downtown,4200
2024-01-14,Downtown,4230
2024-01-21,Downtown,4260
2024-01-28,Downtown,4300
2024-01-07,Uptown,3100
2024-01-14,Uptown,3090
2024-01-21,Uptown,3080
2024-01-28,Uptown,3070
"""

RETAIL_FEB = """
date,store,revenue
2024-02-04,Downtown,4340
2024-02-11,Downtown,4370
2024-02-18,Downtown,4400
2024-02-25,Downtown,4440
2024-02-04,Uptown,3060
2024-02-11,Uptown,3050
2024-02-18,Uptown,3040
2024-02-25,Uptown,3020
"""

RETAIL_MAR = """
date,store,revenue
2024-03-03,Downtown,4480
2024-03-10,Downtown,4510
2024-03-17,Downtown,4550
2024-03-24,Downtown,4580
2024-03-03,Uptown,3010
2024-03-10,Uptown,3000
2024-03-17,Uptown,2990
2024-03-24,Uptown,2980
"""

_write_csv(_multi_dir / "retail_jan.csv", RETAIL_JAN)
_write_csv(_multi_dir / "retail_feb.csv", RETAIL_FEB)
_write_csv(_multi_dir / "retail_mar.csv", RETAIL_MAR)

# Duplicate of March data under a different filename — tests
# cross-file duplicate detection when combined with retail_mar.csv.
_write_csv(_multi_dir / "retail_mar_duplicate.csv", RETAIL_MAR)

# Same intent, mismatched column name — tests the schema mismatch
# warning when uploaded alongside retail_jan/feb/mar.csv.
RETAIL_APR_BAD_COLUMN = """
date,store,revenue_usd
2024-04-07,Downtown,4620
2024-04-14,Downtown,4660
2024-04-07,Uptown,2950
2024-04-14,Uptown,2930
"""
_write_csv(_multi_dir / "retail_apr_mismatched_column.csv", RETAIL_APR_BAD_COLUMN)

CREATORS_PART1 = """
date,platform,views
2025-02-03,YouTube,20000
2025-02-10,YouTube,20500
2025-02-03,TikTok,7000
2025-02-10,TikTok,7300
"""

CREATORS_PART2 = """
date,platform,views
2025-02-17,YouTube,21000
2025-02-24,YouTube,21600
2025-02-17,TikTok,7600
2025-02-24,TikTok,26000
"""

_write_csv(_multi_dir / "creators_part1.csv", CREATORS_PART1)
_write_csv(_multi_dir / "creators_part2.csv", CREATORS_PART2)

print("\nMulti-file test set created under ./test_data/multi_file/")
print("  retail_jan.csv + retail_feb.csv + retail_mar.csv")
print("    -> upload all 3 together for a clean combination test")
print("  retail_mar_duplicate.csv")
print("    -> add alongside the 3 above to test duplicate detection")
print("  retail_apr_mismatched_column.csv")
print("    -> add alongside the 3 above to test schema mismatch warning")
print("  creators_part1.csv + creators_part2.csv")
print("    -> upload together for a Creators-niche combination test")

print("\nAll test data files created under ./test_data/")
print("\nSummary:")
print("  retail/    - clean, currency-formatted, missing values,")
print("               wide-format, duplicates, high-cardinality")
print("  creators/  - clean, mixed date formats, sparse data")
print("  generic/   - SaaS MRR (CSV), fitness clients (JSON),")
print("               agency KPIs (Excel)")