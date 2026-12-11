
def register_user(client, username, email, password="TestPassword123"):
    return client.post(
        "/users/register",
        json={
            "username": username,
            "email": email,
            "password": password
        }
    )


def login_user(client, username, password="TestPassword123"):
    return client.post(
        "/users/login",
        data={
            "username": username,
            "password": password
        }
    )


def get_token(client, username):
    response = login_user(client, username)
    assert response.status_code == 200
    return response.json()["access_token"]


def test_user_registration(client):
    response = register_user(
        client, "test_viewer", "viewer@test.com"
    )

    assert response.status_code == 201
    assert response.json()["username"] == "test_viewer"
    assert response.json()["role"] == "viewer"


def test_duplicate_registration(client):
    register_user(client, "duplicate", "duplicate@test.com")

    response = register_user(
        client, "duplicate", "duplicate@test.com"
    )

    assert response.status_code == 409


def test_successful_login(client):
    register_user(client, "login_user", "login@test.com")

    response = login_user(client, "login_user")

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_invalid_login(client):
    response = login_user(client, "unknown_user")

    assert response.status_code == 401


def test_protected_profile(client):
    register_user(client, "profile_user", "profile@test.com")

    response = client.get("/users/me")

    assert response.status_code == 401


def test_authenticated_profile(client):
    register_user(client, "profile_user", "profile@test.com")
    token = get_token(client, "profile_user")

    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["username"] == "profile_user"


def test_viewer_permissions(client):
    register_user(client, "viewer_user", "viewer2@test.com")
    token = get_token(client, "viewer_user")

    headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/rbac/viewer", headers=headers).status_code == 200
    assert client.get("/rbac/analyst", headers=headers).status_code == 403
    assert client.get("/rbac/admin", headers=headers).status_code == 403


def test_analyst_permissions(client, db_session):
    register_user(client, "analyst_user", "analyst@test.com")

    from backend.app.models.user import User

    user = db_session.query(User).filter(
        User.username == "analyst_user"
    ).first()

    assert user is not None
    user.role = "analyst"
    db_session.commit()

    token = get_token(client, "analyst_user")
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/rbac/viewer", headers=headers).status_code == 200
    assert client.get("/rbac/analyst", headers=headers).status_code == 200
    assert client.get("/rbac/admin", headers=headers).status_code == 403


def test_admin_permissions(client, db_session):
    register_user(client, "admin_user", "admin@test.com")

    from backend.app.models.user import User

    user = db_session.query(User).filter(
        User.username == "admin_user"
    ).first()

    assert user is not None
    user.role = "admin"
    db_session.commit()

    token = get_token(client, "admin_user")
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/rbac/viewer", headers=headers).status_code == 200
    assert client.get("/rbac/analyst", headers=headers).status_code == 200
    assert client.get("/rbac/admin", headers=headers).status_code == 200


def test_wrong_password(client):
    register_user(
        client,
        "wrong_password_user",
        "wrongpass@test.com"
    )

    response = login_user(
        client,
        "wrong_password_user",
        password="IncorrectPassword123"
    )

    assert response.status_code == 401


def test_invalid_registration_email(client):
    response = client.post(
        "/users/register",
        json={
            "username": "invalid_email_user",
            "email": "not-an-email",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 422


def test_inactive_user_login(client, db_session):
    register_user(
        client,
        "inactive_user",
        "inactive@test.com"
    )

    from backend.app.models.user import User

    user = db_session.query(User).filter(
        User.username == "inactive_user"
    ).first()

    assert user is not None

    user.is_active = False
    db_session.commit()

    response = login_user(
        client,
        "inactive_user"
    )

    assert response.status_code == 401


