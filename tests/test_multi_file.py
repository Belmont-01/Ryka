"""
Ryka — tests/test_multi_file.py
Copyright (c) 2026 Ryan Kyalo. All Rights Reserved.

Tests processor.load_multiple_files and get_schema_mismatches —
covering successful combination, partial failure handling, and
schema mismatch detection.
"""

import io

import pandas as pd

from processor import load_multiple_files, get_schema_mismatches


def _file(name: str, data) -> io.BytesIO:
    if isinstance(data, str):
        data = data.encode("utf-8")
    buf = io.BytesIO(data)
    buf.name = name
    return buf


def test_combines_multiple_valid_files():
    f1 = _file("jan.csv", "date,store,revenue\n2024-01-01,A,100\n2024-01-08,A,110\n")
    f2 = _file("feb.csv", "date,store,revenue\n2024-02-01,A,120\n2024-02-08,A,130\n")

    combined, report, loaded = load_multiple_files([f1, f2])

    assert len(combined) == 4
    assert all(item["status"] == "ok" for item in report)
    assert len(loaded) == 2
    assert "_source_file" in combined.columns


def test_one_bad_file_does_not_block_others():
    good = _file("good.csv", "date,store,revenue\n2024-01-01,A,100\n")
    bad = _file("bad.xlsx", b"not a real excel file")

    combined, report, loaded = load_multiple_files([good, bad])

    statuses = {item["filename"]: item["status"] for item in report}
    assert statuses["good.csv"] == "ok"
    assert statuses["bad.xlsx"] == "error"
    assert len(combined) == 1


def test_empty_file_is_reported_not_crashed():
    empty = _file("empty.csv", "date,store,revenue\n")
    combined, report, loaded = load_multiple_files([empty])

    assert report[0]["status"] == "empty"
    assert combined.empty


def test_schema_mismatch_detected():
    f1 = pd.DataFrame({"date": ["2024-01-01"], "store": ["A"], "revenue": [100]})
    f2 = pd.DataFrame({"date": ["2024-02-01"], "store": ["A"], "revenue_usd": [120]})

    result = get_schema_mismatches([("jan.csv", f1), ("feb.csv", f2)])

    assert len(result) == 1
    assert "feb.csv" in result[0]


def test_no_mismatch_warning_for_single_file():
    f1 = pd.DataFrame({"date": ["2024-01-01"], "store": ["A"], "revenue": [100]})
    assert get_schema_mismatches([("jan.csv", f1)]) == []


def test_no_mismatch_warning_for_identical_schemas():
    f1 = pd.DataFrame({"date": ["2024-01-01"], "store": ["A"], "revenue": [100]})
    f2 = pd.DataFrame({"date": ["2024-02-01"], "store": ["B"], "revenue": [200]})
    assert get_schema_mismatches([("jan.csv", f1), ("feb.csv", f2)]) == []