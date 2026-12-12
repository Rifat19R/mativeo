"""UI-only test with explicit fixture metadata and a real unavailable gateway. No model inference."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from fastapi.testclient import TestClient
from server import app
r=Path(__file__).resolve().parents[1];client=TestClient(app);errors=[];checks={};fixture=False;requests=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900});p.on('pageerror',lambda e:errors.append(str(e)));p.set_default_timeout(8000)
 def bridge(path,method,headers,body):
  if path.endswith('/engines'):
   x=client.get(path,headers={'X-Mativeo-Local':'1'}).json()
   if fixture:
    for row in x['engines']:
     if row['id']=='mace-md':row.update(available=True,profiles=[{'id':'test-committee','family':'mace-custom','domain':'molecule','elements':['H','C','O'],'members':3,'ready':True,'cuda':True},{'id':'test-single','family':'mace-off23','domain':'molecule','elements':['H','C','O'],'members':1,'ready':True,'cuda':False}])
     if row['id']=='chgnet-md':row.update(available=True,profiles=[{'id':'test-crystal','family':'chgnet','domain':'periodic','elements':['Si'],'members':1,'ready':True,'cuda':False}])
   return {'status':200,'data':x}
  if path.endswith('/jobs') and method=='POST':requests.append(json.loads(body));return {'status':503,'data':{'detail':'Fixture only — no model execution'}}
  return {'status':200,'data':[]}
 p.expose_function('_bridge',bridge)
 prefix="""<script>Object.defineProperty(window,'localStorage',{value:{getItem:()=>null,setItem:()=>{},removeItem:()=>{}}});window.fetch=async(path,opts={})=>{let x=await window._bridge(path,opts.method||'GET',opts.headers||{},opts.body||null);return new Response(JSON.stringify(x.data),{status:x.status,headers:{'Content-Type':'application/json'}})}</script>"""
 html=(r/'index.html').read_text().replace("if(!['http:','https:'].includes(location.protocol))throw Error('Offline HTML: run python server.py at http://127.0.0.1:8765 for real MD.');",'')
 p.set_content(prefix+html);p.locator('[data-domain=chemistry]').click();p.locator('#dynChemEntry').click();p.wait_for_function("document.querySelector('#dynConnection').textContent.includes('connected')");p.locator('#dynEngine').select_option('mace-md');assert p.locator('#dynRun').is_disabled();assert 'No compatible' in p.locator('#dynProfileInfo').inner_text();checks['real_unavailable_gateway_blocks_run']=True
 fixture=True;p.locator('#dynRefresh').click();p.wait_for_function("document.querySelector('#dynProfile').options.length===2");assert p.locator('#dynRun').is_disabled();p.locator('#dynAckScope').check();p.locator('#dynNeutral').check();assert p.locator('#dynRun').is_disabled();p.locator('#dynThreshold').fill('0.2');assert p.locator('#dynRun').is_enabled();checks['committee_explicit_threshold_and_scope']=True
 p.screenshot(path=str(r/'previews/mlmd-config-fixture.png'));p.locator('#dynRun').click();p.wait_for_function("document.querySelector('#dynStatus').textContent.includes('Fixture only')");assert requests[-1]['uq_threshold']==.2 and requests[-1]['engine']=='mace-md';checks['payload_only_no_execution']=True
 p.locator('#dynProfile').select_option('test-single');assert p.locator('#dynUQ').is_hidden();assert p.locator('#dynRun').is_disabled();p.locator('#dynAckScope').check();p.locator('#dynAckSingle').check();assert p.locator('#dynRun').is_enabled();checks['single_model_acknowledgement']=True
 p.locator('#dynModel').select_option('periodic');p.locator('#dynEngine').select_option('chgnet-md');assert p.locator('#dynMolecularState').is_hidden();assert p.locator('#dynProfile').input_value()=='test-crystal';checks['chgnet_periodic_profile']=True
 p.set_viewport_size({'width':390,'height':844});assert p.locator('#mvMDDialog').evaluate('d=>d.scrollWidth<=d.clientWidth+2');checks['mobile_layout']=True;b.close()
assert not errors,errors
checks.update(page_errors=errors,transport='Injected HTML and fixture metadata; no MLIP engine execution',html_sha256=hashlib.sha256((r/'index.html').read_bytes()).hexdigest());(r/'docs'/'validation'/'mlmd-browser-validation.json').write_text(json.dumps(checks,indent=2));print(checks)
