"""Design-system layer (system.css / system.js): structure, provenance labels and responsive guards.
UI-only. No engine execution, no network."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json, hashlib
r = Path(__file__).resolve().parents[1]; checks = {}; errors = []
PRE = '<script>window._save={};Object.defineProperty(window,"localStorage",{value:{getItem:k=>window._save[k]??null,setItem:(k,v)=>window._save[k]=String(v),removeItem:k=>delete window._save[k]}})</script>'
LEAK = "[...document.querySelectorAll('[hidden]')].filter(e=>getComputedStyle(e).display!=='none').map(e=>e.id||e.className||e.tagName)"
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', headless=True, args=['--no-sandbox'])
    p = b.new_page(viewport={'width': 1440, 'height': 900}); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.set_content(PRE + (r / 'index.html').read_text(), timeout=20000); p.wait_for_selector('#mvDomainLanding')
    # Landing: two workspace cards with illustrations and the four-label legend.
    assert p.locator('.md-choice .sx-art').count() == 2
    kinds = p.eval_on_selector_all('.sx-legend .sx-prov', 'e=>e.map(x=>x.dataset.kind)')
    assert kinds == ['edu', 'database', 'computed', 'unverified'], kinds; checks['landing_legend'] = kinds
    # Header: one workspace select, compute group, icon theme toggle, utilities menu.
    assert p.locator('header .sx-compute .mv-sim-header').count() == 2
    assert p.locator('header .sx-more #settingsBtn').count() == 1 and p.locator('header .sx-more #mvAbout').count() == 1
    p.locator('[data-domain=materials]').click()
    p.locator('.sx-more>summary').click(); p.locator('#settingsBtn').click(); assert p.locator('#settingsDialog').is_visible(); p.locator('#closeSettings').click()
    assert p.locator('.sx-more').get_attribute('open') is None; checks['utilities_menu'] = True
    # Workbench tools carry a provenance label matching their nature.
    expect = {'structure': 'edu', 'thermo': 'edu', 'elements': 'database', 'data': 'database', 'workflow': 'plan'}
    for tab, kind in expect.items():
        p.evaluate(f"wbOpen('{tab}')"); got = p.locator('#wbContent .sx-prov-row .sx-prov').first.get_attribute('data-kind')
        assert got == kind, (tab, got); assert p.locator('#wbContent .sx-prov-row').count() == 1
    checks['workbench_provenance'] = expect
    assert p.locator('#wbDialog .mv-home').is_hidden() and p.locator('#wbDialog .mv-domain-switch').is_visible(); p.evaluate('wbDialog.close()')
    # Chemistry: molecule label follows geometry state (preset -> edited/unvalidated).
    p.locator('#mvDomainSelect').select_option('chemistry')
    assert p.locator('#sxMolProv .sx-prov').get_attribute('data-kind') == 'edu'
    p.locator('#mcModeEdit').click(); p.locator('#mcOp').select_option('distance'); p.locator('#mcTarget').fill('1.10'); p.locator('#mcApply').click()
    p.wait_for_function("document.querySelector('#sxMolProv .sx-prov').dataset.kind==='unverified'"); checks['molecule_provenance_tracks_edits'] = True
    assert p.locator('[data-chem-panel=reaction] .sx-prov').get_attribute('data-kind') == 'edu'
    assert p.locator('[data-chem-panel=plan] .sx-prov').get_attribute('data-kind') == 'plan'
    # Hidden-attribute guard in MD dialog (molecular-state acknowledgement must stay hidden for periodic models).
    p.locator('#dynHeader').click(); p.locator('#dynModel').select_option('bulk')
    leaks = p.evaluate(LEAK); assert not leaks, leaks; checks['no_hidden_attribute_leaks'] = True
    p.locator('#dynClose').click()
    # Themes switch every surface token.
    for th in ['dark', 'light']:
        p.locator('header .mv-theme-toggle').click(); assert p.locator('html').get_attribute('data-mv-theme') == th
        bg = p.evaluate("getComputedStyle(document.body).backgroundColor"); checks[f'body_bg_{th}'] = bg
    assert checks['body_bg_dark'] != checks['body_bg_light']
    # Mobile: no horizontal overflow on the main screens and dialogs.
    p.set_viewport_size({'width': 390, 'height': 844})
    for d in ['choose', 'materials', 'chemistry']:
        p.locator('#mvDomainSelect').select_option(d); assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), d
    p.evaluate("wbOpen('elements')"); assert p.locator('#wbDialog').evaluate('d=>d.scrollWidth<=d.clientWidth+2'); checks['mobile_no_overflow'] = True
    assert p.locator('.mv-dev-links a').count() == 4; checks['developer_links'] = 4
    b.close()
assert not errors, errors
checks.update(page_errors=errors, html_sha256=hashlib.sha256((r / 'index.html').read_bytes()).hexdigest())
(r/'docs'/'validation'/'redesign-validation.json').write_text(json.dumps(checks, indent=2)); print(checks)
