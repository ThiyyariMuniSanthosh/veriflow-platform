"""Tests for project CRUD, API validation, and file upload security restrictions."""
import io
import zipfile


def _auth_headers(client):
    res = client.post(
        "/api/auth/register",
        json={"email": "sec@example.com", "password": "StrongPassword123!", "display_name": "Sec Tester"},
    ).json()
    return {"Authorization": f"Bearer {res['access_token']}"}


def test_project_and_requirement_validation(client):
    headers = _auth_headers(client)
    # Invalid short description fails Pydantic validation
    bad = client.post(
        "/api/projects",
        headers=headers,
        json={"name": "X", "description": "short", "intended_users": "all"},
    )
    assert bad.status_code == 422

    created = client.post(
        "/api/projects",
        headers=headers,
        json={
            "name": "Online Bookstore",
            "description": "E-commerce online shopping bookstore with cart and checkout workflow.",
            "intended_users": "Shoppers and store admins",
            "tech_stack": ["React", "FastAPI"],
        },
    )
    assert created.status_code == 201
    proj = created.json()
    assert proj["detected_category"] == "ecommerce_shopping"

    req = client.post(
        f"/api/projects/{proj['id']}/requirements",
        headers=headers,
        json={
            "title": "Checkout total accuracy",
            "description": "Cart totals and discounts must calculate accurately.",
            "req_type": "functional",
            "priority": "critical",
            "expected_behavior": "Unit tests verify checkout calculations.",
            "linked_engines": ["testing"],
        },
    )
    assert req.status_code == 201


def test_upload_blocks_disallowed_extensions_and_zip_traversal(client):
    headers = _auth_headers(client)
    proj = client.post(
        "/api/projects",
        headers=headers,
        json={
            "name": "Upload Security Test",
            "description": "Testing safe upload validation and ZIP traversal rejection.",
            "intended_users": "Developers",
            "tech_stack": ["Python"],
        },
    ).json()
    pid = proj["id"]

    # Reject executable file extension
    bad_ext = client.post(
        f"/api/projects/{pid}/upload",
        headers=headers,
        files=[("files", ("malware.exe", b"MZ...", "application/octet-stream"))],
    )
    assert bad_ext.status_code == 400

    # Reject ZIP containing path traversal
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("../../evil.py", "print('pwned')")
    buf.seek(0)
    bad_zip = client.post(
        f"/api/projects/{pid}/upload",
        headers=headers,
        files=[("files", ("bundle.zip", buf.read(), "application/zip"))],
    )
    assert bad_zip.status_code == 400

    # Accept valid Python file
    ok = client.post(
        f"/api/projects/{pid}/upload",
        headers=headers,
        files=[("files", ("main.py", b'"""Safe module."""\ndef add(a, b):\n    return a + b\n', "text/x-python"))],
    )
    assert ok.status_code == 200
    assert ok.json()["count"] == 1
