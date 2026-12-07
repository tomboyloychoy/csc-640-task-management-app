import os
import re
from urllib.parse import urljoin

import httpx
import pytest


@pytest.mark.skipif(
    not os.getenv("TAMANA_TEST_BASE_URL"),
    reason="set TAMANA_TEST_BASE_URL for the isolated container acceptance check",
)
def test_container_api_workflow():
    with httpx.Client(base_url=os.environ["TAMANA_TEST_BASE_URL"], timeout=10) as client:
        assert client.get("/healthz").json() == {"status": "ok"}
        page = client.get("/")
        assert page.status_code == 200
        scripts = re.findall(r'src="([^"]+\.js)"', page.text)
        styles = re.findall(r'href="([^"]+\.css)"', page.text)
        assert scripts and styles
        for asset in scripts + styles:
            assert client.get(urljoin("/", asset)).status_code == 200
        assert client.get("/api/tasks").status_code == 401

        payload = {"username": "container_user", "password": "TestPassword123!"}
        registered = client.post("/api/auth/register", json=payload)
        assert registered.status_code == 201
        assert registered.json()["username"] == payload["username"]
        assert "password_hash" not in registered.json()
        assert client.post("/api/auth/register", json=payload).status_code == 409
        assert client.post(
            "/api/auth/login", json={**payload, "password": "Incorrect123!"}
        ).status_code == 401

        login = client.post("/api/auth/login", json=payload)
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        profile = client.get("/api/users/me", headers=headers)
        assert profile.status_code == 200
        assert profile.json()["username"] == payload["username"]
        updated_profile = client.patch(
            "/api/users/me", headers=headers, json={"display_name": "Container User"}
        )
        assert updated_profile.status_code == 200
        assert updated_profile.json()["display_name"] == "Container User"

        assert client.post("/api/tasks", headers=headers, json={"title": " "}).status_code == 422
        created = client.post(
            "/api/tasks", headers=headers, json={"title": "Container task", "tag": "Container"}
        )
        assert created.status_code == 201
        task = created.json()
        assert task["user_id"] == registered.json()["id"]
        tasks = client.get("/api/tasks", headers=headers, params={"q": "Container"})
        assert tasks.status_code == 200
        assert [item["id"] for item in tasks.json()] == [task["id"]]
        assert "Container" in client.get("/api/tags", headers=headers).json()
        updated = client.put(
            f"/api/tasks/{task['id']}", headers=headers, json={**task, "completed": True}
        )
        assert updated.status_code == 200
        assert updated.json()["completed"] is True
        assert client.delete(f"/api/tasks/{task['id']}", headers=headers).status_code == 204
        assert client.get("/api/tasks", headers=headers).json() == []

        assert client.get("/api/admin/users", headers=headers).status_code == 403
        admin = client.post(
            "/api/auth/login",
            json={"username": "testadmin", "password": "TestAdminPassword123!"},
        )
        assert admin.status_code == 200
        admin_headers = {"Authorization": f"Bearer {admin.json()['access_token']}"}
        users = client.get("/api/admin/users", headers=admin_headers)
        assert users.status_code == 200
        assert any(user["username"] == payload["username"] for user in users.json())
        assert all("password_hash" not in user for user in users.json())
        persistent = client.post("/api/tasks", headers=headers, json={"title": "Persistent task"})
        assert persistent.status_code == 201


@pytest.mark.skipif(
    not os.getenv("TAMANA_TEST_PERSISTENCE"),
    reason="persistence check runs after recreating the isolated container",
)
def test_container_persistence_after_recreate():
    with httpx.Client(base_url=os.environ["TAMANA_TEST_BASE_URL"], timeout=10) as client:
        login = client.post(
            "/api/auth/login",
            json={"username": "container_user", "password": "TestPassword123!"},
        )
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        tasks = client.get("/api/tasks", headers=headers)
        assert tasks.status_code == 200
        assert [task["title"] for task in tasks.json()] == ["Persistent task"]
        assert tasks.json()[0]["id"] == int(os.environ["TAMANA_TEST_TASK_ID"])
