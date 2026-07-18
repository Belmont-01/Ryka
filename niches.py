"""
Ryka — niches.py
Copyright (c) 2026 Ryan Kyalo. All Rights Reserved.
Contact: kenshiryan421@gmail.com

Phase 2: niche presets.
"""

from dataclasses import dataclass
from typing import List

import streamlit as st


@dataclass(frozen=True)
class NichePreset:
    id: str
    label: str
    tagline: str
    entity_label: str
    value_label: str
    date_candidates: List[str]
    value_candidates: List[str]
    entity_candidates: List[str]
    sample_path: str
    metric_card_titles: List[str]


NICHES = {
    "generic": NichePreset(
        id="generic",
        label="Ryka (Generic)",
        tagline="Performance Intelligence",
        entity_label="Group",
        value_label="Value",
        date_candidates=["date", "period", "day", "week", "month"],
        value_candidates=["value", "revenue", "sales", "amount"],
        entity_candidates=["entity", "store", "group", "category", "name"],
        sample_path="data/sample_data.csv",
        metric_card_titles=["Avg Value", "Top Performer", "Trailing Group", "Outlier Periods"],
    ),
    "creators": NichePreset(
        id="creators",
        label="Ryka for Creators",
        tagline="Content Performance Intelligence",
        entity_label="Platform",
        value_label="Engagement",
        date_candidates=["date", "upload_date", "published_at", "week"],
        value_candidates=["views", "engagement", "watch_time", "impressions"],
        entity_candidates=["platform", "channel", "content_type", "account"],
        sample_path="data/sample_creators.csv",
        metric_card_titles=["Avg Engagement", "Top Platform", "Slowing Platform", "Viral Spikes"],
    ),
    "retail": NichePreset(
        id="retail",
        label="Ryka for Retail",
        tagline="Store Performance Intelligence",
        entity_label="Store",
        value_label="Revenue",
        date_candidates=["date", "order_date", "week"],
        value_candidates=["revenue", "sales", "weekly_revenue", "total"],
        entity_candidates=["store", "location", "branch"],
        sample_path="data/sample_data.csv",
        metric_card_titles=["Avg Revenue", "Top Store", "Trailing Store", "Outlier Weeks"],
    ),
}

DEFAULT_NICHE = "generic"


def get_niche(niche_id: str) -> NichePreset:
    return NICHES.get(niche_id, NICHES[DEFAULT_NICHE])


def niche_selector(default: str = DEFAULT_NICHE) -> NichePreset:
    query_niche = st.query_params.get("niche", default)
    ids = list(NICHES.keys())
    labels = [NICHES[i].label for i in ids]
    idx = ids.index(query_niche) if query_niche in ids else ids.index(default)

    choice_label = st.sidebar.selectbox("Dashboard Type", labels, index=idx)
    choice_id = ids[labels.index(choice_label)]
    st.query_params["niche"] = choice_id
    return NICHES[choice_id]
