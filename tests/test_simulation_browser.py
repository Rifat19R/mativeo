"""Browser with actual in-process FastAPI transport and real RDKit subprocess. No mocked engine results."""
from pathlib import Path
import sys,tempfile,json,hashlib,base64
from urllib.parse import urlsplit
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from fastapi.testclient import TestClient
from server import app
from simulation import gateway
r=Path(__file__).resolve().parents[1];checks={};errors=[]
with tempfile.TemporaryDirectory() as tmp:
 gateway.RUNS=Path(tmp);gateway.JOBS.clear();client=TestClient(app)
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);p=b.new_page(viewport={'width':1440,'height':900},accept_downloads=True);p.set_default_timeout(8000);p.on('pageerror',lambda e:errors.append(str(e)))
  # Route browser requests into actual local server's TestClient, including live subprocess execution.
  def route(rt):
   req=rt.request;u=urlsplit(req.url);path=u.path+('?' +u.query if u.query else '');h={k:v for k,v in req.headers.items() if k.lower() not in ('host','content-length','accept-encoding')};res=client.request(req.method,path,headers=h,content=req.post_data_buffer);headers={k:v for k,v in res.headers.items() if k.lower() not in ('content-length','content-encoding','transfer-encoding')};rt.fulfill(status=res.status_code,headers=headers,body=res.content)
  def bridge(path,method,headers,body):
   res=client.request(method,path,headers=headers,content=body);return {'status':res.status_code,'body':base64.b64encode(res.content).decode(),'type':res.headers.get('content-type','application/octet-stream')}
  p.expose_function('_realGateway',bridge)
  html=(r/'index.html').read_text();html=html.replace("if(!['http:','https:'].includes(location.protocol))throw Error('Offline HTML. Run python server.py and open http://127.0.0.1:8765.');",'')
  prefix="""<script>window._save={};Object.defineProperty(window,'localStorage',{value:{getItem:k=>window._save[k]||null,setItem:(k,v)=>window._save[k]=v,removeItem:k=>delete window._save[k]}});const orig=window.fetch;window.fetch=async (path,opts={})=>{if(typeof path==='string'&&path.startsWith('/api/simulation/')){const r=await window._realGateway(path,opts.method||'GET',opts.headers||{},opts.body||null);return new Response(Uint8Array.from(atob(r.body),c=>c.charCodeAt(0)),{status:r.status,headers:{'content-type':r.type}})}return orig(path,opts)}</script>"""
  p.set_content(prefix+html,timeout=15000);p.wait_for_selector('#mvDomainLanding');p.locator('[data-domain=chemistry]').click();p.locator('.mv-sim-header:not(#dynHeader)').click();p.wait_for_function("document.querySelector('#msConnection').textContent.includes('connected')");assert p.locator('#msEngine option').count()==5;assert p.locator('#msRun').is_enabled();p.screenshot(path=str(r/'previews/simulation-config.png'));checks['domain_scoped_engine_picker']=True
  p.locator('#msSmiles').fill('CCO');p.locator('#msRun').click();p.wait_for_function("document.querySelector('#msStatus').textContent.includes('completed')",timeout=20000);assert '-1.336' in p.locator('#msResult').inner_text();assert 'MMFF94' in p.locator('#msResult').inner_text();p.screenshot(path=str(r/'previews/simulation-result.png'));checks['real_rdkit_browser_to_result']=True;assert p.locator('#mvSimDialog .sx-prov[data-kind=computed]').is_visible();checks['computed_provenance_badge']=True
  with p.expect_download() as d:p.get_by_role('button',name='result.json',exact=True).click()
  data=json.loads(Path(d.value.path()).read_text());assert data['engine']=='rdkit' and len(data['atoms'])==9;checks['actual_result_download']=True
  p.get_by_role('button',name='Use in molecular laboratory').click();assert '9' in p.locator('#mcFacts').inner_text();checks['molecular_handoff']=True
  p.locator('.mv-sim-header:not(#dynHeader)').click();p.wait_for_function("document.querySelector('#msConnection').textContent.includes('connected')");p.locator('#msEngine').select_option('pyscf');assert p.locator('#msRun').is_disabled();checks['missing_engine_disabled']=True
  p.locator('#msClose').click();p.locator('#mvDomainSelect').select_option('materials');p.locator('.mv-sim-header:not(#dynHeader)').click();p.wait_for_function("document.querySelector('#msConnection').textContent.includes('connected')");assert p.locator('#msEngine option').count()==7;assert 'Results are shown only' in p.locator('#msResult').inner_text();checks['domain_isolation']=True
  p.locator('#msClose').click();p.locator('header .mv-theme-toggle').click();p.locator('.mv-sim-header:not(#dynHeader)').click();p.wait_for_function("document.querySelector('#msConnection').textContent.includes('connected')");p.screenshot(path=str(r/'previews/simulation-dark.png'));p.set_viewport_size({'width':390,'height':844});assert p.evaluate("document.querySelector('#mvSimDialog').scrollWidth <= document.querySelector('#mvSimDialog').clientWidth+2");p.screenshot(path=str(r/'previews/simulation-mobile.png'));checks['dark_mobile']=True
  p.locator('#msClose').click();assert p.locator('.mv-dev-links a').count()==4;checks['developer_links']=4;b.close()
checks['transport']='Injected HTML and mock storage; test-only fetch bridge → real FastAPI TestClient → real RDKit worker; native navigation blocked, no network socket qualification';checks['page_errors']=errors;assert not errors,errors;checks['html_sha256']=hashlib.sha256((r/'index.html').read_bytes()).hexdigest();(r/'docs'/'validation'/'simulation-browser-validation.json').write_text(json.dumps(checks,indent=2));print(checks)
