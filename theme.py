"""
Ryka — theme.py
Copyright (c) 2026 Ryan Kyalo. All Rights Reserved.
Contact: kenshiryan421@gmail.com

Single source of truth for design tokens.
"""

BG_APP = "#090B10"
BG_SIDEBAR = "#0C0F17"
BG_SURFACE = "#0F1219"
BORDER = "#1C2035"

PURPLE = "#9B5DE5"
PURPLE_DIM = "rgba(155,93,229,0.08)"
PURPLE_BORDER = "rgba(155,93,229,0.22)"

CYAN = "#00C2D1"
GREEN = "#34D399"
RED = "#F87171"
AMBER = "#FFC857"

TEXT_PRI = "#E2E4F0"
TEXT_MUT = "#434966"
TEXT_BODY = "#9B9FC8"

CHART_COLORS = ["#9B5DE5", "#00C2D1", "#F15BB5", "#FFC857", "#34D399", "#60A5FA"]

FONT_UI = "-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
FONT_MONO = "'JetBrains Mono', 'Courier New', monospace"


def section_label_html(text: str) -> str:
    return (
        f'<div style="font-family:{FONT_UI};font-size:9px;text-transform:uppercase;'
        f'letter-spacing:0.1em;color:{PURPLE};margin-bottom:4px;">{text}</div>'
    )
