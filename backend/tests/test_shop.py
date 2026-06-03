"""Products + Orders tests."""


def test_list_products(client):
    r = client.get("/api/products")
    assert r.status_code == 200
    body = r.json()["data"]
    assert "items" in body
    assert len(body["items"]) >= 3


def test_filter_products_by_category(client):
    r = client.get("/api/products?category=Thực phẩm")
    assert r.status_code == 200
    items = r.json()["data"]["items"]
    assert all(p["Category"] == "Thực phẩm" for p in items)


def test_search_products(client):
    r = client.get("/api/products?search=Whey")
    assert r.status_code == 200
    items = r.json()["data"]["items"]
    assert any("whey" in p["Name"].lower() for p in items)


def test_sort_products_by_price(client):
    r = client.get("/api/products?sort=price_asc")
    assert r.status_code == 200
    prices = [p["Price"] for p in r.json()["data"]["items"]]
    assert prices == sorted(prices)


def test_get_product_detail(client):
    r = client.get("/api/products/1")
    assert r.status_code == 200
    assert r.json()["data"]["ProductID"] == 1


def test_get_nonexistent_product(client):
    r = client.get("/api/products/9999")
    assert r.status_code == 404


def test_create_order_success(client, user_headers):
    payload = {
        "items": [{"product_id": 1, "quantity": 1}],
        "shipping_address": "123 Đường ABC, Quận 1, TP.HCM",
        "customer_name": "Nguyễn Văn An",
        "customer_phone": "0901234567",
        "payment_method": "COD",
    }
    r = client.post("/api/orders", headers=user_headers, json=payload)
    assert r.status_code == 200
    assert "order_id" in r.json()["data"]
    assert r.json()["data"]["total"] > 0


def test_create_order_out_of_stock(client, user_headers):
    # Product 5 (Glutamine) trong seed có StockQty=0
    payload = {
        "items": [{"product_id": 5, "quantity": 1}],
        "shipping_address": "123 Đường ABC, Quận 1, TP.HCM",
        "customer_name": "Test", "customer_phone": "0900000000",
    }
    r = client.post("/api/orders", headers=user_headers, json=payload)
    assert r.status_code == 400
    assert "tồn kho" in r.json()["message"].lower()


def test_create_order_empty_cart(client, user_headers):
    r = client.post("/api/orders", headers=user_headers, json={
        "items": [],
        "shipping_address": "123 ABC",
        "customer_name": "X", "customer_phone": "0900000000",
    })
    assert r.status_code == 400


def test_create_order_unauthorized(client):
    r = client.post("/api/orders", json={
        "items": [{"product_id": 1, "quantity": 1}],
        "shipping_address": "123 ABC",
        "customer_name": "X", "customer_phone": "0900000000",
    })
    assert r.status_code == 401


def test_get_orders_history(client, user_headers):
    r = client.get("/api/orders/2", headers=user_headers)
    assert r.status_code == 200
    assert isinstance(r.json()["data"], list)


def test_orders_other_user_forbidden(client, user_headers):
    r = client.get("/api/orders/3", headers=user_headers)
    assert r.status_code == 403
