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
    page.get_by_role("combobox", name="Tag").click()
    page.get_by_role("option", name="House").click()
    page.locator("#save-task-button").click()
    expect(page.locator(".task-tag", has_text="House")).to_be_visible()
    page.reload()
    expect(page.locator(".task-tag", has_text="House")).to_be_visible()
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


@pytest.mark.parametrize("width,height", [(1280, 720), (733, 347), (360, 320)])
def test_tag_suggestions_stay_in_view_and_support_keyboard(static_frontend_server, page, width, height):
    page.set_viewport_size({"width": width, "height": height})
    page.goto(static_frontend_server)
    page.locator("#new-task-button").click()
    tag = page.get_by_role("combobox", name="Tag")
    tag.click()
    suggestions = page.get_by_role("listbox", name="Tag suggestions")
    expect(suggestions).to_be_visible()
    bounds = suggestions.bounding_box()
    dialog_bounds = page.locator("#task-dialog").bounding_box()
    input_bounds = tag.bounding_box()
    assert bounds["x"] >= 0 and bounds["x"] + bounds["width"] <= width
    assert bounds["y"] >= 0 and bounds["y"] + bounds["height"] <= height
    assert bounds["y"] >= dialog_bounds["y"]
    assert bounds["y"] + bounds["height"] <= dialog_bounds["y"] + dialog_bounds["height"] + 1
    assert input_bounds["y"] >= dialog_bounds["y"]

    tag.press("ArrowUp")
    expect(tag).to_have_attribute("aria-activedescendant", "tag-option-4")
    last_option = page.get_by_role("option", name="Other").bounding_box()
    bounds = suggestions.bounding_box()
    assert last_option["y"] + last_option["height"] <= bounds["y"] + bounds["height"] + 1
    tag.press("ArrowDown")
    expect(tag).to_have_attribute("aria-activedescendant", "tag-option-0")
    tag.press("ArrowDown")
    tag.press("Enter")
    expect(tag).to_have_value("Work")
    expect(suggestions).to_be_hidden()
    expect(page.locator("#task-dialog")).to_be_visible()
    page.locator("#task-title").fill("Tagged task")
    page.locator("#save-task-button").click()
    expect(page.locator(".task-tag", has_text="Work")).to_be_visible()


def test_tag_suggestions_filter_and_select_with_mouse(static_frontend_server, page):
    page.goto(static_frontend_server)
    page.locator("#new-task-button").click()
    tag = page.get_by_role("combobox", name="Tag")
    tag.fill("hou")
    expect(page.get_by_role("option", name="House")).to_be_visible()
    expect(page.get_by_role("option", name="Work")).to_have_count(0)
    page.get_by_role("option", name="House").click()
    expect(tag).to_have_value("House")
    expect(page.get_by_role("listbox", name="Tag suggestions")).to_be_hidden()
    tag.click()
    expect(page.get_by_role("option", name="House")).to_be_visible()
    tag.press("Escape")
    page.locator("#task-title").fill("House task")
    page.locator("#save-task-button").click()
    expect(page.locator(".task-tag", has_text="House")).to_be_visible()


def test_tag_and_priority_dropdown_arrows_match(static_frontend_server, page):
    page.goto(static_frontend_server)
    page.locator("#new-task-button").click()
    tag_arrow = page.locator(".tag-toggle .dropdown-chevron")
    priority_arrow = page.locator(".priority-wrap .dropdown-chevron")
    expect(tag_arrow).to_be_visible()
    expect(priority_arrow).to_be_visible()
    assert tag_arrow.inner_html() == priority_arrow.inner_html()
    assert tag_arrow.bounding_box()["width"] == priority_arrow.bounding_box()["width"]
    assert tag_arrow.bounding_box()["height"] == priority_arrow.bounding_box()["height"]
    page.get_by_role("combobox", name="Priority").select_option("high")
    page.locator("#task-title").fill("High-priority task")
    page.locator("#save-task-button").click()
    expect(page.locator(".task-priority", has_text="high")).to_be_visible()


def test_tag_suggestions_can_be_selected_by_touch(static_frontend_server, page):
    context = page.context.browser.new_context(
        viewport={"width": 360, "height": 640}, has_touch=True, is_mobile=True,
    )
    try:
        mobile = context.new_page()
        mobile.goto(static_frontend_server)
        mobile.locator("#new-task-button").tap()
        mobile.get_by_role("combobox", name="Tag").tap()
        mobile.get_by_role("option", name="Work").tap()
        expect(mobile.get_by_role("combobox", name="Tag")).to_have_value("Work")
        expect(mobile.get_by_role("listbox", name="Tag suggestions")).to_be_hidden()
    finally:
        context.close()


def test_tag_suggestions_preserve_custom_tags_and_escape(static_frontend_server, page):
    page.goto(static_frontend_server)
    page.locator("#new-task-button").click()
    tag = page.get_by_role("combobox", name="Tag")
    tag.click()
    expect(page.get_by_role("listbox", name="Tag suggestions")).to_be_visible()
    tag.press("Escape")
    expect(page.get_by_role("listbox", name="Tag suggestions")).to_be_hidden()
    expect(page.locator("#task-dialog")).to_be_visible()
    tag.fill("Custom tag")
    page.locator("#task-title").fill("Custom task")
    page.locator("#save-task-button").click()
    expect(page.locator(".task-tag", has_text="Custom tag")).to_be_visible()
    page.get_by_role("button", name="Edit Custom task").click()
    expect(tag).to_have_value("Custom tag")
    tag.click()
    expect(page.get_by_role("option", name="School")).to_be_visible()
    page.get_by_role("option", name="Work").click()
    page.locator("#save-task-button").click()
    expect(page.locator(".task-tag", has_text="Work")).to_be_visible()
    page.reload()
    expect(page.locator(".task-tag", has_text="Work")).to_be_visible()
