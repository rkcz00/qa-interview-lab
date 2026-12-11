"""Real section-scoped flow and the exact reviewed Python 1 reader, all engines."""

import re
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import expect

from tests.e2e.test_auth_ui import check
from tests.e2e.test_learning_ui import signed_in
from tests.e2e.test_assessment_ui import request_post
from tests.e2e.reader_helpers import contents, open_reader, read_current, reading

pytestmark = pytest.mark.cross_browser
SIZES = [{"width": 1280, "height": 900}, {"width": 390, "height": 844}]


@pytest.mark.parametrize("size", SIZES, ids=["desktop", "mobile"])
def test_section_start_retains_disabled_button_until_selected_translation_is_ready(auth_page, sectioned_topic, size):
    page=auth_page;page.set_viewport_size(size);signed_in(page)
    topic=sectioned_topic['id'];section=sectioned_topic['sections'][0]
    open_reader(page,topic,section_id=section);read_current(page,topic,section)
    page.get_by_role('link',name='Пройти тест раздела',exact=True).click()
    expect(page.locator('main h1')).to_be_focused()
    start=page.get_by_role('button',name='Начать тест',exact=True)
    expect(start).to_be_enabled();original=start.element_handle()
    held=[];posts=[]
    pattern=f'**/api/v1/topics/{topic}/sections/{section}/?language=en'
    page.route(pattern,lambda route:held.append(route))
    page.on('request',lambda r:posts.append(r.post_data_json) if r.method=='POST' and r.url.endswith('/attempts/') else None)
    page.get_by_role('radio',name='English',exact=True).check()
    expect(start).to_be_disabled()
    check(start.evaluate('(button,original)=>button===original',original),'Translation must retain the start button DOM identity')
    start.evaluate('button=>button.click()')
    check(posts==[],'A disabled pending-language button must never start a test')
    from time import monotonic
    deadline=monotonic()+8
    while not held and monotonic()<deadline:page.wait_for_timeout(25)
    check(len(held)==1,'Exactly one selected-translation GET must be held')
    held[0].continue_();page.unroute(pattern)
    expect(page.get_by_role('heading',name='Section 1',exact=True)).to_be_visible()
    expect(start).to_be_enabled();start.click()
    expect(page.locator('.question-card')).to_be_visible()
    expect(page.locator('.question-card h2')).to_have_attribute('lang','en')
    check(posts==[{'language':'en'}],'Only the explicit ready-language start may send one POST')


@pytest.mark.parametrize("size", SIZES, ids=["desktop", "mobile"])
def test_read_one_section_answer_finish_five_tasks_retry_delete_progress(auth_page, sectioned_topic, size):
    page = auth_page
    page.set_viewport_size(size)
    signed_in(page)
    topic, first, second = sectioned_topic['id'], *sectioned_topic['sections'][:2]
    contents(page, topic)
    open_reader(page, topic, section_id=first)
    expect(page.locator('.markdown-article table')).to_have_count(1)
    check(page.evaluate('!window.qilInjected'), 'Article HTML must remain inert')
    read_current(page, topic, first)
    check(reading(page.context, topic)['reading']['read_sections'] == 1, 'Only the current section is read')
    expect(page.locator('.reading-counter')).to_have_text('Прочитано разделов: 1 / 3')
    expect(page.locator('.reading-card .ui-loading')).to_have_count(0)
    posts=[]
    page.on('request',lambda r:posts.append(urlsplit(r.url).path) if r.method=='POST' and '/attempts/' in r.url else None)
    page.get_by_role('link',name='Пройти тест раздела',exact=True).click()
    expect(page.locator('main h1')).to_be_focused()
    page.get_by_role('radio',name='English',exact=True).check()
    expect(page.get_by_role('heading',name='Section 1',exact=True)).to_be_visible()
    page.get_by_role('button',name='Начать тест',exact=True).click()
    expect(page.locator('.question-card')).to_be_visible()
    expect(page.get_by_role('button',name='Завершить тест',exact=True)).to_have_count(0)
    for number in range(15):
        choices=page.locator('.question-card input')
        if number%2:
            choices.nth(0).check();choices.nth(1).check()
        else: choices.nth(0).check()
        answer=page.get_by_role('button',name='Ответить',exact=True)
        answer.focus();answer.press('Space')
        if number<14: expect(page.locator('.question-card h2')).to_be_focused()
    check(len(posts)==1,'Answer must never submit over HTTP')
    finish=page.get_by_role('button',name='Завершить тест',exact=True)
    finish.click()
    expect(page.get_by_role('heading',name='Результат теста',exact=True)).to_be_visible()
    check(len(posts)==2,'Finish must submit once')
    expect(page.locator('.result-summary dd').nth(1)).to_have_text('15')
    expect(page.locator('.section-task-list > li')).to_have_count(5)
    page.get_by_role('link',name='Открыть задачу',exact=True).first.click()
    expect(page.locator('main h1')).to_be_focused()
    page.get_by_role('button',name='Начать практику',exact=True).click()
    expect(page.locator('#practice-answer')).to_be_enabled()
    first_submission=urlsplit(page.url).path.split('/')[-1]
    page.locator('#practice-answer').fill('2')
    page.get_by_role('button',name='Отправить ответ',exact=True).click()
    expect(page.locator('.practice-result .ui-notice')).to_have_text('Верно')
    page.get_by_role('button',name='Пройти заново',exact=True).click()
    expect(page.locator('#practice-answer')).to_have_value('')
    second_submission=urlsplit(page.url).path.split('/')[-1]
    check(second_submission!=first_submission,'Retry needs a distinct submission')
    old=page.context.request.get(f'/api/v1/practice-submissions/{first_submission}/')
    check(old.status==200 and old.json()['data']['result']=={'verdict':'correct'},'Retry must preserve old result')
    page.get_by_role('button',name='Удалить работу',exact=True).click()
    page.get_by_role('button',name='Подтвердить удаление',exact=True).click()
    expect(page).to_have_url(re.compile('/topics/'+topic+'/sections/'+first+'/practice/[0-9]+$'))
    check(page.context.request.get(f'/api/v1/practice-submissions/{second_submission}/').status==404,'Delete only the selected work')
    check(request_post(page.context,f'/api/v1/topics/{topic}/sections/{second}/attempts/',{'language':'ru'}).status==403,'Another unread section stays locked')
    page.goto('/progress')
    card=page.locator(f'[data-topic-id="{topic}"]')
    expect(card.locator('.section-progress-list > li')).to_have_count(3)
    expect(card).to_contain_text('1 из 3 тестов успешно')
    expect(card).to_contain_text('17,78')
    check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'),'Mobile page must not overflow')


@pytest.mark.parametrize("size", SIZES, ids=["desktop", "mobile"])
def test_reviewed_python1_markdown_languages_history_anchors_and_palettes(auth_page, auth_app, reviewed_course, size, request):
    page=auth_page
    page.set_viewport_size(size)
    signed_in(page)
    topic=reviewed_course['id']; first,second,third=reviewed_course['sections']
    open_reader(page,topic,section_id=first)
    expect(page.locator('.markdown-article h2').first).to_have_text('Как условие выбирает действие')
    expect(page.locator('.markdown-article pre').first).to_contain_text('print')
    expect(page.locator('.markdown-article')).not_to_contain_text('<a id=')
    check(page.locator('.glossary dd code').count()>0,'Approved glossary inline code must render semantically')
    check('`' not in page.locator('.glossary dd').inner_text(),'Glossary must not display raw Markdown backticks')
    check(page.locator('.markdown-article a[href^="https://docs.python.org/"]').count()>0,'Official source link labels must render normally')
    check(page.locator('.markdown-article [id="md-ru-condition"]').count()==1,'Editorial anchor needs a safe heading ID')
    for theme in ('neutral','light','dark'):
        page.evaluate('(theme)=>{document.documentElement.dataset.theme=theme}',theme)
        check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'),'Reader must fit each palette and viewport')
    english=page.get_by_role('radio',name='English',exact=True)
    english.focus();english.press('Space')
    expect(page.locator('.article-body')).to_have_attribute('lang','en')
    expect(page.locator('.markdown-article h2').first).to_have_text('How a condition chooses an action')
    check(page.locator('.glossary dd code').count()>0 and '`' not in page.locator('.glossary dd').inner_text(),'English glossary must render approved inline code')
    expect(english).to_be_focused()
    page.reload()
    expect(page.locator('.article-body')).to_have_attribute('lang','en')
    page.get_by_role('link',name='Следующий раздел',exact=True).click()
    expect(page).to_have_url(re.compile('/sections/'+second+r'\?language=en$'))
    expect(page.locator('main h1')).to_be_focused()
    page.go_back()
    expect(page).to_have_url(re.compile('/sections/'+first+r'\?language=en$'))
    page.go_forward()
    expect(page.locator('.article-body')).to_have_attribute('lang','en')
    page.get_by_role('link',name='Следующий раздел',exact=True).click()
    expect(page).to_have_url(re.compile('/sections/'+third+r'\?language=en$'))
    expect(page.locator('main h1')).to_have_text('Strings, lists and functions')
    check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'),'Long real content must fit viewport')
    folder=Path(__file__).resolve().parents[2]/'.cache/python1/screenshots'
    folder.mkdir(parents=True,exist_ok=True)
    engine=request.config.getoption('--qil-browser')
    page.screenshot(path=str(folder/f'{engine}-reader-{size["width"]}.png'))
