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
from tests.e2e.reader_helpers import contents, open_reader, read_current, reading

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
def test_learning_stages_compact_read_hint_primary_entries_and_disabled_start(auth_page, practice_topics, size):
    page = auth_page
    page.set_viewport_size(size)
    signed_in(page)
    topic = practice_topics['enabled']
    page.goto('/')
    expect(page.locator('.topic-list a').first).to_be_visible()
    expect(page.locator('.learning-stage,.reading-card')).to_have_count(0)
    contents(page, topic)

    def stages(complete=False):
        article = page.get_by_role('region', name='Статья', exact=True)
        test = page.get_by_role('region', name='Тест', exact=True)
        practice = page.get_by_role('region', name='Практика', exact=True)
        for region, title in ((article, 'Статья'), (test, 'Тест'), (practice, 'Практика')):
            expect(region.get_by_role('heading', name=title, level=2, exact=True)).to_be_visible()
            check(region.evaluate("e => { const s = getComputedStyle(e); return s.borderTopWidth === '1px' && parseFloat(s.marginTop) >= 20 && parseFloat(s.paddingTop) >= 16 }"),
                  'Learning stages need restrained borders and spacing')
        expect(article.get_by_role('heading', name='Словарь темы', level=3, exact=True)).to_be_visible()
        check(article.evaluate("e => e.getBoundingClientRect().bottom") <= test.evaluate("e => e.getBoundingClientRect().top") and
              test.evaluate("e => e.getBoundingClientRect().bottom") <= practice.evaluate("e => e.getBoundingClientRect().top"),
              'Article with glossary, test and practice must form separate ordered stages')
        hint = 'Статья и словарь используют один язык. Язык тестирования выбирается отдельно.'
        expect(page.get_by_text(hint, exact=True)).to_have_count(1)
        read = article.get_by_role('region', name='Состояние чтения', exact=True)
        expect(read.get_by_text(hint, exact=True)).to_be_visible()
        expect(page.get_by_role('heading', name='Состояние чтения', exact=True)).to_have_count(0)
        expect(read.get_by_role('status')).to_have_text('Прочитано' if complete else 'Не прочитано')
        check(read.bounding_box()['height'] <= (140 if size['width'] < 761 else 100), 'Read feedback must stay compact without hiding content')
        check(test.bounding_box()['height'] <= 240 and practice.bounding_box()['height'] <= 180, 'Activity stages must not become oversized cards')
        page.mouse.move(0, 0)
        page.keyboard.press('Tab')
        for entry in (test.get_by_role('link', name='Пройти тест', exact=True), practice.get_by_role('link', name='Открыть практику', exact=True)):
            expect(entry).to_have_class('ui-button ui-button--primary')
            entry.focus()
            expect(entry).to_be_focused()
            check(entry.evaluate("e => { const s = getComputedStyle(e); return s.backgroundColor === 'rgb(53, 107, 120)' && s.color === 'rgb(255, 255, 255)' && s.outlineWidth === '3px' && e.getBoundingClientRect().height >= 44 }"),
                  'Both active entries need the same accent, contrast and keyboard focus')
        fits(page)

    stages()
    visual(page, 'learning-stages', size)
    page.get_by_role('link', name='Открыть практику', exact=True).press('Enter')
    start = page.get_by_role('button', name='Начать практику', exact=True)
    expect(start).to_be_disabled()
    check(start.evaluate("e => { const s = getComputedStyle(e); return s.backgroundColor === 'rgb(225, 231, 236)' && s.color === 'rgb(83, 97, 109)' && s.cursor === 'not-allowed' }"),
          'A genuinely blocked practice start must remain visibly disabled')
    metadata = reading(page.context, topic, 'en')
    section = metadata['sections'][0]['section_id']
    open_reader(page, topic, 'en', section)
    expect(page.locator('.article-body')).to_have_attribute('lang', 'en')
    completed = read_current(page, topic, section)
    expect(page.locator('.reading-status [role=status]')).to_have_text('Прочитано')
    expect(page.locator('.reading-counter')).to_have_text('Прочитано разделов: 1 / 1')
    stages(complete=True)
    check(completed['reading']['is_read'], 'Compact feedback must still reflect the real aggregate Read')
    first_date = completed['sections'][0]['read_at']
    page.get_by_role('radio', name='Русский', exact=True).check()
    expect(page.locator('.article-body')).to_have_attribute('lang', 'ru')
    expect(page.get_by_role('radio', name='Русский', exact=True)).to_be_focused()
    expect(page.locator('.reading-status [role=status]')).to_have_text('Прочитано')
    check(reading(page.context, topic)['sections'][0]['read_at'] == first_date, 'Language changes must preserve the first shared read date')
    fits(page)


@pytest.mark.parametrize('size', SIZES, ids=['desktop', 'mobile'])
def test_neutral_glossary_definition_pairs_without_individual_frames(auth_page, learning_topics, size):
    page = auth_page
    page.set_viewport_size(size)
    signed_in(page)
    topic = learning_topics['first']
    for language in ('ru', 'en'):
        response = page.context.request.get('/api/v1/topics/' + topic + '/terms/?language=' + language)
        check(response.status == 200, 'The public glossary must remain available')
        terms = response.json()['data']
        for view, navigate in (('contents', contents), ('reader', open_reader)):
            navigate(page, topic, language)
            glossary = page.get_by_role('region', name='Словарь темы', exact=True)
            expect(glossary.get_by_role('heading', name='Словарь темы', level=3, exact=True)).to_be_visible()
            definitions = glossary.locator('dl')
            expect(definitions).to_have_attribute('lang', language)
            expect(definitions.locator(':scope > div')).to_have_count(len(terms))
            expect(definitions.get_by_role('term')).to_have_text([term['name'] for term in terms])
            expect(definitions.get_by_role('definition')).to_have_text([term['definition'] for term in terms])
            check(definitions.evaluate("""list => [...list.children].every((pair, index, pairs) => {
                const [term, definition] = pair.children, style = getComputedStyle(pair);
                if (pair.tagName !== 'DIV' || pair.children.length !== 2 || term.tagName !== 'DT' || definition.tagName !== 'DD') return false;
                const inside = definition.getBoundingClientRect().top - term.getBoundingClientRect().bottom;
                if (inside < 4 || inside > 12 || style.boxShadow !== 'none' || style.backgroundColor !== 'rgba(0, 0, 0, 0)') return false;
                if (['Top', 'Right', 'Bottom', 'Left'].some(side => parseFloat(style['border' + side + 'Width']) !== 0)) return false;
                if (index + 1 === pairs.length) return true;
                const between = pairs[index + 1].getBoundingClientRect().top - definition.getBoundingClientRect().bottom;
                return between >= 16 && between <= 24 && between > inside;
            })"""), 'Term and definition must stay paired in one unframed, moderately spaced list')
            check(glossary.evaluate("e => getComputedStyle(e).borderTopWidth === '1px'") and
                  page.locator('.assessment-entry').evaluate("e => getComputedStyle(e).borderTopWidth === '1px'"),
                  'The glossary and neighboring learning stages must keep their outer boundaries')
            fits(page)
            visual(page, 'glossary-' + view + '-' + language, size)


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
