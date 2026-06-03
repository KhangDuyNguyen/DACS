"""Coupons tests (Giai đoạn 3)."""


def test_validate_coupon_requires_auth(client):
    r = client.post("/api/coupons/validate", json={"code": "WELCOME10", "subtotal": 100000})
    assert r.status_code == 401


def test_validate_welcome10_basic(client, user_headers):
    """WELCOME10: 10% off, no min, không hết hạn → OK."""
    r = client.post("/api/coupons/validate", headers=user_headers, json={
        "code": "WELCOME10", "subtotal": 100000,
    })
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["discount_percent"] == 10
    assert data["discount_amount"] == 10000
    assert data["final_total"] == 90000


def test_validate_vip20_min_amount(client, user_headers):
    """VIP20 yêu cầu subtotal >= 500k."""
    r1 = client.post("/api/coupons/validate", headers=user_headers, json={
        "code": "VIP20", "subtotal": 100000,    # < 500k → fail
    })
    assert r1.status_code == 400
    assert "tối thiểu" in r1.json()["message"].lower()

    r2 = client.post("/api/coupons/validate", headers=user_headers, json={
        "code": "VIP20", "subtotal": 1000000,   # >= 500k → OK
    })
    assert r2.status_code == 200
    assert r2.json()["data"]["discount_amount"] == 200000


def test_validate_unknown_code(client, user_headers):
    r = client.post("/api/coupons/validate", headers=user_headers, json={
        "code": "NOTREAL", "subtotal": 100000,
    })
    assert r.status_code == 400
    assert "không tồn tại" in r.json()["message"].lower()


def test_validate_expired(client, user_headers):
    r = client.post("/api/coupons/validate", headers=user_headers, json={
        "code": "EXPIRED5", "subtotal": 100000,
    })
    assert r.status_code == 400
    assert "hết hạn" in r.json()["message"].lower()


def test_validate_used_out(client, user_headers):
    r = client.post("/api/coupons/validate", headers=user_headers, json={
        "code": "USEDOUT", "subtotal": 100000,
    })
    assert r.status_code == 400
    assert "hết lượt" in r.json()["message"].lower()


def test_apply_coupon_at_checkout(client, user_headers):
    """End-to-end: tạo order với coupon → discount applied."""
    r = client.post("/api/orders", headers=user_headers, json={
        "items": [{"product_id": 4, "quantity": 1}],   # Thảm Yoga 290k
        "shipping_address": "123 ABC",
        "customer_name": "Tester", "customer_phone": "0900000000",
        "coupon_code": "WELCOME10",
    })
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["coupon_code"] == "WELCOME10"
    assert data["discount"] == 29000   # 10% of 290k
    assert data["total"] == 261000


def test_apply_invalid_coupon_at_checkout_fails(client, user_headers):
    r = client.post("/api/orders", headers=user_headers, json={
        "items": [{"product_id": 4, "quantity": 1}],
        "shipping_address": "123 ABC",
        "customer_name": "X", "customer_phone": "0901111111",
        "coupon_code": "EXPIRED5",
    })
    assert r.status_code == 400


def test_admin_can_create_coupon(client, admin_headers):
    r = client.post("/api/coupons", headers=admin_headers, json={
        "code": "NEWCODE", "discount_percent": 15, "min_amount": 0,
    })
    assert r.status_code == 200


def test_user_cannot_create_coupon(client, user_headers):
    r = client.post("/api/coupons", headers=user_headers, json={
        "code": "HACKER", "discount_percent": 90,
    })
    assert r.status_code == 403
