"""Cart server-side sync tests (Giai đoạn 5)."""


# ============================================================================
# AUTH guards
# ============================================================================
def test_get_cart_requires_auth(client):
    r = client.get("/api/cart")
    assert r.status_code == 401


def test_sync_requires_auth(client):
    r = client.post("/api/cart/sync", json={"items": []})
    assert r.status_code == 401


# ============================================================================
# Empty cart initially
# ============================================================================
def test_empty_cart_returns_no_items(client, user_headers):
    # Make sure we start clean (clear)
    client.delete("/api/cart", headers=user_headers)
    r = client.get("/api/cart", headers=user_headers)
    assert r.status_code == 200
    assert r.json()["data"]["total"] == 0
    assert r.json()["data"]["items"] == []


# ============================================================================
# Set / update / remove
# ============================================================================
def test_set_item_quantity(client, user_headers):
    r = client.put("/api/cart/1", headers=user_headers, json={"quantity": 3})
    assert r.status_code == 200

    cart = client.get("/api/cart", headers=user_headers).json()["data"]
    item = next((i for i in cart["items"] if i["ProductID"] == 1), None)
    assert item is not None
    assert item["Quantity"] == 3


def test_set_item_unknown_product(client, user_headers):
    r = client.put("/api/cart/9999", headers=user_headers, json={"quantity": 1})
    assert r.status_code == 404


def test_set_item_quantity_zero_removes(client, user_headers):
    # Add product 2 first
    client.put("/api/cart/2", headers=user_headers, json={"quantity": 2})
    # Set 0 → remove
    r = client.put("/api/cart/2", headers=user_headers, json={"quantity": 0})
    assert r.status_code == 200

    cart = client.get("/api/cart", headers=user_headers).json()["data"]
    found = any(i["ProductID"] == 2 for i in cart["items"])
    assert not found


def test_set_quantity_exceeds_stock(client, user_headers):
    """Glutamine 300g (id=5 trong seed) StockQty=0 → set > stock fail."""
    r = client.put("/api/cart/5", headers=user_headers, json={"quantity": 1})
    assert r.status_code == 400


def test_remove_item(client, user_headers):
    client.put("/api/cart/3", headers=user_headers, json={"quantity": 2})
    r = client.delete("/api/cart/3", headers=user_headers)
    assert r.status_code == 200


# ============================================================================
# Sync (merge with localStorage)
# ============================================================================
def test_sync_empty_local(client, user_headers):
    """User chưa có gì trong cart, sync với local rỗng → empty result."""
    client.delete("/api/cart", headers=user_headers)
    r = client.post("/api/cart/sync", headers=user_headers,
                    json={"items": []})
    assert r.status_code == 200
    assert r.json()["data"]["items"] == []


def test_sync_local_to_empty_server(client, user_headers):
    """Local có 2 items, server rỗng → merge thành full."""
    client.delete("/api/cart", headers=user_headers)
    r = client.post("/api/cart/sync", headers=user_headers, json={
        "items": [
            {"product_id": 1, "quantity": 2},
            {"product_id": 2, "quantity": 1},
        ],
    })
    assert r.status_code == 200
    items = r.json()["data"]["items"]
    assert len(items) == 2
    quantities = {i["ProductID"]: i["Quantity"] for i in items}
    assert quantities[1] == 2
    assert quantities[2] == 1


def test_sync_max_wins(client, user_headers):
    """Server có item qty=1, local có qty=5 → merge max=5."""
    client.delete("/api/cart", headers=user_headers)
    # Set server first
    client.put("/api/cart/1", headers=user_headers, json={"quantity": 1})

    # Sync với local qty=5
    r = client.post("/api/cart/sync", headers=user_headers, json={
        "items": [{"product_id": 1, "quantity": 5}],
    })
    items = r.json()["data"]["items"]
    item = next((i for i in items if i["ProductID"] == 1), None)
    assert item["Quantity"] == 5


def test_sync_skips_invalid_products(client, user_headers):
    """Sản phẩm không tồn tại / quantity âm → skip, không fail toàn request."""
    client.delete("/api/cart", headers=user_headers)
    r = client.post("/api/cart/sync", headers=user_headers, json={
        "items": [
            {"product_id": 1, "quantity": 1},      # OK
            {"product_id": 9999, "quantity": 1},   # Unknown
        ],
    })
    # Pydantic validate quantity >= 1 nên 9999 vẫn pass schema, server skip ở merge
    # request OK
    assert r.status_code == 200
    items = r.json()["data"]["items"]
    # Ít nhất product 1 thành công
    assert any(i["ProductID"] == 1 for i in items)


# ============================================================================
# Clear all
# ============================================================================
def test_clear_cart(client, user_headers):
    client.put("/api/cart/1", headers=user_headers, json={"quantity": 1})
    client.put("/api/cart/2", headers=user_headers, json={"quantity": 1})
    r = client.delete("/api/cart", headers=user_headers)
    assert r.status_code == 200

    cart = client.get("/api/cart", headers=user_headers).json()["data"]
    assert cart["items"] == []
