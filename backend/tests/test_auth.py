"""Authentication and role-based access control."""

from tests.conftest import register_and_login


def test_register_defaults_to_user_and_hides_password(client):
    response = client.post("/auth/register", json={"email": "Anna@Example.com", "password": "Sunny2026x"})
    assert response.status_code == 201
    body = response.json()
    assert body["role"] == "user" and body["email"] == "anna@example.com"
    assert "password" not in str(body).lower()


def test_register_duplicate_email_is_409(client, user):
    response = client.post("/auth/register", json={"email": "USER@example.com", "password": "Another123"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_register_validation_uses_common_error_format(client):
    response = client.post("/auth/register", json={"email": "not-an-email", "password": "Xq7z"})
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert {d["field"] for d in error["details"]} == {"email", "password"}
    assert error["request_id"] == response.headers["X-Request-ID"]
    assert "Xq7z" not in response.text  # input values are never echoed


def test_only_admin_can_create_admin(client, user, admin):
    body = {"email": "boss@example.com", "password": "BossPass123", "role": "admin"}
    assert client.post("/auth/register", json=body).status_code == 403
    assert client.post("/auth/register", json=body, headers=user["headers"]).status_code == 403
    created = client.post("/auth/register", json=body, headers=admin["headers"])
    assert created.status_code == 201 and created.json()["role"] == "admin"


def test_wrong_email_and_wrong_password_are_indistinguishable(client, user):
    wrong_email = client.post("/auth/login", json={"email": "nobody@example.com", "password": "Password123"})
    wrong_password = client.post("/auth/login", json={"email": "user@example.com", "password": "Wrong12345"})
    assert wrong_email.status_code == wrong_password.status_code == 401
    strip = lambda r: {k: v for k, v in r.json()["error"].items() if k != "request_id"}  # noqa: E731
    assert strip(wrong_email) == strip(wrong_password)


def test_login_returns_tokens_expiry_and_role(client, user):
    assert user["token_type"] == "bearer" and user["role"] == "user"
    assert user["expires_in"] == 15 * 60
    assert user["access_token"] and user["refresh_token"]


def test_refresh_rotates_and_detects_reuse(client, user):
    first = client.post("/auth/refresh", json={"refresh_token": user["refresh_token"]})
    assert first.status_code == 200
    new_refresh = first.json()["refresh_token"]
    assert new_refresh != user["refresh_token"]
    # Reusing the rotated token is treated as theft: the whole family is revoked.
    assert client.post("/auth/refresh", json={"refresh_token": user["refresh_token"]}).status_code == 401
    assert client.post("/auth/refresh", json={"refresh_token": new_refresh}).status_code == 401


def test_logout_invalidates_refresh_token(client, user):
    assert client.post("/auth/logout", json={"refresh_token": user["refresh_token"]}).status_code == 204
    assert client.post("/auth/refresh", json={"refresh_token": user["refresh_token"]}).status_code == 401
    assert client.post("/auth/logout", json={"refresh_token": user["refresh_token"]}).status_code == 401


def test_access_token_cannot_be_used_as_refresh_token(client, user):
    assert client.post("/auth/refresh", json={"refresh_token": user["access_token"]}).status_code == 401


def test_users_see_only_their_own_profile(client, user, admin):
    me = client.get(f"/users/{user['user_id']}", headers=user["headers"])
    assert me.status_code == 200
    assert client.get(f"/users/{admin['user_id']}", headers=user["headers"]).status_code == 403
    assert client.get(f"/users/{user['user_id']}", headers=admin["headers"]).status_code == 200
    assert client.get("/users/9999", headers=admin["headers"]).status_code == 404
    assert client.get(f"/users/{user['user_id']}").status_code == 401


def test_user_list_and_role_change_are_admin_only(client, user, admin):
    assert client.get("/users", headers=user["headers"]).status_code == 403
    listing = client.get("/users?page=1&limit=20&role=user", headers=admin["headers"])
    assert listing.status_code == 200
    assert [u["email"] for u in listing.json()["items"]] == ["user@example.com"]
    assert client.put(f"/users/{user['user_id']}/role", json={"role": "admin"},
                      headers=user["headers"]).status_code == 403
    changed = client.put(f"/users/{user['user_id']}/role", json={"role": "admin"}, headers=admin["headers"])
    assert changed.status_code == 200 and changed.json()["role"] == "admin"


def test_partial_update_and_soft_delete(client, user):
    updated = client.put(f"/users/{user['user_id']}", json={"full_name": "New Name"}, headers=user["headers"])
    assert updated.status_code == 200 and updated.json()["full_name"] == "New Name"
    assert client.put(f"/users/{user['user_id']}", json={"is_active": False},
                      headers=user["headers"]).status_code == 403
    assert client.delete(f"/users/{user['user_id']}", headers=user["headers"]).status_code == 204
    # Deleted accounts can no longer log in nor use their tokens.
    assert client.post("/auth/login", json={"email": "user@example.com", "password": "Password123"}).status_code == 401
    assert client.get(f"/users/{user['user_id']}", headers=user["headers"]).status_code == 401


def test_password_change_requires_current_password(client):
    account = register_and_login(client, "pw@example.com", "Original123")
    url, headers = f"/users/{account['user_id']}", account["headers"]
    assert client.put(url, json={"password": "Changed1234"}, headers=headers).status_code == 400
    ok = client.put(url, json={"password": "Changed1234", "current_password": "Original123"}, headers=headers)
    assert ok.status_code == 200
    assert client.post("/auth/login", json={"email": "pw@example.com", "password": "Changed1234"}).status_code == 200


def test_admin_bootstrap_email_is_valid_and_can_log_in(client, settings):
    from wpw.api.main import bootstrap_admin
    settings.admin_email, settings.admin_password = "admin@wattperweather.cat", "BootAdmin123"
    bootstrap_admin(settings)
    response = client.post("/auth/login", json={"email": "admin@wattperweather.cat", "password": "BootAdmin123"})
    assert response.status_code == 200 and response.json()["role"] == "admin"
    assert client.post("/auth/login", json={"email": "not-an-email", "password": "x"}).status_code == 401
