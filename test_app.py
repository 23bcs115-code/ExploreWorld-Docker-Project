
import re
import sqlite3
import pytest
from app import app


@pytest.fixture
def client(tmp_path):
    app.config["TESTING"] = True
    app.config["SECRET_KEY"] = "test-secret-key"
    app.config["DATABASE"] = str(tmp_path / "test_users.db")

    with app.test_client() as client:
        yield client


# ---------------------------------------
# WEBSITE ROUTE TESTS
# ---------------------------------------

def test_homepage(client):
    response = client.get("/")
    assert response.status_code == 200


def test_destinations(client):
    response = client.get("/destinations")
    assert response.status_code == 200


def test_gallery(client):
    response = client.get("/gallery")
    assert response.status_code == 200


def test_packages(client):
    response = client.get("/packages")
    assert response.status_code == 200


def test_contact_page(client):
    response = client.get("/contact")
    assert response.status_code == 200


# ---------------------------------------
# INVALID URL TEST
# ---------------------------------------

def test_invalid_url(client):
    response = client.get("/invalid-page")
    assert response.status_code == 404


# ---------------------------------------
# CONTACT FORM TEST DATA
# ---------------------------------------

valid_form_data = {
    "full_name": "Test User",
    "email": "test@example.com",
    "phone": "9876543210",
    "subject": "destinations",
    "message": "I want to know about destinations."
}


def get_flashes(client):
    with client.session_transaction() as session:
        return session.get("_flashes", [])


# ---------------------------------------
# CONTACT FORM VALIDATION TESTS
# ---------------------------------------

def test_empty_contact_form(client):
    response = client.post(
        "/contact",
        data={},
        follow_redirects=False
    )

    assert response.status_code == 302
    assert response.location.endswith("/contact")

    flashes = get_flashes(client)
    assert any(
        "Please fill in all required fields." in message
        for category, message in flashes
    )


def test_invalid_email(client):
    data = valid_form_data.copy()
    data["email"] = "invalid-email"

    response = client.post("/contact", data=data)

    assert response.status_code == 302

    flashes = get_flashes(client)
    assert any(
        "Please enter a valid email address." in message
        for category, message in flashes
    )


def test_invalid_subject(client):
    data = valid_form_data.copy()
    data["subject"] = "invalid-subject"

    response = client.post("/contact", data=data)

    assert response.status_code == 302

    flashes = get_flashes(client)
    assert any(
        "Please select a valid subject." in message
        for category, message in flashes
    )


def test_invalid_phone(client):
    data = valid_form_data.copy()
    data["phone"] = "abc123"

    response = client.post("/contact", data=data)

    assert response.status_code == 302

    flashes = get_flashes(client)
    assert any(
        "Please enter a valid phone number." in message
        for category, message in flashes
    )


def test_valid_contact_form(client):
    response = client.post(
        "/contact",
        data=valid_form_data
    )

    assert response.status_code == 302
    assert response.location.endswith("/contact")

    flashes = get_flashes(client)
    assert any(
        "Thank you, Test User!" in message
        for category, message in flashes
    )


# ---------------------------------------
# AUTHENTICATION TESTS (SIGNUP / LOGIN / LOGOUT)
# ---------------------------------------

def extract_csrf(html):
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match, "Expected CSRF token hidden input in form"
    return match.group(1)


def signup_user(client, full_name="Aarav Sharma", email="aarav@example.com", password="Travel@2026", next_url=""):
    url = f"/signup?next={next_url}" if next_url else "/signup"
    page = client.get(url)
    token = extract_csrf(page.get_data(as_text=True))
    return client.post(
        "/signup",
        data={
            "csrf_token": token,
            "full_name": full_name,
            "email": email,
            "password": password,
            "next": next_url,
        },
        follow_redirects=False,
    )


def test_auth_pages_render(client):
    assert client.get("/signup").status_code == 200
    assert client.get("/login").status_code == 200


def test_signup_validation_errors(client):
    page = client.get("/signup")
    token = extract_csrf(page.get_data(as_text=True))

    # Missing fields
    res_empty = client.post("/signup", data={"csrf_token": token})
    assert res_empty.status_code == 400
    assert b"Please fill in all required fields." in res_empty.data

    # Invalid email
    res_email = client.post(
        "/signup",
        data={
            "csrf_token": token,
            "full_name": "Aarav Sharma",
            "email": "not-an-email",
            "password": "Travel@2026",
        },
    )
    assert res_email.status_code == 400
    assert b"Please enter a valid email address." in res_email.data

    # Weak password
    res_pw = client.post(
        "/signup",
        data={
            "csrf_token": token,
            "full_name": "Aarav Sharma",
            "email": "aarav@example.com",
            "password": "weak",
        },
    )
    assert res_pw.status_code == 400
    assert b"Password must be at least 8 characters" in res_pw.data


def test_signup_creates_hashed_user_and_logs_in(client):
    response = signup_user(client)
    assert response.status_code == 302
    assert response.location.endswith("/")

    # Verify hashed password in SQLite
    with sqlite3.connect(app.config["DATABASE"]) as conn:
        row = conn.execute(
            "SELECT full_name, email, password_hash FROM users WHERE email = ?",
            ("aarav@example.com",),
        ).fetchone()
    assert row is not None
    assert row[0] == "Aarav Sharma"
    assert row[2] != "Travel@2026"

    # Logged-in navbar greeting & contact form prefill
    home_html = client.get("/").get_data(as_text=True)
    assert "Hi, Aarav" in home_html
    assert "Logout" in home_html

    contact_html = client.get("/contact").get_data(as_text=True)
    assert 'value="Aarav Sharma"' in contact_html
    assert 'value="aarav@example.com"' in contact_html


def test_duplicate_email_signup_rejected(client):
    first = signup_user(client)
    assert first.status_code == 302

    # Log out first so we can hit /signup again
    home_html = client.get("/").get_data(as_text=True)
    token = extract_csrf(home_html)
    client.post("/logout", data={"csrf_token": token})

    second = signup_user(client)
    assert second.status_code == 409
    assert b"already exists" in second.data


def test_login_logout_and_safe_next_redirect(client):
    signup_user(client)
    token = extract_csrf(client.get("/").get_data(as_text=True))
    logout_res = client.post("/logout", data={"csrf_token": token}, follow_redirects=False)
    assert logout_res.status_code == 302

    # Wrong password
    login_page = client.get("/login")
    login_token = extract_csrf(login_page.get_data(as_text=True))
    bad_res = client.post(
        "/login",
        data={
            "csrf_token": login_token,
            "email": "aarav@example.com",
            "password": "WrongPassword1!",
        },
    )
    assert bad_res.status_code == 401
    assert b"Invalid email address or password." in bad_res.data

    # Valid login with safe local next redirect
    ok_res = client.post(
        "/login",
        data={
            "csrf_token": login_token,
            "email": "AARAV@example.com",
            "password": "Travel@2026",
            "remember": "on",
            "next": "/destinations",
        },
        follow_redirects=False,
    )
    assert ok_res.status_code == 302
    assert ok_res.location.endswith("/destinations")

    # Logout and verify external next URL is ignored
    token2 = extract_csrf(client.get("/").get_data(as_text=True))
    client.post("/logout", data={"csrf_token": token2})
    login_token2 = extract_csrf(client.get("/login").get_data(as_text=True))
    ext_res = client.post(
        "/login",
        data={
            "csrf_token": login_token2,
            "email": "aarav@example.com",
            "password": "Travel@2026",
            "next": "https://evil.example/phish",
        },
        follow_redirects=False,
    )
    assert ext_res.status_code == 302
    assert ext_res.location.endswith("/")


def test_auth_csrf_protection(client):
    res = client.post(
        "/signup",
        data={
            "full_name": "Aarav Sharma",
            "email": "aarav@example.com",
            "password": "Travel@2026",
        },
    )
    assert res.status_code == 400
    assert b"session expired" in res.data


def test_contact_form_without_optional_phone(client):
    data = valid_form_data.copy()
    data["phone"] = ""

    response = client.post("/contact", data=data)

    assert response.status_code == 302

    flashes = get_flashes(client)
    assert any(
        "Thank you, Test User!" in message
        for category, message in flashes
    )


# ---------------------------------------
# AUTHENTICATION TESTS (SIGNUP / LOGIN / LOGOUT)
# ---------------------------------------

def extract_csrf(html):
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match, "Expected CSRF token hidden input in form"
    return match.group(1)


def signup_user(client, full_name="Aarav Sharma", email="aarav@example.com", password="Travel@2026", next_url=""):
    url = f"/signup?next={next_url}" if next_url else "/signup"
    page = client.get(url)
    token = extract_csrf(page.get_data(as_text=True))
    return client.post(
        "/signup",
        data={
            "csrf_token": token,
            "full_name": full_name,
            "email": email,
            "password": password,
            "next": next_url,
        },
        follow_redirects=False,
    )


def test_auth_pages_render(client):
    assert client.get("/signup").status_code == 200
    assert client.get("/login").status_code == 200


def test_signup_validation_errors(client):
    page = client.get("/signup")
    token = extract_csrf(page.get_data(as_text=True))

    # Missing fields
    res_empty = client.post("/signup", data={"csrf_token": token})
    assert res_empty.status_code == 400
    assert b"Please fill in all required fields." in res_empty.data

    # Invalid email
    res_email = client.post(
        "/signup",
        data={
            "csrf_token": token,
            "full_name": "Aarav Sharma",
            "email": "not-an-email",
            "password": "Travel@2026",
        },
    )
    assert res_email.status_code == 400
    assert b"Please enter a valid email address." in res_email.data

    # Weak password
    res_pw = client.post(
        "/signup",
        data={
            "csrf_token": token,
            "full_name": "Aarav Sharma",
            "email": "aarav@example.com",
            "password": "weak",
        },
    )
    assert res_pw.status_code == 400
    assert b"Password must be at least 8 characters" in res_pw.data


def test_signup_creates_hashed_user_and_logs_in(client):
    response = signup_user(client)
    assert response.status_code == 302
    assert response.location.endswith("/")

    # Verify hashed password in SQLite
    with sqlite3.connect(app.config["DATABASE"]) as conn:
        row = conn.execute(
            "SELECT full_name, email, password_hash FROM users WHERE email = ?",
            ("aarav@example.com",),
        ).fetchone()
    assert row is not None
    assert row[0] == "Aarav Sharma"
    assert row[2] != "Travel@2026"

    # Logged-in navbar greeting & contact form prefill
    home_html = client.get("/").get_data(as_text=True)
    assert "Hi, Aarav" in home_html
    assert "Logout" in home_html

    contact_html = client.get("/contact").get_data(as_text=True)
    assert 'value="Aarav Sharma"' in contact_html
    assert 'value="aarav@example.com"' in contact_html


def test_duplicate_email_signup_rejected(client):
    first = signup_user(client)
    assert first.status_code == 302

    # Log out first so we can hit /signup again
    home_html = client.get("/").get_data(as_text=True)
    token = extract_csrf(home_html)
    client.post("/logout", data={"csrf_token": token})

    second = signup_user(client)
    assert second.status_code == 409
    assert b"already exists" in second.data


def test_login_logout_and_safe_next_redirect(client):
    signup_user(client)
    token = extract_csrf(client.get("/").get_data(as_text=True))
    logout_res = client.post("/logout", data={"csrf_token": token}, follow_redirects=False)
    assert logout_res.status_code == 302

    # Wrong password
    login_page = client.get("/login")
    login_token = extract_csrf(login_page.get_data(as_text=True))
    bad_res = client.post(
        "/login",
        data={
            "csrf_token": login_token,
            "email": "aarav@example.com",
            "password": "WrongPassword1!",
        },
    )
    assert bad_res.status_code == 401
    assert b"Invalid email address or password." in bad_res.data

    # Valid login with safe local next redirect
    ok_res = client.post(
        "/login",
        data={
            "csrf_token": login_token,
            "email": "AARAV@example.com",
            "password": "Travel@2026",
            "remember": "on",
            "next": "/destinations",
        },
        follow_redirects=False,
    )
    assert ok_res.status_code == 302
    assert ok_res.location.endswith("/destinations")

    # Logout and verify external next URL is ignored
    token2 = extract_csrf(client.get("/").get_data(as_text=True))
    client.post("/logout", data={"csrf_token": token2})
    login_token2 = extract_csrf(client.get("/login").get_data(as_text=True))
    ext_res = client.post(
        "/login",
        data={
            "csrf_token": login_token2,
            "email": "aarav@example.com",
            "password": "Travel@2026",
            "next": "https://evil.example/phish",
        },
        follow_redirects=False,
    )
    assert ext_res.status_code == 302
    assert ext_res.location.endswith("/")


def test_auth_csrf_protection(client):
    res = client.post(
        "/signup",
        data={
            "full_name": "Aarav Sharma",
            "email": "aarav@example.com",
            "password": "Travel@2026",
        },
    )
    assert res.status_code == 400
    assert b"session expired" in res.data
