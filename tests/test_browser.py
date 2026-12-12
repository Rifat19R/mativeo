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
 p.locator('[data-domain=materials]').click();p.wait_for_selector('.mr-home-architect')
 print(checks['launch'],flush=True);p.screenshot(path=str(r/'previews/home.png'))
 assert p.locator('.mv-dev-links a').count()==4;assert p.locator('.mv-dev-links a').filter(has_text='LinkedIn').get_attribute('href')=='https://www.linkedin.com/in/quantumboy/';checks['developer_links']=4
 p.locator('[data-mv-launch=elements]').click();assert p.locator('.cx-element').count()==118;p.locator('#mrPick').click();p.locator('[data-z="22"]').click();p.locator('[data-z="8"]').click();assert 'Ti · O' in p.locator('#mrPickStatus').inner_text();p.locator('#mrPick').click();p.locator('#mrQuery').fill('TiO2');p.locator('#mrSearch').click();p.wait_for_function("document.querySelector('#mrSearchStatus').dataset.error==='true'");checks['offline_error_visible']=True;p.screenshot(path=str(r/'previews/explorer.png'))
 p.locator('#mrPrototype').locator('xpath=ancestor::details').evaluate('(e)=>e.open=true');p.locator('#mrPrototype').select_option('FCC');p.locator('#mrDemo').click();assert 'Cu' in p.locator('#mrDesigner h3').inner_text();p.locator('#mrNx').fill('8');p.locator('#mrNy').fill('1');p.locator('#mrNz').fill('9');p.locator('#mrRepeat').click();assert '288' in p.locator('#mrGeometry').inner_text();p.locator('#mrVacancy').click();assert '287' in p.locator('#mrGeometry').inner_text();assert 'unvalidated candidate' in p.locator('#mrDesigner').inner_text().lower();p.locator('#mrUndo').click();assert '288' in p.locator('#mrGeometry').inner_text();p.locator('#mrReset').click();assert '4' in p.locator('#mrGeometry').inner_text();p.screenshot(path=str(r/'previews/designer.png'));checks['geometry_edit_flow']=True
 p.locator('#mrJSON').locator('xpath=ancestor::details').evaluate('(e)=>e.open=true');
 with p.expect_download() as d:p.locator('#mrJSON').click()
 assert json.loads(Path(d.value.path()).read_text())['schema']=='mativeo.structure.v1';checks['structure_json_export']=True
 p.locator('#mrToWorkflow').click();assert 'Attached: Cu' in p.locator('#mrWfMaterial').inner_text();assert p.locator('.mr-node').count()==7;p.locator('.mr-node').nth(1).click();p.locator('[data-param=method]').fill('Conventional cell, no defect');p.locator('#mrDown').click();assert 'Invalid dependencies' in p.locator('#mrAudit').inner_text();p.locator('#mrUp').click();assert 'Incomplete plan' in p.locator('#mrAudit').inner_text();p.screenshot(path=str(r/'previews/workflow.png'));checks['workflow_dependency_validation']=True
 p.on('dialog',lambda d:d.accept())
 for t,n in [('MLIP',7),('Active learning',13),('ML',8),('DFT',7)]:
  p.locator('#mrWfType').select_option(t);p.locator('#mrWfReset').click();assert p.locator('.mr-node').count()==n;assert 'Incomplete plan' in p.locator('#mrAudit').inner_text()
 checks['workflow_templates']=4
 with p.expect_download() as d:p.locator('#mrExportPlan').click()
 plan=json.loads(Path(d.value.path()).read_text());assert plan['execution'].startswith('not executed');assert plan['material']['formula']=='Cu';checks['workflow_export']=True
 p.locator('#wbDialog .mv-theme-toggle').click();assert p.locator('html').get_attribute('data-mv-theme')=='dark';p.screenshot(path=str(r/'previews/workflow-dark.png'));p.locator('#wbDialog .mv-theme-toggle').click()
 p.locator('#mvToolSelect').select_option('elements');p.locator('.mv-calc-jump').click();p.locator('#cxFormula').fill('Ca(OH)2');p.locator('#cxFormulaApply').click();assert '74.092' in p.locator('#cxComposition').inner_text();checks['calculator_regression']=True
 for t in ['structure','slab','gallery','electronic','thermo','phase','data','plots']:
  p.locator('#mvToolSelect').select_option(t);assert p.locator('#wbTitle').is_visible();print(t,flush=True)
 checks['existing_workbench_launches']=8
 p.locator('#mvToolSelect').select_option('workflow');p.set_viewport_size({'width':390,'height':844});assert p.locator('#wbDialog').evaluate('(e)=>e.scrollWidth<=e.clientWidth+1');p.screenshot(path=str(r/'previews/workflow-mobile.png'));checks['mobile_width']=True
 b.close()
checks['page_errors']=errors;assert not errors,errors;checks['html_sha256']=hashlib.sha256((r/'index.html').read_bytes()).hexdigest();(r/'docs'/'validation'/'browser-validation.json').write_text(json.dumps(checks,indent=2));print(checks,flush=True)
