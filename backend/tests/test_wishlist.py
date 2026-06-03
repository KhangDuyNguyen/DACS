"""Wishlist tests (Giai đoạn 3)."""


def test_wishlist_requires_auth(client):
    r = client.get("/api/wishlist")
    assert r.status_code == 401


def test_wishlist_seed_has_one(client, user_headers):
    """vana@ trong seed đã thích product 3 (Tạ tay)."""
    r = client.get("/api/wishlist", headers=user_headers)
    assert r.status_code == 200
    items = r.json()["data"]["items"]
    assert any(it["ProductID"] == 3 for it in items)


def test_wishlist_add_new_product(client, user_headers):
    """Thêm product 4 vào wishlist."""
    r = client.post("/api/wishlist/4", headers=user_headers)
    assert r.status_code == 200
    assert r.json()["data"]["added"] is True


def test_wishlist_add_idempotent(client, user_headers):
    """Thêm cùng product 2 lần → lần 2 added=False."""
    r1 = client.post("/api/wishlist/2", headers=user_headers)
    assert r1.status_code == 200

    r2 = client.post("/api/wishlist/2", headers=user_headers)
    assert r2.status_code == 200
    assert r2.json()["data"]["added"] is False


def test_wishlist_add_unknown_product(client, user_headers):
    r = client.post("/api/wishlist/9999", headers=user_headers)
    assert r.status_code == 404


def test_wishlist_remove(client, user_headers):
    """Add product 5 rồi remove."""
    client.post("/api/wishlist/5", headers=user_headers)
    r = client.delete("/api/wishlist/5", headers=user_headers)
    assert r.status_code == 200

    # Confirm removed
    items = client.get("/api/wishlist", headers=user_headers).json()["data"]["items"]
    assert not any(it["ProductID"] == 5 for it in items)
