"""Reviews tests (Giai đoạn 3)."""


def test_list_reviews_public(client):
    """List reviews không cần auth."""
    r = client.get("/api/products/1/reviews")
    assert r.status_code == 200
    body = r.json()["data"]
    assert "items" in body
    assert "avg_rating" in body
    # Seed có review 5 sao cho product 1
    assert body["total"] >= 1
    assert body["avg_rating"] >= 4.5


def test_list_reviews_unknown_product(client):
    r = client.get("/api/products/9999/reviews")
    assert r.status_code == 404


def test_create_review_requires_auth(client):
    r = client.post("/api/products/3/reviews", json={"rating": 5, "comment": "Great"})
    assert r.status_code == 401


def test_create_review_success(client, user_headers):
    """User chưa review product 3 → tạo OK."""
    r = client.post("/api/products/3/reviews", headers=user_headers, json={
        "rating": 4, "comment": "Tạ tay tốt",
    })
    assert r.status_code == 200
    assert "review_id" in r.json()["data"]


def test_create_review_duplicate_blocked(client, user_headers):
    """User đã review product 1 (seed) → tạo thêm bị reject."""
    r = client.post("/api/products/1/reviews", headers=user_headers, json={
        "rating": 3, "comment": "Lần 2",
    })
    assert r.status_code == 400
    assert "đã đánh giá" in r.json()["message"].lower()


def test_create_review_invalid_rating(client, user_headers):
    r = client.post("/api/products/2/reviews", headers=user_headers, json={
        "rating": 6,  # > 5 → 422
        "comment": "Bad rating",
    })
    assert r.status_code == 422


def test_update_review_owner(client, user_headers):
    """User sửa review của chính mình."""
    # Tạo review cho product 4 (Thảm Yoga)
    r1 = client.post("/api/products/4/reviews", headers=user_headers, json={
        "rating": 3, "comment": "OK",
    })
    rid = r1.json()["data"]["review_id"]

    r2 = client.put(f"/api/reviews/{rid}", headers=user_headers, json={
        "rating": 5, "comment": "Sửa lên 5 sao",
    })
    assert r2.status_code == 200


def test_update_review_other_user_forbidden(client, user_headers):
    """vana@ KHÔNG được sửa review của thib@ (review #2 trong seed)."""
    r = client.put("/api/reviews/2", headers=user_headers, json={
        "rating": 1, "comment": "Hack",
    })
    assert r.status_code == 403


def test_delete_review_owner(client, user_headers):
    """Tạo + xoá review."""
    r1 = client.post("/api/products/5/reviews", headers=user_headers, json={
        "rating": 4, "comment": "Glutamine",
    })
    rid = r1.json()["data"]["review_id"]

    r2 = client.delete(f"/api/reviews/{rid}", headers=user_headers)
    assert r2.status_code == 200


def test_delete_review_admin_can_force(client, admin_headers):
    """Admin xoá review của user khác — OK."""
    # Review #2 (thib@ về BCAA) — admin xoá
    from backend.db.conn import get_conn, q_one
    with get_conn() as conn:
        existing = q_one(conn, "SELECT ReviewID FROM Reviews WHERE ProductID=2 AND UserID=3")
    if existing:
        r = client.delete(f"/api/reviews/{existing['ReviewID']}", headers=admin_headers)
        assert r.status_code == 200
