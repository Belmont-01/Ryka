from unittest.mock import patch, MagicMock
from connectors import shopify as sc


def _mock_response(orders, link_header=""):
    resp = MagicMock()
    resp.ok = True
    resp.status_code = 200
    resp.headers = {"Link": link_header}
    resp.json.return_value = {"orders": orders}
    return resp


def test_normalize_shop_domain():
    assert sc.normalize_shop_domain("my-store") == "my-store.myshopify.com"
    assert sc.normalize_shop_domain("https://my-store.myshopify.com/") == "my-store.myshopify.com"


def test_pagination_and_aggregation():
    page1 = [{"created_at": "2025-01-06T10:00:00-05:00", "cancelled_at": None,
              "line_items": [{"title": "Mug", "price": "10.00", "quantity": 2}]}]
    page2 = [{"created_at": "2025-01-06T12:00:00-05:00", "cancelled_at": None,
              "line_items": [{"title": "Tote Bag", "price": "20.00", "quantity": 1}]}]

    with patch("connectors.shopify.requests.Session") as MockSession:
        MockSession.return_value.get.side_effect = [
            _mock_response(page1, '<https://x/next>; rel="next"'),
            _mock_response(page2, ""),
        ]
        sc.fetch_orders_df.clear()
        df = sc.fetch_orders_df("my-store", "fake-token", days_back=30)

    assert len(df) == 2
    daily = sc.to_daily_revenue(df)
    assert daily["value"].sum() == 40.0
    products = sc.to_product_revenue(df)
    assert set(products["entity"]) == {"Mug", "Tote Bag"}
