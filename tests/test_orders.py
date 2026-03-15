import pytest
from httpx import AsyncClient

API_PREFIX = "/api/v1"


def _order_payload(email: str = "customer@example.com") -> dict:
    return {
        "customer_email": email,
        "currency": "usd",
        "tax_amount": "4.00",
        "shipping_amount": "5.00",
        "discount_amount": "0.00",
        "shipping_name": "John Doe",
        "shipping_line1": "10 Main St",
        "shipping_line2": None,
        "shipping_city": "Seattle",
        "shipping_state": "WA",
        "shipping_postal_code": "98101",
        "shipping_country": "US",
        "notes": "Handle with care",
        "items": [
            {
                "sku": "SKU-1",
                "product_name": "Widget",
                "quantity": 2,
                "unit_price": "10.50",
            }
        ],
    }


@pytest.mark.asyncio
async def test_create_order(client: AsyncClient):
    response = await client.post(f"{API_PREFIX}/orders/", json=_order_payload())
    assert response.status_code == 201
    data = response.json()
    assert data["order_number"].startswith("ORD-")
    assert data["customer_email"] == "customer@example.com"
    assert data["status"] == "pending"
    assert data["currency"] == "USD"
    assert data["subtotal_amount"] == "21.00"
    assert data["total_amount"] == "30.00"
    assert len(data["items"]) == 1


@pytest.mark.asyncio
async def test_create_order_requires_items(client: AsyncClient):
    payload = _order_payload()
    payload["items"] = []
    response = await client.post(f"{API_PREFIX}/orders/", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_order_invalid_email(client: AsyncClient):
    payload = _order_payload(email="bad-email")
    response = await client.post(f"{API_PREFIX}/orders/", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_orders(client: AsyncClient):
    await client.post(f"{API_PREFIX}/orders/", json=_order_payload())
    response = await client.get(f"{API_PREFIX}/orders/?limit=10&offset=0")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert len(data["items"]) >= 1


@pytest.mark.asyncio
async def test_get_order_by_number(client: AsyncClient):
    created = (await client.post(f"{API_PREFIX}/orders/", json=_order_payload())).json()
    order_number = created["order_number"]

    response = await client.get(f"{API_PREFIX}/orders/by-number/{order_number}")
    assert response.status_code == 200
    data = response.json()
    assert data["order_number"] == order_number
    assert data["items"][0]["sku"] == "SKU-1"


@pytest.mark.asyncio
async def test_get_order_not_found(client: AsyncClient):
    response = await client.get(f"{API_PREFIX}/orders/by-number/ORD-DOES-NOT-EXIST")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_order_replaces_items_and_recalculates_total(client: AsyncClient):
    created = (await client.post(f"{API_PREFIX}/orders/", json=_order_payload())).json()
    order_id = created["id"]

    response = await client.put(
        f"{API_PREFIX}/orders/{order_id}",
        json={
            "discount_amount": "2.00",
            "items": [
                {
                    "sku": "SKU-2",
                    "product_name": "Premium Widget",
                    "quantity": 1,
                    "unit_price": "50.00",
                }
            ],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["subtotal_amount"] == "50.00"
    assert data["total_amount"] == "57.00"
    assert len(data["items"]) == 1
    assert data["items"][0]["sku"] == "SKU-2"


@pytest.mark.asyncio
async def test_update_locked_order_only_allows_notes(client: AsyncClient):
    created = (await client.post(f"{API_PREFIX}/orders/", json=_order_payload())).json()
    order_id = created["id"]

    lock_response = await client.put(
        f"{API_PREFIX}/orders/{order_id}",
        json={"status": "shipped"},
    )
    assert lock_response.status_code == 200

    blocked_response = await client.put(
        f"{API_PREFIX}/orders/{order_id}",
        json={"shipping_city": "Tacoma"},
    )
    assert blocked_response.status_code == 400

    notes_response = await client.put(
        f"{API_PREFIX}/orders/{order_id}",
        json={"notes": "Updated post-shipping note"},
    )
    assert notes_response.status_code == 200
    assert notes_response.json()["notes"] == "Updated post-shipping note"


@pytest.mark.asyncio
async def test_delete_order(client: AsyncClient):
    created = (await client.post(f"{API_PREFIX}/orders/", json=_order_payload())).json()
    order_id = created["id"]
    order_number = created["order_number"]

    response = await client.delete(f"{API_PREFIX}/orders/{order_id}")
    assert response.status_code == 204

    follow_up = await client.get(f"{API_PREFIX}/orders/by-number/{order_number}")
    assert follow_up.status_code == 404


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
