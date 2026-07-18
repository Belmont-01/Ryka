"""
Ryka — connectors/shopify.py
Copyright (c) 2026 Ryan Kyalo. All Rights Reserved.
Contact: kenshiryan421@gmail.com

Shopify Admin API connector via Custom App access token.
"""

from datetime import date, timedelta
from typing import Dict, List, Optional

import pandas as pd
import streamlit as st

try:
    import requests
    _REQUESTS_AVAILABLE = True
except ImportError:
    _REQUESTS_AVAILABLE = False

API_VERSION = "2024-01"
PAGE_LIMIT = 250


class ShopifyError(RuntimeError):
    pass


def is_available() -> bool:
    return _REQUESTS_AVAILABLE


def normalize_shop_domain(shop: str) -> str:
    shop = shop.strip().lower().replace("https://", "").replace("http://", "").rstrip("/")
    if not shop.endswith(".myshopify.com"):
        shop = f"{shop}.myshopify.com"
    return shop


def _headers(access_token: str) -> Dict[str, str]:
    return {"X-Shopify-Access-Token": access_token, "Content-Type": "application/json"}


def _parse_link_header(link_header: str) -> Optional[str]:
    if not link_header:
        return None
    for part in link_header.split(","):
        if 'rel="next"' in part:
            return part.split(";")[0].strip().strip("<>")
    return None


def _fetch_all_orders(shop_domain: str, access_token: str, start: date, end: date) -> List[dict]:
    if not _REQUESTS_AVAILABLE:
        raise ShopifyError("Run: pip install requests")

    url = f"https://{shop_domain}/admin/api/{API_VERSION}/orders.json"
    params = {
        "status": "any",
        "created_at_min": start.isoformat(),
        "created_at_max": end.isoformat(),
        "limit": PAGE_LIMIT,
        "fields": "id,created_at,total_price,line_items,cancelled_at",
    }

    orders: List[dict] = []
    session = requests.Session()
    session.headers.update(_headers(access_token))

    next_url, next_params = url, params
    while next_url:
        try:
            resp = session.get(next_url, params=next_params, timeout=30)
        except requests.RequestException as exc:
            raise ShopifyError(f"Network error contacting Shopify: {exc}") from exc

        if resp.status_code == 401:
            raise ShopifyError("Invalid access token or missing read_orders scope.")
        if resp.status_code == 404:
            raise ShopifyError(f"Store '{shop_domain}' not found.")
        if resp.status_code == 429:
            raise ShopifyError("Rate limited by Shopify. Try again shortly.")
        if not resp.ok:
            raise ShopifyError(f"Shopify API error {resp.status_code}: {resp.text[:200]}")

        payload = resp.json()
        orders.extend(payload.get("orders", []))

        next_url = _parse_link_header(resp.headers.get("Link", ""))
        next_params = None

    return orders


@st.cache_data(ttl=600, show_spinner="Pulling orders from Shopify…")
def fetch_orders_df(shop: str, access_token: str, days_back: int = 90) -> pd.DataFrame:
    shop_domain = normalize_shop_domain(shop)
    end = date.today()
    start = end - timedelta(days=days_back)
    orders = _fetch_all_orders(shop_domain, access_token, start, end)

    if not orders:
        return pd.DataFrame(columns=["date", "product", "revenue"])

    rows = []
    for order in orders:
        if order.get("cancelled_at"):
            continue
        created = order.get("created_at")
        for item in order.get("line_items", []):
            rows.append({
                "date": created,
                "product": item.get("title") or "Unknown product",
                "revenue": float(item.get("price", 0) or 0) * int(item.get("quantity", 1) or 1),
            })

    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=["date", "product", "revenue"])

    df["date"] = pd.to_datetime(df["date"], utc=True, errors="coerce").dt.tz_localize(None)
    df["date"] = df["date"].dt.normalize()
    return df.dropna(subset=["date"])


def to_daily_revenue(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["date", "entity", "value"])
    daily = df.groupby("date", as_index=False)["revenue"].sum()
    daily["entity"] = "Store"
    return daily.rename(columns={"revenue": "value"})[["date", "entity", "value"]]


def to_product_revenue(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["date", "entity", "value"])
    totals = df.groupby("product")["revenue"].sum().sort_values(ascending=False)
    top_products = totals.head(top_n).index
    filtered = df[df["product"].isin(top_products)]
    grouped = filtered.groupby(["date", "product"], as_index=False)["revenue"].sum()
    return grouped.rename(columns={"product": "entity", "revenue": "value"})
