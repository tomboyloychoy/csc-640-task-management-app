import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import threading
import time

import httpx
import pytest
from playwright.sync_api import expect, sync_playwright


@pytest.fixture(scope="module")
def frontend_server(tmp_path_factory):
    root = Path(__file__).resolve().parents[1]
    directory = tmp_path_factory.mktemp("frontend")
    environment = os.environ.copy()
    environment["TAMANA_DATABASE_PATH"] = str(directory / "frontend.db")
    environment["TAMANA_SECRET_KEY"] = "frontend-test-only-secret"
    environment.pop("TAMANA_ADMIN_USERNAME", None)
    environment.pop("TAMANA_ADMIN_EMAIL", None)
    environment.pop("TAMANA_ADMIN_PASSWORD", None)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    log_path = directory / "server.log"
    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
            cwd=root,
            env=environment,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            for _ in range(100):
                if process.poll() is not None:
                    pytest.fail(f"Frontend test server exited:\n{log_path.read_text(encoding='utf-8')}")
                try:
                    if httpx.get(f"{url}/healthz", timeout=1).status_code == 200:
                        break
                except httpx.RequestError:
                    pass
                time.sleep(0.1)
            else:
                pytest.fail(f"Frontend test server did not start:\n{log_path.read_text(encoding='utf-8')}")
            yield url
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)


@pytest.fixture
def page():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context()
        yield context.new_page()
        context.close()
        browser.close()


@pytest.fixture(scope="module")
def static_frontend_server(tmp_path_factory):
    root = Path(__file__).resolve().parents[1]
    directory = tmp_path_factory.mktemp("pages")
    shutil.copytree(root / "frontend" / "dist", directory / "project")
    handler = partial(SimpleHTTPRequestHandler, directory=str(directory))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/project/?static"
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


def register(page, username, display_name):
    page.get_by_role("button", name="Create account", exact=True).click()
    page.locator("#auth-display-name").fill(display_name)
    page.locator("#auth-username").fill(username)
    page.locator("#auth-password").fill("TestPassword123!")
    page.locator("#auth-form").get_by_role("button", name="Create account").click()
    expect(page.locator("#user-name")).to_have_text(display_name)


def sign_in(page, username, password):
    page.locator("#auth-username").fill(username)
    page.locator("#auth-password").fill(password)
    page.locator("#auth-form").get_by_role("button", name="Sign in").click()


def test_browser_login_registration_and_isolation(frontend_server, page):
    page.goto(frontend_server)
    expect(page.locator("#auth-screen")).to_be_visible()
    expect(page.locator("#app-shell")).to_be_hidden()

    register(page, "alice", "Alice")
    page.locator("#new-task-button").click()
    page.locator("#task-title").fill("Alice task")
    page.locator("#save-task-button").click()
    expect(page.get_by_text("Alice task", exact=True)).to_be_visible()
    page.reload()
    expect(page.locator("#user-name")).to_have_text("Alice")
    expect(page.get_by_text("Alice task", exact=True)).to_be_visible()

    page.locator("#sign-out-button").click()
    expect(page.locator("#auth-screen")).to_be_visible()
    sign_in(page, "alice", "WrongPassword123!")
    expect(page.locator("#auth-error")).to_contain_text("Invalid username or password")
    sign_in(page, "alice", "TestPassword123!")
    expect(page.get_by_text("Alice task", exact=True)).to_be_visible()

    page.locator("#sign-out-button").click()
    register(page, "bob", "Bob")
    expect(page.get_by_text("Alice task", exact=True)).to_have_count(0)
    page.locator("#sign-out-button").click()
    sign_in(page, "alice", "TestPassword123!")
    expect(page.get_by_text("Alice task", exact=True)).to_be_visible()
    page.evaluate("localStorage.setItem('tamana.access_token', 'invalid-token')")
    page.reload()
    expect(page.locator("#auth-screen")).to_be_visible()
    expect(page.locator("#app-shell")).to_be_hidden()


def test_authenticated_task_edit_and_expired_session(frontend_server, page):
    page.goto(frontend_server)
    register(page, "charlie", "Charlie")
    page.locator("#new-task-button").click()
    page.locator("#task-title").fill("Review task")
    page.locator("#save-task-button").click()
    page.get_by_role("button", name="Edit Review task").click()
    page.locator("#task-title").fill("Reviewed task")
    page.locator("#save-task-button").click()
    page.get_by_role("checkbox", name="Mark complete: Reviewed task").click()
    expect(page.get_by_role("checkbox", name="Mark incomplete: Reviewed task")).to_be_visible()
    page.route("**/api/tasks/*", lambda route: route.fulfill(status=401, json={"detail": "Invalid token."}))
    page.get_by_role("checkbox", name="Mark incomplete: Reviewed task").click()
    expect(page.locator("#auth-screen")).to_be_visible()
    expect(page.locator("#auth-error")).to_contain_text("session has expired")
    expect(page.locator("#app-shell")).to_be_hidden()


def test_static_demo_remains_available_without_login(static_frontend_server, page):
    page.goto(static_frontend_server)
    expect(page.locator("#app-shell")).to_be_visible()
    expect(page.locator("#auth-screen")).to_be_hidden()
    expect(page.locator("#sign-out-button")).to_be_hidden()
    page.locator("#new-task-button").click()
    page.locator("#task-title").fill("Demo task")
    page.locator("#save-task-button").click()
    expect(page.get_by_text("Demo task", exact=True)).to_be_visible()
    page.reload()
    expect(page.get_by_text("Demo task", exact=True)).to_be_visible()


def test_task_interactions_in_static_demo(static_frontend_server, page):
    page.goto(static_frontend_server)
    page.locator("#new-task-button").click()
    page.locator("#task-title").fill("A <b>safe</b> task")
    page.locator("#task-tag").fill("Work")
    page.locator("#save-task-button").click()
    expect(page.get_by_text("A <b>safe</b> task", exact=True)).to_be_visible()
    assert page.locator(".task-name b").count() == 0

    page.get_by_role("button", name="Edit A <b>safe</b> task").click()
    page.locator("#task-title").fill("Edited task")
    page.locator("#save-task-button").click()
    page.get_by_role("checkbox", name="Mark complete: Edited task").click()
    page.get_by_role("button", name="Completed", exact=False).click()
    expect(page.get_by_text("Edited task", exact=True)).to_be_visible()
    page.get_by_role("searchbox", name="Search tasks").fill("missing")
    expect(page.get_by_text("No tasks found.")).to_be_visible()
    page.get_by_role("searchbox", name="Search tasks").fill("")
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Delete Edited task").click()
    expect(page.get_by_text("Edited task", exact=True)).to_have_count(0)
