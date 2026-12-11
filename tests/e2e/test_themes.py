"""QIL-050: UI preference on real Django/SPA/PostgreSQL, with no critical API mocks."""
import os
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.e2e.test_auth_ui import check, form
from tests.e2e.test_learning_ui import signed_in
from tests.e2e.test_assessment_ui import begin as begin_test, choose_correct, confirm_answers, result
from tests.e2e.test_practice_ui import begin as begin_practice, result as practice_result
from tests.e2e.test_completion_ui import dialog, wait_routes
from tests.e2e.reader_helpers import contents, open_reader
from tests.e2e.navigation_helpers import open_navigation
from tests.e2e.test_interviewer_questions import clipboard

pytestmark = pytest.mark.cross_browser
SIZES = [{'width': 1280, 'height': 900}, {'width': 390, 'height': 844}]
THEMES = ('neutral', 'light', 'dark')
KEY = 'qil-ui-theme'
PAGES = {'neutral': 'rgb(245, 247, 250)', 'light': 'rgb(255, 255, 255)', 'dark': 'rgb(24, 33, 43)'}
SURFACES = {'neutral': 'rgb(252, 253, 254)', 'light': 'rgb(245, 247, 251)', 'dark': 'rgb(34, 46, 59)'}


def choose_theme(page, theme, close=True):
    expect(page.locator('.theme-selector')).to_be_attached()
    mobile = page.viewport_size['width'] < 761
    shell = page.locator('.shell-theme-selector').count() == 1
    if shell and mobile:
        toggle = page.get_by_role('button', name='Меню', exact=True)
        expect(toggle).to_be_visible()
        if toggle.get_attribute('aria-expanded') == 'false':
            toggle.click()
    control = page.get_by_role('combobox', name='Тема оформления', exact=True)
    expect(control).to_be_visible()
    control.focus()
    control.select_option(theme)
    expect(control).to_have_value(theme)
    expect(control).to_be_focused()
    expect(page.locator('html')).to_have_attribute('data-theme', theme)
    check(page.evaluate('getComputedStyle(document.documentElement).backgroundColor') == PAGES[theme], 'The palette must apply immediately')
    if shell and mobile and close:
        page.get_by_role('button', name='Меню', exact=True).click()
    return control


def photo(page, theme, name, size):
    target = os.environ.get('QIL_SOFT_NEUTRAL_VISUAL_DIR')
    if not target:
        return
    directory = Path(target).resolve()
    root = Path(__file__).resolve().parents[2]
    check(directory.parent == root / '.cache' and directory.name.startswith('qil048-'), 'Theme screenshots need an owned local cache directory')
    if name.startswith('interviewer'):
        page.locator('.interviewer-manual' if name == 'interviewer-manual' else '.interviewer-block').scroll_into_view_if_needed()
    if name == 'loading':
        page.locator('.practice-form').scroll_into_view_if_needed()
    # Exact requested viewport; public synthetic content, empty Auth fields, masked email.
    page.screenshot(path=str(directory / f'theme-{theme}-{name}-{size["width"]}.png'),
                    full_page=False, mask=[page.locator('.session-email')])


def fits(page):
    check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Theme must not cause horizontal overflow')


def palettes(page, name, size, inspect=None):
    address = page.url
    for theme in THEMES:
        choose_theme(page, theme)
        check(page.url == address, 'Changing appearance must not navigate')
        if inspect:
            inspect(theme)
        fits(page)
        photo(page, theme, name, size)


@pytest.mark.parametrize('size', SIZES, ids=['desktop', 'mobile'])
def test_all_palettes_auth_learning_test_practice_interviewer_progress_and_reset(auth_page, auth_app, learning_topics, practice_topics, size):
    page = auth_page
    page.set_viewport_size(size)
    page.emulate_media(reduced_motion='reduce')
    clipboard(page)
    form(page, '/login')
    expect(page.locator('html')).to_have_attribute('data-theme', 'neutral')
    for theme in THEMES:
        form(page, '/login')
        choose_theme(page, theme)
        photo(page, theme, 'login', size)
        page.get_by_role('button', name='Войти', exact=True).click()
        expect(page.get_by_label('Email', exact=True)).to_be_focused()
        expect(page.locator('.field-error').first).to_be_visible()
        photo(page, theme, 'validation', size)
        form(page, '/register')
        expect(page.get_by_role('combobox', name='Тема оформления')).to_have_value(theme)
        photo(page, theme, 'register', size)
    signed_in(page)
    page.goto('/')
    expect(page.locator('.topic-list a').first).to_be_visible()
    writes = []
    page.on('request', lambda request: writes.append(True) if request.method == 'POST' else None)
    before = len(writes)
    palettes(page, 'catalog', size)
    check(len(writes) == before, 'Palette changes must never send POST')
    if size['width'] < 761:
        expect(page.locator('.shell-theme-selector')).not_to_be_visible()
        for theme in THEMES:
            choose_theme(page, theme, close=False)
            photo(page, theme, 'menu', size)
            page.get_by_role('button', name='Меню', exact=True).click()
    page.goto('/session')
    expect(page.locator('.session-email')).to_be_visible()
    palettes(page, 'session', size)

    topic = practice_topics['enabled']
    auth_app.practice_data('interviewer_questions', [topic])
    contents(page, topic)
    expect(page.locator('.interviewer-block')).to_be_visible()
    page.locator('.interviewer-block summary').click()
    page.locator('.interviewer-block').get_by_role('radio', name='English', exact=True).check()
    expect(page.locator('.interviewer-list')).to_have_attribute('lang', 'en')
    palettes(page, 'contents', size, lambda _: expect(page.locator('.interviewer-list')).to_have_attribute('lang', 'en'))
    page.locator('.interviewer-block').scroll_into_view_if_needed()
    palettes(page, 'interviewer', size)
    page.locator('.interviewer-block').get_by_role('button', name='Скопировать вопросы', exact=True).click()
    expect(page.locator('.interviewer-block [role=status]')).to_have_text('Вопросы скопированы.')
    palettes(page, 'interviewer-copied', size)
    page.evaluate('window.qilDenyCopy = true')
    page.locator('.interviewer-block').get_by_role('button', name='Скопировать вопросы', exact=True).click()
    expect(page.locator('.interviewer-manual textarea')).to_be_visible()
    palettes(page, 'interviewer-manual', size, lambda _: expect(page.locator('.interviewer-manual textarea')).not_to_be_editable())

    reading_topic = learning_topics['first']
    auth_app.learning_data('long_article', [reading_topic])
    open_reader(page, reading_topic, 'en')
    article = page.locator('.article-body')
    def readable(_):
        expect(article).to_have_attribute('lang', 'en')
        page.evaluate('document.fonts.ready')
        check(article.evaluate("e => {const s=getComputedStyle(e); return s.fontFamily.includes('Roboto') && document.fonts.check('16px Roboto', 'Пример example') && s.fontSize==='16px' && Math.abs(parseFloat(s.lineHeight)-25.6)<.02}"), 'Long articles keep the approved local Roboto metrics')
    palettes(page, 'reader', size, readable)
    page.reload()
    expect(article).to_have_attribute('lang', 'en')
    expect(page.locator('html')).to_have_attribute('data-theme', 'dark')
    page.go_back()
    page.go_forward()
    expect(article).to_have_attribute('lang', 'en')
    expect(page.locator('html')).to_have_attribute('data-theme', 'dark')

    begin_test(page, topic)
    choose_correct(page)
    selected = page.locator('.question-card input:checked').count()
    before = len(writes)
    palettes(page, 'test', size, lambda _: check(page.locator('.question-card input:checked').count() == selected, 'Theme changes preserve selected answers'))
    check(len(writes) == before, 'Changing the quiz palette must not submit or start another attempt')
    confirm_answers(page)
    page.get_by_role('button', name='Завершить тест', exact=True).click()
    result(page)
    palettes(page, 'result', size)
    page.goto('/topics/' + topic + '/practice')
    expect(page.get_by_role('button', name='Начать практику', exact=True)).to_be_enabled()
    palettes(page, 'practice-preview', size)
    submission = begin_practice(page, topic)
    field = page.locator('#practice-answer')
    field.fill('9')
    palettes(page, 'practice', size, lambda _: expect(field).to_have_value('9'))
    held = []
    pending_path = '**/api/v1/practice-submissions/' + submission + '/submit/'
    page.route(pending_path, lambda route: held.append(route))
    before = len(writes)
    page.get_by_role('button', name='Отправить ответ', exact=True).click()
    expect(page.locator('.practice-form [aria-busy=true]')).to_be_disabled()
    wait_routes(page, held)
    palettes(page, 'loading', size, lambda _: expect(page.locator('.practice-form [aria-busy=true]')).to_be_disabled())
    check(len(held) == 1 and len(writes) == before + 1, 'Palette changes preserve exactly one in-flight submit')
    for route in held:
        route.continue_()
    page.unroute(pending_path)
    practice_result(page, correct=False)
    palettes(page, 'practice-error', size)
    page.get_by_role('button', name='Пройти заново', exact=True).click()
    expect(field).to_be_enabled()
    field.fill('2')
    page.get_by_role('button', name='Отправить ответ', exact=True).click()
    practice_result(page)
    palettes(page, 'practice-success', size)
    page.goto('/progress')
    expect(page.locator('main .overall-percentage')).to_be_visible()
    completion = page.context.request.get('/api/v1/completion-progress/').json()
    palettes(page, 'progress', size)
    for theme in THEMES:
        choose_theme(page, theme)
        modal = dialog(page)
        check(modal.evaluate('e=>getComputedStyle(e).backgroundColor') == SURFACES[theme], 'Reset dialog must use the selected surface')
        expect(modal.get_by_role('button', name='Сбросить весь прогресс', exact=True)).to_be_disabled()
        fits(page)
        photo(page, theme, 'reset', size)
        page.keyboard.press('Escape')
        expect(modal).not_to_be_visible()
        expect(page.locator('main .reset-trigger')).to_be_focused()
    check(page.context.request.get('/api/v1/completion-progress/').json() == completion, 'Appearance and cancelled dialogs cannot change progress')
    check(page.evaluate("localStorage.length === 1 && localStorage.getItem('qil-ui-theme') === 'dark' && sessionStorage.length === 0"), 'Storage may contain only the theme ID')


@pytest.mark.parametrize('size', SIZES, ids=['desktop', 'mobile'])
def test_native_keyboard_theme_selection_preserves_answer_finish_focus(auth_page, learning_topics, size):
    page = auth_page
    page.set_viewport_size(size)
    signed_in(page)
    begin_test(page, learning_topics['first'])
    choice = page.locator('.question-card input').first
    choice.check()
    control = choose_theme(page, 'neutral', close=False)
    page.keyboard.press('Tab')
    control.focus()
    control.press('End')
    control.press('Enter')
    expect(control).to_have_value('dark')
    expect(control).to_be_focused()
    check(control.evaluate("e=>e.matches(':focus-visible') && getComputedStyle(e).outlineWidth==='3px'"), 'Native selector needs visible keyboard focus')
    if size['width'] < 761:
        page.get_by_role('button', name='Меню', exact=True).click()
    expect(choice).to_be_checked()
    page.get_by_role('button', name='Ответить', exact=True).press('Space')
    expect(page.locator('.question-card h2')).to_be_focused()
    page.locator('.question-card input').first.check()
    choose_theme(page, 'light')
    expect(page.locator('.question-card input').first).to_be_checked()
    page.get_by_role('button', name='Ответить', exact=True).press('Enter')
    expect(page.get_by_role('button', name='Завершить тест', exact=True)).to_be_visible()
    expect(page.locator('#answer-confirmation')).to_have_text('Ответ подтверждён.')
    fits(page)


@pytest.mark.parametrize('failure', ['get', 'set'])
@pytest.mark.parametrize('size', SIZES, ids=['desktop', 'mobile'])
def test_storage_denied_falls_back_to_neutral_without_breaking_auth_or_learning(auth_page, learning_topics, failure, size):
    page = auth_page
    page.set_viewport_size(size)
    if failure == 'get':
        page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new DOMException('Denied','SecurityError')}})")
    else:
        page.add_init_script("Storage.prototype.setItem = function(){throw new DOMException('Denied','QuotaExceededError')}")
    form(page, '/login')
    control = page.get_by_role('combobox', name='Тема оформления', exact=True)
    if failure == 'set':
        control.select_option('dark')
    expect(control).to_have_value('neutral')
    expect(control).to_be_disabled()
    expect(page.get_by_role('status')).to_have_text('Хранилище настроек недоступно. Используется нейтральная тема.')
    expect(page.locator('html')).to_have_attribute('data-theme', 'neutral')
    signed_in(page)
    contents(page, learning_topics['first'])
    if failure == 'set':
        open_navigation(page)
        page.get_by_role('combobox', name='Тема оформления', exact=True).select_option('dark')
    open_navigation(page)
    expect(page.get_by_role('combobox', name='Тема оформления', exact=True)).to_be_disabled()
    expect(page.locator('html')).to_have_attribute('data-theme', 'neutral')
    check(page.context.request.get('/api/v1/auth/me/').status == 200, 'Unavailable preferences must not break session authentication')
    fits(page)


@pytest.mark.parametrize('size', SIZES, ids=['desktop', 'mobile'])
def test_theme_stays_accessible_during_session_network_error(auth_page, size):
    page = auth_page
    page.set_viewport_size(size)
    signed_in(page)
    pattern = '**/api/v1/auth/me/'
    page.route(pattern, lambda route: route.abort('failed'))
    page.goto('/session')
    expect(page.get_by_role('alert')).to_be_visible()
    choose_theme(page, 'dark')
    page.unroute(pattern)
    page.reload()
    expect(page.locator('.session-email')).to_be_visible()
    expect(page.locator('html')).to_have_attribute('data-theme', 'dark')
    fits(page)
