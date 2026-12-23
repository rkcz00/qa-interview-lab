"""Real Auth UI: one disposable PostgreSQL database and two owned loopback processes."""

import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
from types import SimpleNamespace
from uuid import uuid4

import psycopg
from psycopg import sql
import pytest
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tests.api.harness import backend_http


def pytest_addoption(parser):
    parser.addoption("--qil-browser", choices=("chromium", "firefox", "webkit"), default="chromium",
                     help="Browser engine for the existing real HTTP/PostgreSQL E2E fixtures")


@pytest.fixture
def qil_browser(request):
    engine = request.config.getoption("--qil-browser")
    with sync_playwright() as playwright:
        browser = getattr(playwright, engine).launch(timeout=20_000)
        try:
            yield browser
        finally:
            browser.close()
            if browser.is_connected():
                pytest.fail("E2E browser cleanup failed", pytrace=False)
    print("BROWSER_CLEANUP=PASS engine=" + engine)


@pytest.fixture(scope="session")
def auth_app():
    if not (ROOT / "frontend/dist/index.html").is_file():
        pytest.fail("Build frontend before Auth E2E", pytrace=False)
    node = shutil.which("node")
    if not node or not os.environ.get("POSTGRES_PASSWORD"):
        pytest.fail("Auth E2E requires Node.js and process-local PostgreSQL credentials", pytrace=False)
    host = os.environ.get("POSTGRES_HOST", "127.0.0.1")
    if host not in {"127.0.0.1", "localhost", "::1"}:
        pytest.fail("Auth E2E only uses loopback PostgreSQL", pytrace=False)
    database = "test_qil006_" + uuid4().hex
    connection_options = {
        "host": host, "port": os.environ.get("POSTGRES_PORT", "5432"),
        "user": os.environ.get("POSTGRES_USER", "qil"),
        "password": os.environ["POSTGRES_PASSWORD"], "connect_timeout": 3,
    }
    try:
        maintenance = psycopg.connect(dbname="postgres", autocommit=True, **connection_options)
    except psycopg.Error:
        pytest.fail("Auth E2E PostgreSQL connection failed; credentials were not logged", pytrace=False)
    created = False
    processes = []
    resource_file = None
    resource_directory = os.environ.get("QIL_TEST_RESOURCE_DIRECTORY")
    if resource_directory:
        directory = Path(resource_directory).resolve()
        if not directory.is_relative_to((ROOT / ".cache").resolve()) or directory.is_symlink():
            pytest.fail("Local resource registry must stay in the ignored project cache", pytrace=False)
        directory.mkdir(parents=True, exist_ok=True)
        resource_file = directory / (database + ".json")
        if resource_file.exists():
            pytest.fail("Resource ownership marker must be new", pytrace=False)

    def record_resources(stage):
        if resource_file:
            resource_file.write_text(json.dumps({"task": "Python1-local-verification", "stage": stage,
                "pytest_pid": os.getpid(), "database": database, "created": created,
                "process_ids": [process.pid for process in processes]}), encoding="utf-8")
    try:
        with maintenance.cursor() as cursor:
            cursor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database)))
        created = True
        record_resources("database-created")
        backend_env = dict(os.environ, DJANGO_SETTINGS_MODULE="config.settings", DJANGO_DEBUG="true",
            DJANGO_ALLOWED_HOSTS="127.0.0.1,localhost", DJANGO_SECRET_KEY=secrets.token_urlsafe(48),
            POSTGRES_DB=database, POSTGRES_TEST_DB="unused_" + uuid4().hex,
            POSTGRES_HOST=host, PYTHONDONTWRITEBYTECODE="1")
        migrated = subprocess.run([sys.executable, "-B", str(ROOT / "tests/e2e/migrate_verified.py"), database],
            cwd=ROOT, env=backend_env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=60)
        if migrated.returncode:
            pytest.fail("Auth E2E disposable database migration failed", pytrace=False)
        if json.loads(migrated.stdout) != {"migration": "PASS", "provenance": "PASS", "fixture_cleanup": "PASS"}:
            pytest.fail("Auth E2E verified provenance fixture did not pass", pytrace=False)
        owned_topics = set()

        def learning_data(action, topic_ids=()):
            if action != "create" and (not topic_ids or not set(topic_ids).issubset(owned_topics)):
                pytest.fail("Learning E2E may change only topics created by this fixture", pytrace=False)
            result = subprocess.run([sys.executable, "-B", str(ROOT / "tests/e2e/learning_data.py"),
                database, action, *topic_ids], cwd=ROOT, env=backend_env, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
            if result.returncode:
                pytest.fail("Learning E2E fixture operation failed; credentials were not logged", pytrace=False)
            data = json.loads(result.stdout)
            if action == "create":
                owned_topics.update(data["ids"])
            if action == "cleanup":
                owned_topics.difference_update(topic_ids)
            return data

        owned_practice_topics = set()

        def practice_data(action, topic_ids=()):
            if action != "create" and (not topic_ids or not set(topic_ids).issubset(owned_practice_topics)):
                pytest.fail("Practice fixture may change only its owned topics", pytrace=False)
            result = subprocess.run([sys.executable, "-B", str(ROOT / "tests/e2e/practice_data.py"), database, action, *topic_ids],
                cwd=ROOT, env=backend_env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
            if result.returncode:
                pytest.fail("Practice fixture failed; private details suppressed", pytrace=False)
            data = json.loads(result.stdout)
            if action == "create":
                owned_practice_topics.update(data["ids"])
            if action == "cleanup":
                owned_practice_topics.difference_update(topic_ids)
            return data

        owned_admin_topics = set()
        owned_sectioned_topics = set()

        def sectioned_data(action, topic_id=None):
            if action == "cleanup" and topic_id not in owned_sectioned_topics:
                pytest.fail("Sectioned cleanup requires a fixture-owned topic", pytrace=False)
            command = [sys.executable, "-B", str(ROOT / "tests/e2e/sectioned_data.py"), database, action]
            if topic_id:
                command.append(topic_id)
            result = subprocess.run(command, cwd=ROOT, env=backend_env, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=45)
            if result.returncode:
                pytest.fail("Sectioned data fixture failed; private diagnostics suppressed", pytrace=False)
            payload = json.loads(result.stdout)
            if action in {"create", "course"}:
                owned_sectioned_topics.add(payload["id"])
            if action == "core":
                owned_sectioned_topics.update((payload["id"], payload["archive"]))
            if action == "cleanup":
                owned_sectioned_topics.remove(topic_id)
            return payload

        def content_admin_data(action, **payload):
            if action == "own" and set(payload) == {"topic_id"} and str(payload["topic_id"]).isdigit():
                owned_admin_topics.add(payload["topic_id"])
                return {"owned": True}
            if action == "cleanup" and payload.get("topic_id") not in owned_admin_topics:
                pytest.fail("Content Admin cleanup is limited to topics created by this scenario", pytrace=False)
            if action not in {"editor", "inspect", "cleanup"}:
                pytest.fail("Unknown Content Admin fixture action", pytrace=False)
            result = subprocess.run([sys.executable, "-B", str(ROOT / "tests/e2e/content_admin_data.py"), database, action],
                cwd=ROOT, env=backend_env, input=json.dumps(payload).encode("utf-8"),
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
            if result.returncode:
                pytest.fail("Content Admin fixture failed; private data was not logged", pytrace=False)
            data = json.loads(result.stdout)
            if action == "cleanup":
                owned_admin_topics.remove(payload["topic_id"])
            return data

        with backend_http([sys.executable, "-B", str(ROOT / "tests/api/harness.py"), database],
                cwd=ROOT / "backend", env=backend_env) as (backend, backend_process):
            processes.append(backend_process)
            record_resources("backend-started")
            # Vite only needs the public proxy address, never database or Django secrets.
            frontend_env = {key: value for key, value in os.environ.items()
                if not key.startswith(("POSTGRES_", "DJANGO_", "VITE_"))}
            frontend_env["QIL_API_PROXY_TARGET"] = str(backend.base_url).rstrip("/")
            with backend_http([node, str(ROOT / "frontend/tests/preview-server.mjs")],
                    cwd=ROOT / "frontend", env=frontend_env) as (frontend, frontend_process):
                processes.append(frontend_process)
                record_resources("frontend-started")
                yield SimpleNamespace(url=str(frontend.base_url).rstrip("/"),
                    admin_url=str(backend.base_url).rstrip("/"), learning_data=learning_data,
                    content_admin_data=content_admin_data, practice_data=practice_data, sectioned_data=sectioned_data)
    finally:
        try:
            if created:
                # Only this fixture's randomly named database may be removed.
                with maintenance.cursor() as cursor:
                    cursor.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(database)))
                    cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (database,))
                    if cursor.fetchone() is not None:
                        pytest.fail("Auth E2E database cleanup failed", pytrace=False)
            if any(process.poll() is None for process in processes):
                pytest.fail("Auth E2E process cleanup failed", pytrace=False)
            record_resources("cleaned")
            print("AUTH_E2E_CLEANUP=PASS database and owned processes")
        finally:
            maintenance.close()


@pytest.fixture
def auth_browser(auth_app, qil_browser):
    return qil_browser


@pytest.fixture
def auth_page(auth_app, auth_browser):
    # No traces, HAR, video or persisted authentication state: these contain tokens.
    context = auth_browser.new_context(base_url=auth_app.url, locale="ru-RU")
    page = context.new_page()
    page.set_default_timeout(8_000)
    try:
        yield page
    finally:
        context.close()


@pytest.fixture
def learning_topics(auth_app):
    data = auth_app.learning_data("create")
    try:
        yield data
    finally:
        auth_app.learning_data("cleanup", data["ids"])


@pytest.fixture
def practice_topics(auth_app):
    data = auth_app.practice_data("create")
    try:
        yield data
    finally:
        auth_app.practice_data("cleanup", data["ids"])


@pytest.fixture
def sectioned_topic(auth_app):
    data = auth_app.sectioned_data("create")
    try:
        yield data
    finally:
        auth_app.sectioned_data("cleanup", data["id"])


@pytest.fixture
def reviewed_course(auth_app):
    data = auth_app.sectioned_data("course")
    try:
        yield data
    finally:
        auth_app.sectioned_data("cleanup", data["id"])
