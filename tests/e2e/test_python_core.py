"""Saved learner URLs cross the course boundary without changing section IDs."""
import re
import json
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.test_learning_ui import signed_in
from tests.e2e.reader_helpers import open_reader, read_current

pytestmark = pytest.mark.cross_browser
MANIFEST = Path(__file__).resolve().parents[2] / "content/courses/python_core/manifest.json"


@pytest.fixture
def python_core(auth_app):
    course = auth_app.sectioned_data("core")
    try:
        yield course
    finally:
        for key in ("id", "archive"):
            auth_app.sectioned_data("cleanup", course[key])


@pytest.mark.parametrize("size", [(1280, 900), (390, 844)], ids=["desktop", "mobile"])
def test_python_core_saved_links_and_progress(auth_page, python_core, size):
    page = auth_page
    page.set_viewport_size({"width": size[0], "height": size[1]})
    signed_in(page)
    topic, archive = python_core["id"], python_core["archive"]
    third, fourth = python_core["sections"][2:4]
    page.goto(f"/topics/{archive}?language=en")
    expect(page).to_have_url(re.compile(fr"/topics/{topic}\?language=en$"))
    expect(page.locator("main h1")).to_have_text("Python Core: language foundations, collections, functions and files")
    open_reader(page, topic, section_id=third)
    page.get_by_role("link", name="Следующий раздел", exact=True).click()
    expect(page).to_have_url(re.compile(f"/topics/{topic}/sections/{fourth}$"))
    old = f"/topics/{archive}/sections/{fourth}"
    page.goto(old + "?language=en#saved")
    expect(page).to_have_url(re.compile(fr"/topics/{topic}/sections/{fourth}\?language=en#saved$"))
    expect(page.locator(".article-body")).to_have_attribute("lang", "en")
    expected = json.loads(MANIFEST.read_text(encoding="utf-8"))["release"]["sizes"]
    expect(page.locator(".glossary dt")).to_have_count(expected["terms"])
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    read_current(page, topic, fourth)
    page.goto(old + "/test?language=en")
    expect(page.get_by_role("button", name="Начать тест", exact=True)).to_be_enabled()
    expect(page).to_have_url(re.compile(fr"/topics/{topic}/sections/{fourth}/test\?language=en$"))
    page.goto(old + "/practice/" + python_core["task"])
    expect(page).to_have_url(re.compile(f"/topics/{topic}/sections/{fourth}/practice/{python_core['task']}$"))
    expect(page.get_by_role("button", name="Начать практику", exact=True)).to_be_disabled()
    page.goto("/progress")
    expect(page.locator(f'[data-topic-id="{topic}"] .section-progress-list > li')).to_have_count(6)
    expect(page.locator(f'[data-topic-id="{archive}"]')).to_have_count(0)


@pytest.mark.parametrize("size", [(1280, 900), (390, 844)], ids=["desktop", "mobile"])
def test_core_release_readers_and_new_test(auth_page, python_core, size):
    page = auth_page
    page.set_viewport_size({"width": size[0], "height": size[1]})
    signed_in(page)
    topic = python_core["id"]
    expected = json.loads(MANIFEST.read_text(encoding="utf-8"))["release"]["sizes"]
    for index, sid in enumerate(python_core["sections"]):
        for language in ("ru", "en"):
            open_reader(page, topic, language, sid)
            body = page.locator(".article-body")
            expect(body).to_have_attribute("lang", language)
            expect(body.locator("pre code").first).to_be_visible()
            expect(body.locator("script, iframe")).to_have_count(0)
            url = f"/api/v1/topics/{topic}/sections/{sid}/?language={language}"
            source = page.request.get(url).json()["data"]["section"]["article_body"]
            anchors = re.findall(r"\{#([a-z0-9-]+)\}", source)
            assert anchors and all(a.startswith(language + "-") for a in anchors)
            rendered = body.locator("[id]").evaluate_all("(nodes) => nodes.map(n => n.id)")
            assert {"md-" + anchor for anchor in anchors}.issubset(rendered)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            expect(page.locator(".glossary dt")).to_have_count(expected["terms"])
        expect(page.locator(".section-task-list > li")).to_have_count(expected["tasks"][index])
    index = next(i for i, count in enumerate(expected["questions"]) if count > 15)
    section = python_core["sections"][index]
    open_reader(page, topic, "ru", section)
    read_current(page, topic, section)
    page.get_by_role("link", name="Пройти тест раздела", exact=True).click()
    page.get_by_role("button", name="Начать тест", exact=True).click()
    for number in range(expected["questions"][index]):
        page.locator(".question-card input").first.check()
        page.get_by_role("button", name="Ответить", exact=True).press("Space")
        if number + 1 < expected["questions"][index]:
            expect(page.locator(".question-card h2")).to_be_focused()
    page.get_by_role("button", name="Завершить тест", exact=True).click()
    expect(page.locator(".result-summary dd").nth(1)).to_have_text(str(expected["questions"][index]))
    expect(page.locator(".section-task-list > li")).to_have_count(expected["tasks"][index])
