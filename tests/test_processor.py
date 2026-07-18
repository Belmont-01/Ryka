import pandas as pd
from processor import guess_column, process_data, build_summary, generate_insight_text


def test_guess_column_exact():
    assert guess_column(["Date", "Store", "Revenue"], ["date"]) == "Date"


def test_guess_column_substring():
    assert guess_column(["order_date", "amount"], ["date"]) == "order_date"


def test_guess_column_none():
    assert guess_column(["a", "b"], ["date"]) is None


def _sample_df():
    dates = pd.date_range("2024-01-01", periods=8, freq="W")
    return pd.DataFrame({
        "date": list(dates) * 2,
        "store": ["A"] * 8 + ["B"] * 8,
        "revenue": [100, 105, 110, 108, 300, 115, 120, 125] + [50, 48, 47, 46, 45, 44, 43, 42],
    })


def test_process_data_schema():
    df = process_data(_sample_df(), "date", "revenue", "store", window=3)
    expected = {"date", "entity", "value", "ma", "pct_change", "volatility", "zscore", "is_outlier"}
    assert expected.issubset(df.columns)
    assert len(df) == 16


def test_process_data_sorted_per_entity():
    df = process_data(_sample_df(), "date", "revenue", "store", window=3)
    for _, group in df.groupby("entity"):
        assert group["date"].is_monotonic_increasing


def test_outlier_detection_flags_spike():
    df = process_data(_sample_df(), "date", "revenue", "store", window=3)
    a_group = df[df["entity"] == "A"]
    assert a_group["is_outlier"].sum() >= 1


def test_build_summary_shape():
    df = process_data(_sample_df(), "date", "revenue", "store", window=3)
    summary = build_summary(df)
    assert len(summary) == 2
    assert "change_pct" in summary.columns


def test_generate_insight_text_not_empty():
    df = process_data(_sample_df(), "date", "revenue", "store", window=3)
    summary = build_summary(df)
    text = generate_insight_text(summary, "Store", "Revenue")
    assert "**" in text
    assert len(text) > 0


def test_currency_stripping():
    df = pd.DataFrame({
        "date": pd.date_range("2024-01-01", periods=4, freq="W"),
        "store": ["A"] * 4,
        "revenue": ["$1,000", "$1,200", "$1,100", "$1,300"],
    })
    out = process_data(df, "date", "revenue", "store", window=2)
    assert out["value"].iloc[0] == 1000.0


def test_no_fillna_zero_bug():
    df = pd.DataFrame({
        "date": pd.date_range("2024-01-01", periods=4, freq="W"),
        "store": ["A"] * 4,
        "revenue": [100, None, None, 130],
    })
    out = process_data(df, "date", "revenue", "store", window=2)
    assert 0 not in out["value"].values
    assert out["value"].iloc[1] == 100
