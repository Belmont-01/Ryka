"""
Ryka — reporter.py
Copyright (c) 2026 Ryan Kyalo. All Rights Reserved.
Contact: kenshiryan421@gmail.com

Automated PDF report generator using fpdf2.
"""

import re

import pandas as pd

try:
    from fpdf import FPDF, XPos, YPos
    _FPDF_AVAILABLE = True
except ImportError:
    _FPDF_AVAILABLE = False

    class FPDF:
        def __init__(self, *args, **kwargs):
            pass

    class XPos:
        LMARGIN = None

    class YPos:
        NEXT = None


PURPLE = (155, 93, 229)
TEXT_MUT = (67, 73, 102)


def _sanitize(text) -> str:
    if not isinstance(text, str):
        text = str(text)

    replacements = {
        "\u2014": "-", "\u2013": "-",
        "\u2018": "'", "\u2019": "'",
        "\u201c": '"', "\u201d": '"',
        "\u2192": "->", "\u2190": "<-",
        "\u2026": "...", "\u2022": "-",
    }
    for bad, good in replacements.items():
        text = text.replace(bad, good)

    return text.encode("latin-1", errors="replace").decode("latin-1")


class _RykaPDF(FPDF):
    def header(self):
        if not _FPDF_AVAILABLE:
            return
        self.set_fill_color(*PURPLE)
        self.rect(0, 0, 210, 4, "F")
        self.set_y(10)
        self.set_font("Helvetica", "B", 16)
        self.set_text_color(20, 20, 20)
        self.cell(0, 8, _sanitize("RYKA"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*TEXT_MUT)
        self.cell(0, 5, _sanitize("PERFORMANCE INTELLIGENCE"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(4)

    def footer(self):
        if not _FPDF_AVAILABLE:
            return
        self.set_y(-15)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*TEXT_MUT)
        self.cell(0, 10, _sanitize(f"Built by Ryan Kyalo · Ryka Performance Intelligence · Page {self.page_no()}"), align="C")

    def section_label(self, text: str):
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(*PURPLE)
        self.cell(0, 6, _sanitize(text.upper()), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(20, 20, 20)
        self.ln(1)


def generate_pdf(
    summary_df: pd.DataFrame,
    insight_text: str,
    date_range_str: str,
    entity_label: str = "Group",
    value_label: str = "Value",
    chart_image_path: str = None,
) -> bytes:
    if not _FPDF_AVAILABLE:
        raise RuntimeError("fpdf2 is not installed. Run: pip install fpdf2")

    pdf = _RykaPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 8, _sanitize("Performance Report"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(*TEXT_MUT)
    pdf.cell(0, 6, _sanitize(date_range_str), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(20, 20, 20)
    pdf.ln(4)

    if not summary_df.empty:
        pdf.section_label("Key Metrics")
        top = summary_df.iloc[0]
        trailing = summary_df.iloc[-1]
        avg_change = summary_df["change_pct"].mean()
        total_outliers = int(summary_df["outlier_count"].sum())

        pdf.set_font("Helvetica", "", 10)
        for line in [
            f"Top Performer: {top['entity']} ({top['change_pct']:+.1f}%)",
            f"Trailing {entity_label}: {trailing['entity']} ({trailing['change_pct']:+.1f}%)",
            f"Average Change: {avg_change:+.1f}%",
            f"Outlier Periods: {total_outliers}",
        ]:
            pdf.cell(0, 6, _sanitize(line), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(4)

    pdf.section_label("Insights")
    pdf.set_font("Helvetica", "", 10)
    plain_insight = re.sub(r"\*\*(.*?)\*\*", r"\1", insight_text)
    plain_insight = re.sub(r"[^\x00-\x7F]+", "", plain_insight)
    pdf.multi_cell(0, 6, _sanitize(plain_insight))
    pdf.ln(4)

    if chart_image_path:
        pdf.section_label("Trend")
        try:
            pdf.image(chart_image_path, w=180)
        except Exception:
            pdf.set_font("Helvetica", "I", 9)
            pdf.cell(0, 6, _sanitize("(Chart image unavailable)"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.add_page()
    pdf.section_label(f"{entity_label} Summary")

    if not summary_df.empty:
        col_names = ["Entity", "Start", "End", "Change %", "Volatility", "Outliers"]
        col_widths = [45, 30, 30, 25, 30, 25]

        pdf.set_font("Helvetica", "B", 9)
        pdf.set_fill_color(240, 240, 245)
        for name, width in zip(col_names, col_widths):
            pdf.cell(width, 7, _sanitize(name), border=1, fill=True)
        pdf.ln()

        pdf.set_font("Helvetica", "", 9)
        for _, row in summary_df.iterrows():
            vol = row.get("avg_volatility", 0)
            pdf.cell(col_widths[0], 6, _sanitize(str(row["entity"])[:20]), border=1)
            pdf.cell(col_widths[1], 6, _sanitize(f"{row['start_value']:,.1f}"), border=1)
            pdf.cell(col_widths[2], 6, _sanitize(f"{row['end_value']:,.1f}"), border=1)
            pdf.cell(col_widths[3], 6, _sanitize(f"{row['change_pct']:+.1f}%"), border=1)
            pdf.cell(col_widths[4], 6, _sanitize(f"{vol:.1f}%" if pd.notna(vol) else "-"), border=1)
            pdf.cell(col_widths[5], 6, _sanitize(str(int(row["outlier_count"]))), border=1)
            pdf.ln()

    output = pdf.output()
    if isinstance(output, str):
        output = output.encode("latin-1", errors="replace")
    return bytes(output)