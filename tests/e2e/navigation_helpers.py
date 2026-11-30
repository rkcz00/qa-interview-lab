"""Use the production mobile menu rather than bypassing hidden controls."""
from playwright.sync_api import expect


def open_navigation(page):
    expect(page.locator('.app-shell:not(.is-checking)')).to_be_visible()
    toggle = page.get_by_role('button', name='Меню', exact=True)
    if toggle.is_visible() and toggle.get_attribute('aria-expanded') == 'false':
        toggle.click()
    expect(page.get_by_role('navigation', name='Основная навигация', exact=True)).to_be_visible()


def open_section_navigation(page):
    navigation = page.get_by_role('navigation', name='Разделы статьи', exact=True)
    expect(navigation).to_be_visible()
    toggle = navigation.locator('.section-menu-toggle')
    if toggle.is_visible() and toggle.get_attribute('aria-expanded') == 'false':
        toggle.click()
    expect(navigation.locator('.section-links')).to_be_visible()
