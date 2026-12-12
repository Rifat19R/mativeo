from pathlib import Path
from playwright.sync_api import sync_playwright
import json,hashlib
r=Path(__file__).resolve().parents[1]; checks={}; errors=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900},accept_downloads=True);p.set_default_timeout(5000);p.on('pageerror',lambda e:errors.append(str(e)))
 try:
  p.goto((r/'index.html').as_uri(),timeout=3000);p.wait_for_selector('#mvDomainLanding',timeout=2000);checks['launch']='native file'
 except Exception:
  p.close();p=b.new_page(viewport={'width':1440,'height':900},accept_downloads=True);p.set_default_timeout(5000);p.on('pageerror',lambda e:errors.append(str(e)));p.set_content('<script>window._save={};Object.defineProperty(window,"localStorage",{value:{getItem:k=>window._save[k]||null,setItem:(k,v)=>window._save[k]=v}})</script>'+(r/'index.html').read_text(),timeout=12000);p.wait_for_selector('#mvDomainLanding');checks['launch']='injected HTML + mock localStorage'
 assert p.locator('#mvDomainLanding').is_visible() and not p.locator('#instHub').is_visible() and not p.locator('#mvChemistry').is_visible();p.screenshot(path=str(r/'previews/workspace-selection.png'));checks['initial_selector']=True
 p.locator('[data-domain=chemistry]').click();assert p.locator('#mvChemistry').is_visible() and not p.locator('#instHub').is_visible() and not p.locator('#masterySection').is_visible();assert '104.52' in p.locator('#mcMeasure').inner_text();assert '0.957' in p.locator('#mcMeasure').inner_text();p.screenshot(path=str(r/'previews/chemistry.png'));checks['chemistry_geometry']=True
 p.locator('#mcPreset').select_option('CH4');assert '109.47' in p.locator('#mcMeasure').inner_text();p.locator('#mcViewer [data-cf=plus]').click();p.locator('#mcViewer [data-cf=top]').click()
 p.locator('#mcFile').set_input_files({'name':'water.xyz','mimeType':'text/plain','buffer':b'3\nwater\nO 0 0 0\nH 1 0 0\nH 0 1 0\n'});p.wait_for_function("document.querySelector('#mcStatus').textContent.includes('Loaded local')");assert '90.00' in p.locator('#mcMeasure').inner_text();checks['xyz_import']=True
 with p.expect_download() as d:p.locator('#mcExport').click()
 assert Path(d.value.path()).read_text().startswith('3\n');checks['xyz_export']=True
 p.locator('[data-chem=reaction]').click();before=p.locator('#mcChart [data-wb-curve="0"]').get_attribute('d');p.locator('#mcBarrier').fill('1.5');after=p.locator('#mcChart [data-wb-curve="0"]').get_attribute('d');assert before!=after;assert '1.90' in p.locator('#mcReactionFacts').inner_text();p.screenshot(path=str(r/'previews/chemistry-reaction.png'));checks['reaction_graph']=True
 p.locator('[data-chem=plan]').click();p.locator('#mcMult').fill('2');assert 'inconsistent' in p.locator('#mcPlanAudit').inner_text();p.locator('#mcMult').fill('1');p.locator('#mcMethod').fill('PBE0');p.locator('#mcBasis').fill('def2-SVP');p.locator('#mcStages textarea').fill if False else None
 for el in p.locator('#mcStages textarea').all():el.fill('Specify convergence and validate against reference.')
 assert 'Planning fields complete' in p.locator('#mcPlanAudit').inner_text();p.screenshot(path=str(r/'previews/chemistry-workflow.png'))
 with p.expect_download() as d:p.locator('#mcPlanExport').click()
 plan=json.loads(Path(d.value.path()).read_text());assert plan['issues']==[] and plan['execution'].startswith('not executed');checks['chemistry_workflow']=True
 p.locator('#mvDomainSelect').select_option('materials');assert p.locator('#instHub').is_visible() and not p.locator('#mvChemistry').is_visible();p.screenshot(path=str(r/'previews/materials.png'));p.locator('[data-mv-launch=elements]').click();assert p.locator('#wbDialog').is_visible();assert p.locator('.cx-element').count()==118;checks['materials_periodic_table']=True
 p.locator('#wbDialog .mv-domain-switch').click();assert p.locator('#mvDomainLanding').is_visible();p.locator('[data-domain=chemistry]').click();assert p.locator('#mcMethod').input_value()=='PBE0' and p.locator('#mcPlanAudit').inner_text().startswith('Planning fields complete');checks['reversible_switch_and_state']=True
 p.locator('header .mv-theme-toggle').click();assert p.locator('html').get_attribute('data-mv-theme')=='dark';p.screenshot(path=str(r/'previews/chemistry-dark.png'));p.locator('header .mv-theme-toggle').click();p.locator('#mativeoHome').click();assert p.locator('#mvChemistry').is_visible();checks['theme_and_home']=True
 p.set_viewport_size({'width':390,'height':844});p.locator('#mvDomainSelect').select_option('choose');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.screenshot(path=str(r/'previews/mobile-selection.png'));p.locator('[data-domain=chemistry]').click();p.locator('[data-chem=molecule]').click();assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');checks['mobile_no_overflow']=True
 assert p.locator('.mv-dev-links a').count()==4;checks['developer_links']=4
 b.close()
checks['page_errors']=errors;assert not errors,errors;checks['html_sha256']=hashlib.sha256((r/'index.html').read_bytes()).hexdigest();(r/'docs'/'validation'/'domain-validation.json').write_text(json.dumps(checks,indent=2));print(checks)
