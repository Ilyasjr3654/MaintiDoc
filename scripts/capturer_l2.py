"""Capture actual Streamlit results using a headless browser test."""
import _bootstrap
from pathlib import Path
import re
from playwright.sync_api import sync_playwright

ROOT=_bootstrap.ROOT
env={}
for line in (ROOT/'.env').read_text(encoding='utf-8').splitlines():
    if line and not line.startswith('#') and '=' in line:
        key,value=line.split('=',1);env[key]=value
out=ROOT/'eval'/'captures';out.mkdir(parents=True,exist_ok=True)
chrome=Path('C:/Program Files/Google/Chrome/Application/chrome.exe')
def wait_results(page):
    try:
        page.get_by_role('heading',name=re.compile(r'^1\.')).first.wait_for(timeout=240000)
    except Exception:
        page.screenshot(path=str(out/'capture_error.png'))
        raise

with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=str(chrome) if chrome.exists() else None)
    page=browser.new_page(viewport={'width':1440,'height':1050},device_scale_factor=1)
    page.goto('http://localhost:8501',wait_until='networkidle')
    page.get_by_label('Jeton personnel',exact=True).fill(env['TOKEN_TECH_BATTERIE'])
    page.get_by_text('text',exact=True).click()
    page.get_by_label('Votre question',exact=True).fill('Que signifient B-101, B-102 et B-103 ?')
    page.get_by_role('button',name='Rechercher',exact=True).click()
    wait_results(page)
    page.wait_for_timeout(2000)
    page.screenshot(path=str(out/'recherche_texte.png'),animations='disabled')
    page=browser.new_page(viewport={'width':1440,'height':1050},device_scale_factor=1)
    page.goto('http://localhost:8501',wait_until='networkidle')
    page.get_by_label('Jeton personnel',exact=True).fill(env['TOKEN_TECH_BATTERIE'])
    page.get_by_label('Votre question',exact=True).fill('Que signifie ce triangle orange sur le banc batterie ?')
    page.locator('input[type=file]').set_input_files(str(ROOT/'eval/photos/q01.jpg'))
    page.get_by_role('button',name='Rechercher',exact=True).click()
    wait_results(page)
    page.wait_for_timeout(2000)
    page.screenshot(path=str(out/'recherche_photo.png'),animations='disabled')
    page=browser.new_page(viewport={'width':1440,'height':1050},device_scale_factor=1)
    page.goto('http://localhost:8501',wait_until='networkidle')
    page.get_by_label('Jeton personnel',exact=True).fill(env['TOKEN_TECH_RECHARGE'])
    page.get_by_label('Identifiant de la page ou figure',exact=True).fill('batterie_schema_p001_page')
    page.get_by_role('button',name='Ouvrir la source',exact=True).click()
    page.get_by_text('Acces refuse (HTTP 403)',exact=False).wait_for(timeout=60000)
    page.wait_for_timeout(2000)
    page.screenshot(path=str(out/'acces_refuse.png'),animations='disabled')
    browser.close()
print('Three actual browser screenshots captured; secrets are masked.')
