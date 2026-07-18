import pandas as pd
from checker import run_health_check


def test_low_row_count_warning():
    df = pd.DataFrame({"date": ["2024-01-01", "2024-01-08"], "store": ["A", "A"], "revenue": [100, 110]})
    checks = run_health_check(df, "date", "revenue", "store")
    assert any(c.severity == "warning" and "rows" in c.message.lower() for c in checks)


def test_unparseable_dates_error():
    df = pd.DataFrame({
        "date": ["not-a-date"] * 8 + ["2024-01-01"],
        "store": ["A"] * 9,
        "revenue": list(range(9)),
    })
    checks = run_health_check(df, "date", "revenue", "store")
    assert any(c.severity == "error" for c in checks)


def test_high_entity_cardinality_warning():
    df = pd.DataFrame({
        "date": pd.date_range("2024-01-01", periods=20, freq="D"),
        "store": [f"Store{i}" for i in range(20)],
        "revenue": range(20),
    })
    checks = run_health_check(df, "date", "revenue", "store")
    assert any("groups" in c.message.lower() for c in checks)


def test_clean_data_no_errors():
    df = pd.DataFrame({
        "date": pd.date_range("2024-01-01", periods=10, freq="W"),
        "store": ["A"] * 10,
        "revenue": range(100, 110),
    })
    checks = run_health_check(df, "date", "revenue", "store")
    assert not any(c.severity == "error" for c in checks)
