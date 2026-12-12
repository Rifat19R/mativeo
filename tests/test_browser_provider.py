"""Frontend provider response contract with an explicitly synthetic test fixture; no live network."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json
r=Path(__file__).resolve().parents[1]
fixture={'source':'Materials Project','id':'mp-test-fixture','formula':'NaCl','retrieved_at':'TEST FIXTURE','url':'https://materialsproject.org/materials/mp-test-fixture','properties':{'band_gap':0,'formation_energy_per_atom':-1.25,'energy_above_hull':0},'structure':{'name':'Synthetic test cell','B':[[4,0,0],[0,4,0],[0,0,4]],'sites':[{'s':'Na','f':[0,0,0]},{'s':'Cl','f':[.5,.5,.5]}]}}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900},accept_downloads=True);p.set_default_timeout(5000);errors=[];p.on('pageerror',lambda e:errors.append(str(e))); requests=[]
 def handler(route):
  url=route.request.url
  if '/api/search?' in url:
   requests.append(url);route.fulfill(json={'records':[fixture],'rejected':0,'has_more':False})
  else:route.fulfill(content_type='text/html',body=(r/'index.html').read_text())
 p.route('https://mativeo.test/**',handler)
 try:
  p.goto('https://mativeo.test/',timeout=5000);p.wait_for_selector('#mvDomainLanding',timeout=3000)
 except Exception as e:
  print('HTTP navigation blocked; using injected HTML with explicit test-only protocol bypass.',flush=True)
  p.close();p=b.new_page(viewport={'width':1440,'height':900},accept_downloads=True);p.set_default_timeout(5000);p.on('pageerror',lambda e:errors.append(str(e))); prefix='<script>Object.defineProperty(window,"localStorage",{value:{getItem:()=>null,setItem:()=>{}}});window._requests=[];window.fetch=async(url)=>{window._requests.push(String(url));return new Response(JSON.stringify('+json.dumps({'records':[fixture],'rejected':0,'has_more':False})+'),{status:200,headers:{"Content-Type":"application/json"}})};</script>'; html=(r/'index.html').read_text();old="if(!['http:','https:'].includes(location.protocol))";assert html.count(old)>=1;p.set_content(prefix+html.replace(old,'if(false)',1),timeout=12000);p.wait_for_selector('#mvDomainLanding')
 p.locator('[data-domain=materials]').click();p.locator('[data-mv-launch=elements]').click();p.locator('#mrQuery').fill('NaCl');p.locator('#mrSearch').click();p.locator('.mr-result').first.click();assert 'mp-test-fixture' in p.locator('#mrDesigner').inner_text();assert '0 eV' in p.locator('#mrProps').inner_text();assert '-1.25 eV/atom' in p.locator('#mrProps').inner_text();assert p.locator('#mrLegend .mr-chip').count()==2;p.locator('#mrVacancy').click();assert 'Reference only' in p.locator('#mrDesigner').inner_text();p.locator('#mrToWorkflow').click();assert 'unvalidated candidate' in p.locator('#mrWfMaterial').inner_text();assert not errors,errors;requests=requests or p.evaluate('window._requests');assert 'formula=ClNa' in requests[0];b.close()
print('PASS: mocked provider response → viewer → edit → reference-only properties → workflow; no live API')
