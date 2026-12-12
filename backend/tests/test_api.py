import pytest


@pytest.mark.asyncio
async def test_health_and_catalog(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    cat = await client.get("/api/v1/products")
    assert cat.status_code == 200
    assert len(cat.json()) >= 3


@pytest.mark.asyncio
async def test_url_comparison_and_price_history(client):
    resp = await client.post(
        "/api/v1/compare/url",
        json={
            "url": "https://www.amazon.in/dp/B0CHX2F5QT",
            "eligibility": {"bank_name": "HDFC", "card_type": "CREDIT"},
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["detected_retailer"] == "amazon_in"
    assert len(data["comparisons"]) == 4
    assert data["best_deal"] is not None
    variant_id = data["product"]["id"]

    hist = await client.get(f"/api/v1/products/{variant_id}/price-history")
    assert hist.status_code == 200
    assert len(hist.json()["series"]) == 4


@pytest.mark.asyncio
async def test_auth_wishlist_alert_and_dashboard_flow(client):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "tester@example.com",
            "full_name": "Test Shopper",
            "password": "StrongPassword123!",
            "preferred_bank": "HDFC",
        },
    )
    assert reg.status_code == 201

    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "tester@example.com", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Add variant 1 to wishlist
    w = await client.post("/api/v1/wishlist", json={"product_variant_id": 1, "notes": "Wait for sale"}, headers=headers)
    assert w.status_code == 201

    # Create target price alert high enough to trigger immediate notification
    a = await client.post("/api/v1/alerts", json={"product_variant_id": 1, "target_price": 75000}, headers=headers)
    assert a.status_code == 201

    dash = await client.get("/api/v1/dashboard/summary", headers=headers)
    assert dash.status_code == 200
    summary = dash.json()
    assert summary["wishlist_count"] == 1
    assert summary["active_alerts_count"] == 1
    assert summary["unread_notifications_count"] >= 1
