def test_category_management_requires_admin(client, admin_headers, user_headers):
    payload = {"name": "Books", "slug": "books", "description": "Printed books"}
    assert client.post("/categories/", json=payload).status_code == 401
    assert client.post("/categories/", json=payload, headers=user_headers).status_code == 403
    response = client.post("/categories/", json=payload, headers=admin_headers)
    assert response.status_code == 201
    assert response.json()["description"] == "Printed books"


def test_order_rejects_bad_quantities_and_updates_stock_atomically(client, admin_headers, user_headers):
    category = client.post("/categories/", json={"name": "Books", "slug": "books"}, headers=admin_headers).json()
    product = client.post("/products/", json={"name": "Book", "price": "12.50", "stock": 3, "category_id": category["id"]}, headers=admin_headers)
    assert product.status_code == 201
    pid = product.json()["id"]
    assert client.post("/orders/", json={"items": [{"product_id": pid, "quantity": -1}]}, headers=user_headers).status_code == 422
    failed = client.post("/orders/", json={"items": [{"product_id": pid, "quantity": 4}]}, headers=user_headers)
    assert failed.status_code == 400
    assert client.get(f"/products/{pid}").json()["stock"] == 3
    success = client.post("/orders/", json={"items": [{"product_id": pid, "quantity": 2}]}, headers=user_headers)
    assert success.status_code == 201
    assert success.json()["total_price"] == "25.00"
    assert client.get(f"/products/{pid}").json()["stock"] == 1
    order_id = success.json()["id"]
    assert client.get(f"/orders/{order_id}", headers=user_headers).status_code == 200
    client.post("/auth/register", json={"email": "other@example.com", "password": "test-password"})
    other_token = client.post("/auth/login", data={"username": "other@example.com", "password": "test-password"}).json()["access_token"]
    assert client.get(f"/orders/{order_id}", headers={"Authorization": f"Bearer {other_token}"}).status_code == 404


def test_product_update_and_delete_are_admin_only(client, admin_headers, user_headers):
    category = client.post("/categories/", json={"name": "Books", "slug": "books"}, headers=admin_headers).json()
    payload = {"name": "Book", "price": "12.50", "stock": 3, "category_id": category["id"]}
    product = client.post("/products/", json=payload, headers=admin_headers).json()
    payload["price"] = "9.99"
    assert client.put(f"/products/{product['id']}", json=payload, headers=user_headers).status_code == 403
    updated = client.put(f"/products/{product['id']}", json=payload, headers=admin_headers)
    assert updated.status_code == 200
    assert updated.json()["price"] == "9.99"
    assert client.delete(f"/products/{product['id']}", headers=admin_headers).status_code == 204


def test_auth_normalizes_email_and_returns_english_error(client):
    register = client.post(
        "/auth/register",
        json={"email": " NewUser@Example.COM ", "password": "strong-password"},
    )
    assert register.status_code == 201
    assert register.json()["email"] == "newuser@example.com"

    duplicate = client.post(
        "/auth/register",
        json={"email": "newuser@example.com", "password": "strong-password"},
    )
    assert duplicate.status_code == 400

    bad_login = client.post(
        "/auth/login",
        data={"username": "NEWUSER@EXAMPLE.COM", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401
    assert bad_login.json()["detail"] == "Incorrect email or password"

    good_login = client.post(
        "/auth/login",
        data={"username": " NEWUSER@EXAMPLE.COM ", "password": "strong-password"},
    )
    assert good_login.status_code == 200
    token = good_login.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "newuser@example.com"


def test_category_validation_patch_and_conflict(client, admin_headers):
    assert client.post(
        "/categories/",
        json={"name": "   ", "slug": "books"},
        headers=admin_headers,
    ).status_code == 422
    assert client.post(
        "/categories/",
        json={"name": "Books", "slug": "Bad Slug!"},
        headers=admin_headers,
    ).status_code == 422

    created = client.post(
        "/categories/",
        json={"name": "Books", "slug": "books"},
        headers=admin_headers,
    )
    assert created.status_code == 201
    cid = created.json()["id"]

    assert client.post(
        "/categories/",
        json={"name": "Other Books", "slug": "books"},
        headers=admin_headers,
    ).status_code == 409

    patched = client.patch(
        f"/categories/{cid}",
        json={"description": "All books"},
        headers=admin_headers,
    )
    assert patched.status_code == 200
    assert patched.json()["name"] == "Books"
    assert patched.json()["description"] == "All books"

    assert client.patch(
        f"/categories/{cid}",
        json={"name": None},
        headers=admin_headers,
    ).status_code == 422

    client.post(
        "/products/",
        json={"name": "Novel", "price": "15.00", "stock": 5, "category_id": cid},
        headers=admin_headers,
    )
    assert client.delete(f"/categories/{cid}", headers=admin_headers).status_code == 409


def test_product_validation_patch_and_order_conflict(client, admin_headers, user_headers):
    category = client.post("/categories/", json={"name": "Books", "slug": "books"}, headers=admin_headers).json()
    assert client.post(
        "/products/",
        json={"name": "   ", "price": "10.00", "stock": 1, "category_id": category["id"]},
        headers=admin_headers,
    ).status_code == 422

    product = client.post(
        "/products/",
        json={"name": "Guide", "price": "10.00", "stock": 5, "category_id": category["id"]},
        headers=admin_headers,
    ).json()
    pid = product["id"]

    patched = client.patch(
        f"/products/{pid}",
        json={"price": "14.50"},
        headers=admin_headers,
    )
    assert patched.status_code == 200
    assert patched.json()["name"] == "Guide"
    assert patched.json()["price"] == "14.50"
    assert patched.json()["stock"] == 5

    assert client.patch(
        f"/products/{pid}",
        json={"price": None},
        headers=admin_headers,
    ).status_code == 422

    order = client.post(
        "/orders/",
        json={"items": [{"product_id": pid, "quantity": 1}]},
        headers=user_headers,
    )
    assert order.status_code == 201
    assert client.delete(f"/products/{pid}", headers=admin_headers).status_code == 409


def test_order_aggregates_duplicate_items_and_paginates(client, admin_headers, user_headers):
    category = client.post("/categories/", json={"name": "Tech", "slug": "tech"}, headers=admin_headers).json()
    product = client.post(
        "/products/",
        json={"name": "Mouse", "price": "20.00", "stock": 3, "category_id": category["id"]},
        headers=admin_headers,
    ).json()
    pid = product["id"]

    failed = client.post(
        "/orders/",
        json={"items": [{"product_id": pid, "quantity": 2}, {"product_id": pid, "quantity": 2}]},
        headers=user_headers,
    )
    assert failed.status_code == 400
    assert client.get(f"/products/{pid}").json()["stock"] == 3

    first = client.post("/orders/", json={"items": [{"product_id": pid, "quantity": 1}]}, headers=user_headers)
    second = client.post("/orders/", json={"items": [{"product_id": pid, "quantity": 2}]}, headers=user_headers)
    assert first.status_code == 201
    assert second.status_code == 201

    page_1 = client.get("/orders/?skip=0&limit=1", headers=user_headers)
    page_2 = client.get("/orders/?skip=1&limit=1", headers=user_headers)
    assert page_1.status_code == 200 and len(page_1.json()) == 1
    assert page_2.status_code == 200 and len(page_2.json()) == 1
    assert page_1.json()[0]["id"] == second.json()["id"]
    assert page_2.json()[0]["id"] == first.json()["id"]
