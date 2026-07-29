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

CYAN = "#00C2D1"
GREEN = "#34D399"
RED = "#F87171"
AMBER = "#FFC857"

TEXT_PRI = "#E2E4F0"
TEXT_MUT = "#434966"
TEXT_BODY = "#9B9FC8"

# Expanded vibrant, colorblind-friendly palette for charts
CHART_COLORS = [
    "#9B5DE5", "#00C2D1", "#F15BB5", "#FFC857", "#34D399", 
    "#60A5FA", "#F87171", "#A78BFA", "#4ADE80", "#FB923C"
]

FONT_UI = "-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
FONT_MONO = "'JetBrains Mono', 'Courier New', monospace"

# Accent theme presets
ACCENT_THEMES = {
    "Ryka Violet": {"primary": "#9B5DE5", "hover": "#B47DF2", "shadow": "rgba(155, 93, 229, 0.3)"},
    "Neon Cyan": {"primary": "#00C2D1", "hover": "#33D8E6", "shadow": "rgba(0, 194, 209, 0.3)"},
    "Creator Pink": {"primary": "#F15BB5", "hover": "#F87CC8", "shadow": "rgba(241, 91, 181, 0.3)"},
    "Matrix Green": {"primary": "#34D399", "hover": "#5DE4AC", "shadow": "rgba(52, 211, 153, 0.3)"},
    "Solar Amber": {"primary": "#FFC857", "hover": "#FFD57A", "shadow": "rgba(255, 200, 87, 0.3)"},
    "Royal Blue": {"primary": "#60A5FA", "hover": "#93C5FD", "shadow": "rgba(96, 165, 250, 0.3)"}
}

def section_label_html(text: str, color: str = "#9B5DE5") -> str:
    """Tiny uppercase purple eyebrow label used above every section."""
    return (
        f'<div style="font-family:{FONT_UI};font-size:9px;text-transform:uppercase;'
        f'letter-spacing:0.1em;color:{color};margin-bottom:4px;">{text}</div>'
    )