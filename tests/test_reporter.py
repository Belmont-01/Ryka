import pandas as pd
from reporter import _sanitize, generate_pdf, _FPDF_AVAILABLE


def test_sanitize_em_dash():
    assert _sanitize("Growth \u2014 strong") == "Growth - strong"


def test_sanitize_smart_quotes():
    result = _sanitize("It\u2019s \u201cgreat\u201d")
    assert "'" in result and '"' in result


def test_sanitize_handles_non_string():
    assert _sanitize(123) == "123"


def test_generate_pdf_runs():
    if not _FPDF_AVAILABLE:
        return
    summary = pd.DataFrame([
        {"entity": "A", "start_value": 100, "end_value": 120, "change_pct": 20.0,
         "avg_volatility": 5.0, "outlier_count": 1, "periods": 8},
        {"entity": "B", "start_value": 200, "end_value": 180, "change_pct": -10.0,
         "avg_volatility": 2.0, "outlier_count": 0, "periods": 8},
    ])
    pdf_bytes = generate_pdf(summary, "**A** is growing \u2014 nice.", "Jan 1 - Feb 1", "Store", "Revenue")
    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 100
