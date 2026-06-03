"""Admin endpoints tests — quyền + CRUD products + order status."""


def test_admin_can_get_stats(client, admin_headers):
    r = client.get("/api/admin/stats", headers=admin_headers)
    assert r.status_code == 200
    body = r.json()["data"]
    assert "total_users" in body
    assert "total_orders" in body
    assert "total_revenue" in body
    assert "revenue_daily" in body


def test_user_cannot_get_stats(client, user_headers):
    r = client.get("/api/admin/stats", headers=user_headers)
    assert r.status_code == 403
    assert r.json()["success"] is False


def test_anonymous_cannot_get_stats(client):
    r = client.get("/api/admin/stats")
    assert r.status_code == 401


def test_admin_create_product(client, admin_headers):
    payload = {
        "name": "Test Whey 1kg",
        "category": "Thực phẩm",
        "price": 590000,
        "original_price": 690000,
        "stock_qty": 30,
        "description": "Sản phẩm test",
        "image_url": None,
    }
    r = client.post("/api/admin/products", headers=admin_headers, json=payload)
    assert r.status_code == 200
    pid = r.json()["data"]["product_id"]
    assert pid > 0

    # Verify product xuất hiện
    r2 = client.get(f"/api/products/{pid}")
    assert r2.status_code == 200
    assert r2.json()["data"]["Name"] == "Test Whey 1kg"


def test_admin_update_product(client, admin_headers):
    # Tạo trước rồi update
    create = client.post("/api/admin/products", headers=admin_headers, json={
        "name": "Tạm thời", "category": "Thiết bị", "price": 100000, "stock_qty": 5,
    })
    pid = create.json()["data"]["product_id"]
    upd = client.put(f"/api/admin/products/{pid}", headers=admin_headers, json={
        "name": "Đã cập nhật", "category": "Thiết bị", "price": 120000, "stock_qty": 10,
    })
    assert upd.status_code == 200

    detail = client.get(f"/api/products/{pid}").json()["data"]
    assert detail["Name"] == "Đã cập nhật"
    assert detail["Price"] == 120000


def test_admin_delete_product(client, admin_headers):
    create = client.post("/api/admin/products", headers=admin_headers, json={
        "name": "Sẽ xóa", "category": "Thiết bị", "price": 50000, "stock_qty": 1,
    })
    pid = create.json()["data"]["product_id"]
    r = client.delete(f"/api/admin/products/{pid}", headers=admin_headers)
    assert r.status_code == 200

    # Sau khi xóa (soft delete) — không xuất hiện trong list active
    listed = client.get("/api/products").json()["data"]["items"]
    assert all(p["ProductID"] != pid for p in listed)


def test_user_cannot_create_product(client, user_headers):
    r = client.post("/api/admin/products", headers=user_headers, json={
        "name": "Thử", "category": "Thực phẩm", "price": 100000, "stock_qty": 1,
    })
    assert r.status_code == 403


def test_admin_list_orders(client, admin_headers):
    r = client.get("/api/admin/orders", headers=admin_headers)
    assert r.status_code == 200
    assert isinstance(r.json()["data"], list)


def test_admin_filter_orders_by_status(client, admin_headers):
    r = client.get("/api/admin/orders?status=Delivered", headers=admin_headers)
    assert r.status_code == 200
    items = r.json()["data"]
    assert all(o["Status"] == "Delivered" for o in items)


def test_admin_update_order_status(client, admin_headers, user_headers):
    # Tạo đơn mới qua endpoint user
    create = client.post("/api/orders", headers=user_headers, json={
        "items": [{"product_id": 2, "quantity": 1}],
        "shipping_address": "Test 123", "customer_name": "X", "customer_phone": "0900000000",
    })
    oid = create.json()["data"]["order_id"]

    upd = client.put(f"/api/admin/orders/{oid}", headers=admin_headers, json={"status": "Shipped"})
    assert upd.status_code == 200


def test_admin_invalid_status_rejected(client, admin_headers):
    r = client.put("/api/admin/orders/1", headers=admin_headers, json={"status": "InvalidStatus"})
    assert r.status_code == 400


def test_admin_update_nonexistent_order(client, admin_headers):
    r = client.put("/api/admin/orders/9999", headers=admin_headers, json={"status": "Confirmed"})
    assert r.status_code == 404
