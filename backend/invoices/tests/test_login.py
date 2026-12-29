"""Login, logout and CSRF protection."""
from rest_framework.test import APIClient


def browser():
    """A real browser must send the CSRF token, so this test client must do it too."""
    return APIClient(enforce_csrf_checks=True)


def send_login(client, username, password):
    client.get("/api/login/")  # gives the browser its CSRF cookie
    token = client.cookies["csrftoken"].value
    data = {"username": username, "password": password}
    return client.post("/api/login/", data, format="json", headers={"X-CSRFToken": token})


def test_admin_can_log_in_and_out(admin, password):
    client = browser()
    assert send_login(client, admin.username, password).status_code == 200
    assert client.get("/api/login/").json() == {"username": admin.username}

    token = client.cookies["csrftoken"].value
    assert client.post("/api/logout/", headers={"X-CSRFToken": token}).status_code == 200
    assert client.get("/api/login/").json() == {"username": None}


def test_wrong_password_shows_a_message_that_helps_no_stranger(admin):
    for username in (admin.username, "nobody"):
        answer = send_login(browser(), username, "wrong")
        assert answer.status_code == 400
        assert answer.json() == {"error": "Wrong username or password."}


def test_login_without_csrf_token_is_refused(admin, password):
    data = {"username": admin.username, "password": password}
    assert browser().post("/api/login/", data, format="json").status_code == 403


def test_strange_login_data_does_not_crash(db):
    for data in ({}, {"username": 5, "password": None}, ["x"], {"username": "a\x00b", "password": "c"}):
        assert APIClient().post("/api/login/", data, format="json").status_code == 400
