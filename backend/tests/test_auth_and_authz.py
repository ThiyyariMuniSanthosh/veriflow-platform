"""Tests for authentication, token validation, and strict project ownership authorization."""


def test_register_login_and_me(client):
    reg = client.post(
        "/api/auth/register",
        json={"email": "maya@example.com", "password": "StrongPassword123!", "display_name": "Maya Lin"},
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["user"]["email"] == "maya@example.com"
    token = data["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["display_name"] == "Maya Lin"

    bad_login = client.post("/api/auth/login", json={"email": "maya@example.com", "password": "wrong"})
    assert bad_login.status_code == 401


def test_cross_user_ownership_denied(client):
    u1 = client.post(
        "/api/auth/register",
        json={"email": "alice@example.com", "password": "StrongPassword123!", "display_name": "Alice"},
    ).json()
    u2 = client.post(
        "/api/auth/register",
        json={"email": "bob@example.com", "password": "StrongPassword123!", "display_name": "Bob"},
    ).json()

    proj = client.post(
        "/api/projects",
        headers={"Authorization": f"Bearer {u1['access_token']}"},
        json={
            "name": "Alice Exam App",
            "description": "Student exam grading application with strict user access controls.",
            "intended_users": "University students",
            "tech_stack": ["Python", "FastAPI"],
        },
    )
    assert proj.status_code == 201
    pid = proj.json()["id"]

    # Bob cannot read, update, verify, or delete Alice's project
    headers_bob = {"Authorization": f"Bearer {u2['access_token']}"}
    assert client.get(f"/api/projects/{pid}", headers=headers_bob).status_code == 403
    assert client.patch(f"/api/projects/{pid}", headers=headers_bob, json={"name": "Hijack"}).status_code == 403
    assert client.delete(f"/api/projects/{pid}", headers=headers_bob).status_code == 403
    assert client.post(f"/api/projects/{pid}/verify?sync=true", headers=headers_bob, json={"engines": ["security"]}).status_code == 403


def test_unauthenticated_requests_rejected(client):
    assert client.get("/api/projects").status_code == 401
    assert client.get("/api/auth/me").status_code == 401
