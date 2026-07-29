"""
Ryka — branding.py
Copyright (c) 2026 Ryan Kyalo. All Rights Reserved.
Contact: kenshiryan421@gmail.com

White-label overrides for client/reseller deployments. Reads an
optional [branding] block from st.secrets; falls back to Ryka
defaults if unset, so this is fully optional and never breaks a
deployment that doesn't configure it — matches the same defensive
pattern already used in auth.py for APP_PASSWORD.
"""

import streamlit as st


def get_branding() -> dict:
    cfg = st.secrets.get("branding", {})
    return {
        "wordmark": cfg.get("wordmark", "RYKA"),
        "footer_text": cfg.get(
            "footer_text",
            "Built by Ryan Kyalo · Ryka Performance Intelligence · © 2026",
        ),
        "pdf_cta": cfg.get(
            "pdf_cta",
            "Want a live, always-updated version of this dashboard? "
            "Contact kenshiryan421@gmail.com for a free audit.",
        ),
    }