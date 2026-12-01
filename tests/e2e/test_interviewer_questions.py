"""Real oral-content API/SPA; only the browser clipboard boundary is deterministic."""
import re

import pytest
from playwright.sync_api import expect

from tests.e2e.reader_helpers import contents
from tests.e2e.test_auth_ui import check
from tests.e2e.test_learning_ui import signed_in
from tests.e2e.test_assessment_ui import request_post
from tests.e2e.test_soft_neutral import visual

pytestmark = pytest.mark.cross_browser
SIZES = [{'width': 1280, 'height': 900}, {'width': 390, 'height': 844}]


def clipboard(page, denied=False):
    # Never overwrite the human user's OS clipboard. No HTTP responses are mocked.
    page.add_init_script("""(() => {
        window.qilCopyCalls = []; window.qilDenyCopy = DENIED;
        Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
            writeText: async value => { window.qilCopyCalls.push(value);
                if (window.qilDenyCopy) throw new DOMException('Denied', 'NotAllowedError'); }
        }});
    })();""".replace('DENIED', 'true' if denied else 'false'))


def metadata(page, topic, language='ru'):
    response = page.context.request.get('/api/v1/topics/' + topic + '/interviewer-questions/?language=' + language)
    check(response.status == 200, 'Published oral questions must be readable')
    return response.json()['data']


def numbered(data):
    return data['title'] + '\n\n' + '\n\n'.join(str(index + 1) + '. ' + question['text'] for index, question in enumerate(data['questions']))


def block(page):
    return page.get_by_role('region', name='Вопросы для интервьюера', exact=True)


def open_questions(page):
    section = block(page)
    expect(section).to_be_visible()
    summary = section.locator('summary')
    summary.focus()
    summary.press('Enter')
    expect(section.locator('details')).to_have_attribute('open', '')
    expect(summary).to_be_focused()
    check(summary.evaluate("e => getComputedStyle(e).outlineWidth === '3px'"), 'Native disclosure needs visible keyboard focus')
    return section


def fits(page):
    check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Oral questions must fit desktop/mobile')


@pytest.mark.parametrize('size', SIZES, ids=['desktop', 'mobile'])
@pytest.mark.parametrize('count', [0, 1, 3])
def test_optional_oral_list_keyboard_independent_language_and_explicit_copy(auth_page, auth_app, learning_topics, size, count):
    page = auth_page
    page.set_viewport_size(size)
    clipboard(page)
    signed_in(page)
    topic = learning_topics['first']
    if count:
        auth_app.learning_data('interviewer_one' if count == 1 else 'interviewer_questions', [topic])
    before = page.context.request.get('/api/v1/completion-progress/').json()
    with page.expect_response(lambda r: '/topics/' + topic + '/interviewer-questions/' in r.url) as received:
        contents(page, topic)
    check(len(received.value.json()['data']['questions']) == count, 'The real optional list must match the test fixture')
    if not count:
        expect(block(page)).to_have_count(0)
        check(page.evaluate('window.qilCopyCalls.length') == 0, 'Empty content must never copy')
        return
    section = block(page)
    expect(section.locator('details')).not_to_have_attribute('open', '')
    visual(page, 'interviewer-collapsed-' + str(count), size)
    expect(section.get_by_role('button', name='Скопировать вопросы', exact=True)).not_to_be_visible()
    section = open_questions(page)
    russian = metadata(page, topic)
    expect(section.locator('ol li')).to_have_text([q['text'] for q in russian['questions']])
    visual(page, 'interviewer-ru-' + str(count), size)
    check(page.evaluate('window.qilCopyCalls.length') == 0, 'Expanding must never copy')
    english = section.get_by_role('radio', name='English', exact=True)
    english.check()
    expect(section.locator('ol')).to_have_attribute('lang', 'en')
    expect(english).to_be_focused()
    expect(page.locator('.learning-header').get_by_role('radio', name='Русский', exact=True)).to_be_checked()
    page.locator('.learning-header').get_by_role('radio', name='English', exact=True).check()
    expect(page.locator('.learning-header').get_by_role('radio', name='English', exact=True)).to_be_focused()
    expect(section.locator('details')).to_have_attribute('open', '')
    expect(section.get_by_role('radio', name='English', exact=True)).to_be_checked()
    english_data = metadata(page, topic, 'en')
    expect(section.locator('ol li')).to_have_text([q['text'] for q in english_data['questions']])
    check(page.evaluate('window.qilCopyCalls.length') == 0, 'Language switches must never copy')
    copy_button = section.get_by_role('button', name='Скопировать вопросы', exact=True)
    copy_button.focus()
    copy_button.press('Enter')
    expect(section.get_by_role('status')).to_have_text('Вопросы скопированы.')
    expect(copy_button).to_be_focused()
    visual(page, 'interviewer-en-copied-' + str(count), size)
    check(page.evaluate('window.qilCopyCalls') == [numbered(english_data)], 'Copy must contain only the selected-language topic and numbered questions')
    section.locator('summary').press('Space')
    expect(section.locator('details')).not_to_have_attribute('open', '')
    expect(section.locator('ol')).not_to_be_visible()
    section.locator('summary').press('Enter')
    expect(section.locator('ol')).to_have_attribute('lang', 'en')
    check(page.evaluate('window.qilCopyCalls.length') == 1, 'Reopening must not copy again')
    check(page.context.request.get('/api/v1/completion-progress/').json() == before, 'Oral discussion cannot change progress')
    check(page.context.request.get('/api/v1/attempts/').json() == {'data': []}, 'Oral questions cannot create Assessment attempts')
    expect(section.locator('textarea:not([readonly]),form')).to_have_count(0)
    fits(page)


@pytest.mark.parametrize('size', SIZES, ids=['desktop', 'mobile'])
def test_denied_clipboard_offers_selected_readonly_text_and_explicit_retry(auth_page, auth_app, learning_topics, size):
    page = auth_page
    page.set_viewport_size(size)
    clipboard(page, denied=True)
    signed_in(page)
    topic = learning_topics['first']
    auth_app.learning_data('interviewer_questions', [topic])
    contents(page, topic)
    section = open_questions(page)
    expected = numbered(metadata(page, topic))
    section.get_by_role('button', name='Скопировать вопросы', exact=True).click()
    field = section.get_by_role('textbox', name='Вопросы для ручного копирования', exact=True)
    expect(field).to_be_focused()
    expect(field).to_have_value(expected)
    expect(field).not_to_be_editable()
    visual(page, 'interviewer-manual', size)
    expect(section.get_by_role('status')).to_have_text('Автоматическое копирование недоступно. Выделите текст и скопируйте его вручную.')
    section.get_by_role('button', name='Выделить текст', exact=True).click()
    expect(field).to_be_focused()
    check(field.evaluate('e => e.selectionStart === 0 && e.selectionEnd === e.value.length'), 'Manual fallback must select the complete plain text')
    check(page.evaluate('window.qilCopyCalls.length') == 1, 'Selecting text must not retry or bypass clipboard permission')
    page.evaluate('window.qilDenyCopy = false')
    section.get_by_role('button', name='Скопировать вопросы', exact=True).click()
    expect(section.get_by_role('status')).to_have_text('Вопросы скопированы.')
    expect(field).to_have_count(0)
    check(page.evaluate('window.qilCopyCalls.length') == 2, 'A second write requires another explicit user click')
    fits(page)


@pytest.mark.parametrize('size', SIZES, ids=['desktop', 'mobile'])
def test_oral_block_follows_practice_but_its_language_does_not_change_practice_or_test(auth_page, auth_app, practice_topics, size):
    page = auth_page
    page.set_viewport_size(size)
    signed_in(page)
    topic = practice_topics['enabled']
    auth_app.practice_data('interviewer_questions', [topic])
    contents(page, topic)
    section = open_questions(page)
    expect(page.locator('.practice-entry')).to_be_visible()
    check(page.locator('.practice-entry').bounding_box()['y'] + page.locator('.practice-entry').bounding_box()['height'] <= section.bounding_box()['y'], 'Oral block belongs after Practice')
    section.get_by_role('radio', name='English', exact=True).check()
    expect(section.locator('ol')).to_have_attribute('lang', 'en')
    expect(page.get_by_role('link', name='Открыть практику', exact=True)).to_have_attribute('href', '/topics/' + topic + '/practice')
    expect(page.get_by_role('link', name='Пройти тест', exact=True)).to_have_attribute('href', '/topics/' + topic + '/test')
    expect(page.locator('.learning-header').get_by_role('radio', name='Русский', exact=True)).to_be_checked()
    fits(page)


@pytest.mark.parametrize('size', SIZES, ids=['desktop', 'mobile'])
def test_oral_loading_failure_has_safe_retry_without_mocking_success(auth_page, auth_app, learning_topics, size):
    page = auth_page
    page.set_viewport_size(size)
    signed_in(page)
    topic = learning_topics['first']
    auth_app.learning_data('interviewer_questions', [topic])
    pattern = '**/api/v1/topics/' + topic + '/interviewer-questions/?*'
    page.route(pattern, lambda route: route.abort('failed'))
    contents(page, topic)
    section = open_questions(page)
    expect(section.get_by_role('alert')).to_have_text('Не удалось загрузить вопросы для интервьюера. Повторите загрузку.')
    expect(section.get_by_role('button', name='Скопировать вопросы', exact=True)).to_have_count(0)
    page.unroute(pattern)
    section.get_by_role('button', name='Повторить загрузку вопросов', exact=True).click()
    expect(section.locator('ol li')).to_have_count(3)
    fits(page)


@pytest.mark.parametrize('size', SIZES, ids=['desktop', 'mobile'])
def test_unpublish_removes_oral_content_and_never_uses_cached_questions(auth_page, auth_app, learning_topics, size):
    page = auth_page
    page.set_viewport_size(size)
    signed_in(page)
    topic = learning_topics['first']
    auth_app.learning_data('interviewer_questions', [topic])
    contents(page, topic)
    open_questions(page)
    auth_app.learning_data('draft', [topic])
    page.locator('.learning-header').get_by_role('radio', name='English', exact=True).check()
    expect(page.get_by_role('heading', name='Тема не найдена', exact=True)).to_be_visible()
    expect(block(page)).to_have_count(0)
    denied = page.context.request.get('/api/v1/topics/' + topic + '/interviewer-questions/')
    missing = page.context.request.get('/api/v1/topics/999999999/interviewer-questions/')
    check(denied.status == missing.status == 404 and denied.json() == missing.json(), 'Draft and absent oral content must have identical 404')


@pytest.mark.parametrize('size', SIZES, ids=['desktop', 'mobile'])
def test_session_loss_during_oral_translation_returns_to_login_without_old_text(auth_page, auth_app, learning_topics, size):
    page = auth_page
    page.set_viewport_size(size)
    signed_in(page)
    topic = learning_topics['first']
    auth_app.learning_data('interviewer_questions', [topic])
    contents(page, topic)
    section = open_questions(page)
    held = []
    pattern = '**/api/v1/topics/' + topic + '/interviewer-questions/?language=en'
    page.route(pattern, lambda route: held.append(route))
    section.get_by_role('radio', name='English', exact=True).check()
    expect(section.locator('.ui-loading')).to_be_visible()
    check(request_post(page.context, '/api/v1/auth/logout/', {}).status == 204, 'Synthetic logout must succeed')
    check(len(held) == 1, 'The selected oral translation must have one pending real GET')
    held[0].continue_()
    page.unroute(pattern)
    expect(page).to_have_url(re.compile(r'/login$'))
    expect(page.locator('.interviewer-block')).to_have_count(0)
