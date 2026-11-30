"""QIL-048: approved editorial presentation on the real SPA and isolated PostgreSQL."""
import os
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.test_auth_ui import check, form
from tests.e2e.test_learning_ui import signed_in, topic_page
from tests.e2e.test_assessment_ui import choose_correct, confirm_answers, ensure_read, result
from tests.e2e.test_practice_ui import unlock, begin, result as practice_result
from tests.e2e.test_completion_ui import dialog
from tests.e2e.navigation_helpers import open_navigation, open_section_navigation

pytestmark = pytest.mark.cross_browser
SIZES = [{"width": 1280, "height": 900}, {"width": 390, "height": 844}]


def visual(page, name, size):
    target = os.environ.get('QIL_SOFT_NEUTRAL_VISUAL_DIR')
    if not target:
        return
    directory = Path(target).resolve()
    root = Path(__file__).resolve().parents[2]
    check(directory.parent == root / '.cache' and directory.name.startswith('qil048-'), 'Unsafe visual output directory')
    directory.mkdir(parents=True, exist_ok=True)
    # Public synthetic content only; never filled login forms or authentication state.
    page.screenshot(path=str(directory / (name + '-' + str(size['width']) + '.png')), full_page=True,
                    mask=[page.locator('.session-email')])


def fits(page):
    check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Editorial UI must fit the viewport')


def heading_focus(page, heading):
    # Establish keyboard modality before programmatic route/question focus.
    page.keyboard.press('Tab')
    heading.focus()
    expect(heading).to_be_focused()
    check(heading.evaluate("e => { const s = getComputedStyle(e); return e.matches(':focus-visible') && s.outlineWidth === '0px' && s.textDecorationLine.includes('underline') }"),
          'Heading focus must be underlined without a rectangular outline')


@pytest.mark.parametrize('size', SIZES, ids=['desktop', 'mobile'])
def test_neutral_auth_reader_keyboard_answer_and_result(auth_page, auth_app, learning_topics, size):
    page = auth_page
    page.set_viewport_size(size)
    for path, name in (('/login', 'login'), ('/register', 'register')):
        form(page, path)
        check(page.evaluate("getComputedStyle(document.documentElement).backgroundColor === 'rgb(245, 247, 250)' && getComputedStyle(document.documentElement).color === 'rgb(45, 53, 61)'"), 'Approved neutral canvas and ink must be used')
        expect(page.get_by_role('link', name='На главную', exact=True)).to_have_count(0)
        heading_focus(page, page.locator('h1'))
        control = page.get_by_label('Email', exact=True)
        control.focus()
        check(control.evaluate("e => getComputedStyle(e).outlineWidth === '3px'"), 'Controls retain a visible keyboard outline')
        fits(page)
        visual(page, name, size)
    signed_in(page)
    page.goto('/')
    expect(page.locator('.topic-list a')).to_have_count(2)
    menu = page.locator('.shell-menu-toggle')
    if size['width'] < 761:
        expect(menu).to_be_visible()
        expect(menu).to_have_attribute('aria-expanded', 'false')
    else:
        expect(menu).not_to_be_visible()
    open_navigation(page)
    expect(page.locator('.app-nav a[aria-current]')).to_have_attribute('href', '/')
    visual(page, 'catalog', size)
    page.goto('/session')
    expect(page.locator('.session-email')).to_be_visible()
    visual(page, 'session', size)
    topic_id = learning_topics['first']
    auth_app.learning_data('long_article', [topic_id])
    ensure_read(page, topic_id)
    topic_page(page, topic_id)
    article = page.locator('.article-body')
    # WebKit rounds fractional line boxes to 1/64 px; the CSS tokens remain exact.
    check(article.evaluate("(e, mobile) => { const s = getComputedStyle(e); return s.fontFamily.includes('Segoe UI') && s.fontFamily.includes('Arial') && s.fontSize === (mobile ? '18px' : '20px') && Math.abs(parseFloat(s.lineHeight) - (mobile ? 32.4 : 37)) < .02 }", size['width'] < 761), 'Approved article font and reading metrics must remain intact')
    open_section_navigation(page)
    if size['width'] >= 761:
        expect(page.locator('.section-menu-toggle')).not_to_be_visible()
    expect(page.locator('.section-navigation a[aria-current]')).to_be_visible()
    visual(page, 'reader-ru', size)
    page.get_by_role('radio', name='English', exact=True).check()
    expect(article).to_have_attribute('lang', 'en')
    expect(page.get_by_role('radio', name='English', exact=True)).to_be_focused()
    visual(page, 'reader-en', size)
    page.get_by_role('link', name='Пройти тест', exact=True).click()
    page.get_by_role('button', name='Начать тест', exact=True).click()
    expect(page.locator('.question-card')).to_be_visible()
    choose_correct(page)
    page.get_by_role('button', name='Предыдущий вопрос', exact=True).click()
    answer = page.get_by_role('button', name='Ответить', exact=True)
    answer.focus()
    page.keyboard.press('Enter')
    expect(page.locator('.question-card h2')).to_be_focused()
    check(page.locator('.question-card h2').evaluate("e => getComputedStyle(e).outlineWidth === '0px' && getComputedStyle(e).textDecorationLine.includes('underline')"), 'Answer focus retains its underlined heading')
    visual(page, 'test', size)
    confirm_answers(page)
    page.get_by_role('button', name='Завершить тест', exact=True).click()
    result(page)
    expect(page.locator('.result-summary > div')).to_have_count(3)
    visual(page, 'result', size)
    fits(page)


@pytest.mark.parametrize('size', SIZES, ids=['desktop', 'mobile'])
def test_neutral_practice_collection_status_and_reset_dialog(auth_page, practice_topics, size):
    page = auth_page
    page.set_viewport_size(size)
    page.emulate_media(reduced_motion='reduce')
    signed_in(page)
    topic = practice_topics['enabled']
    unlock(page, topic)
    page.goto('/topics/' + topic + '/practice')
    tasks = page.get_by_role('list', name='Задания практики', exact=True)
    expect(tasks.locator('li[data-task-id]')).to_have_count(1)
    metadata = page.context.request.get('/api/v1/topics/' + topic + '/practice/?language=ru').json()['data']
    expect(tasks.locator('li')).to_have_attribute('data-task-id', metadata['task_id'])
    visual(page, 'practice-preview', size)
    identifier = begin(page, topic)
    expect(page.locator('.practice-task')).to_have_attribute('data-submission-id', identifier)
    visual(page, 'practice', size)
    page.locator('#practice-answer').fill('9')
    page.get_by_role('button', name='Отправить ответ', exact=True).click()
    practice_result(page, correct=False)
    expect(page.locator('.practice-result [role=alert]')).to_have_text('Неверно')
    visual(page, 'practice-error', size)
    page.get_by_role('button', name='Пройти заново', exact=True).click()
    expect(page.locator('#practice-answer')).to_be_enabled()
    page.locator('#practice-answer').fill('2')
    page.get_by_role('button', name='Отправить ответ', exact=True).click()
    practice_result(page)
    expect(page.locator('.practice-result [role=status]')).to_have_text('Верно')
    visual(page, 'practice-success', size)
    page.goto('/progress')
    expect(page.locator('main .overall-progress')).to_be_visible()
    visual(page, 'progress', size)
    modal = dialog(page)
    expect(modal).to_be_visible()
    check(modal.evaluate("e => getComputedStyle(e).backgroundColor === 'rgb(252, 253, 254)'"), 'Reset dialog uses the shared paper surface')
    visual(page, 'reset', size)
    page.keyboard.press('Escape')
    expect(modal).not_to_be_visible()
    fits(page)
