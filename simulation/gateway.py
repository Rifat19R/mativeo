"""Local-only, single active job, bounded subprocess lifecycle. Not a public multiuser service."""
import os,sys,json,time,uuid,threading,subprocess,signal,shutil
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from .core import ENGINES,availability,validate,config,sha,has
from . import public
router=APIRouter(prefix='/api/simulation'); ROOT=Path(__file__).resolve().parents[1]; RUNS=Path(os.getenv('MATIVEO_RUNS',str(ROOT/'runs'))).expanduser().resolve(); LOCK=threading.RLock(); JOBS={}; ACTIVE={'queued','running','cancelling'}
TIMEOUT=public.TIMEOUT if public.PUBLIC else 600; MAX_JOBS=30; MAX_BYTES=250*1024*1024
ARTIFACTS={'request.json','normalized.json','result.json','status.json','worker.log','geometry.xyz','geometry.mol','qe.in','qe.out','orca.inp','orca.out','xtb.out','vasp.out','POSCAR','INCAR','KPOINTS','lammps.in','lammps.out','argon.data','optimization.log','optimization.traj','vasprun.xml','trajectory.xyz','trajectory.lammpstrj','md-observables.csv','uq-stop.json','uq-candidate.xyz','mlmd-relaxation.json'}

def local(request):
 # Same-origin custom header prevents cross-origin form submissions and DNS rebinding is blocked by TrustedHostMiddleware.
 if request.headers.get('X-Mativeo-Local')!='1': raise HTTPException(403,'Use MATIVEO local interface')
 if public.PUBLIC:
  # Public demo: same-origin browser requests only; host allow-list is enforced by TrustedHostMiddleware.
  if not public.same_origin(request): raise HTTPException(403,'Origin rejected')
  return
 origin=request.headers.get('origin')
 if origin and origin not in ('http://127.0.0.1:8765','http://localhost:8765'): raise HTTPException(403,'Origin rejected')
 if request.client and request.client.host not in ('127.0.0.1','::1','testclient'): raise HTTPException(403,'Local clients only')
async def body(request):
 local(request); buf=bytearray()
 async for part in request.stream():
  buf.extend(part)
  if len(buf)>256_000: raise HTTPException(413,'Simulation input too large')
 try:return json.loads(buf,parse_constant=lambda v: (_ for _ in ()).throw(ValueError("Nonfinite JSON")))
 except (ValueError,UnicodeError):raise HTTPException(400,'Invalid JSON')
def snapshot(j):
 out={k:v for k,v in j.items() if k not in ('proc','dir','cancel','owner')}
 if j['status'] not in ACTIVE:out['artifacts']=sorted(n for n in ARTIFACTS if (j['status']=='completed' or n not in ('result.json','md-observables.csv','trajectory.xyz')) and (j['dir']/n).is_file() and not (j['dir']/n).is_symlink())
 return out
def job(id):
 if id not in JOBS: raise HTTPException(404,'Unknown session job')
 return JOBS[id]
def kill(p):
 try:
  if os.name=='posix': os.killpg(p.pid,signal.SIGKILL)
  else: subprocess.run(['taskkill','/PID',str(p.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
 except (ProcessLookupError,OSError,subprocess.TimeoutExpired):
  if p.poll() is None: p.kill()
def finish(j,status,error=None):
 d=j['dir']; (d/'POTCAR').unlink(missing_ok=True)
 for name in ('scratch','pseudo'): shutil.rmtree(d/name,ignore_errors=True)
 with LOCK:
  if j['cancel'] and status=='completed':
   status='cancelled';j.pop('result',None);j.pop('result_sha256',None)
  j.update(status=status,finished_at=time.time());j.pop('proc',None)
  if error:j['error']=error
  (j['dir']/'status.json').write_text(json.dumps(snapshot(j),indent=2,allow_nan=False))
def disk_usage(d):
 total=0
 for f in d.rglob('*'):
  try:
   if f.is_file() and not f.is_symlink():total+=f.stat().st_size
  except FileNotFoundError:continue
 return total
def run(j,q):
 d=j['dir']; p=None
 try:
  env=dict(os.environ); env.pop('MP_API_KEY',None)
  if env.get('MATIVEO_ENGINE_CONFIG'):env['MATIVEO_ENGINE_CONFIG']=str(Path(env['MATIVEO_ENGINE_CONFIG']).expanduser().resolve())
  env.update(OMP_NUM_THREADS=str(q['threads']),MKL_NUM_THREADS=str(q['threads']),OPENBLAS_NUM_THREADS=str(q['threads']),NUMEXPR_NUM_THREADS=str(q['threads']),PYTHONUNBUFFERED='1')
  if q.get('device')!='cuda':env['CUDA_VISIBLE_DEVICES']=''
  # No arbitrary executable, path or shell argument is accepted from the frontend.
  with open(d/'worker.log','w') as log:
   with LOCK:
    if j['cancel']:finish(j,'cancelled');return
    p=subprocess.Popen([sys.executable,str(ROOT/'simulation'/'worker.py')],cwd=d,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=os.name=='posix',creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name=='nt' else 0)
    j.update(proc=p,status='running',started_at=time.time())
   start=time.monotonic()
   while p.poll() is None:
    if j['cancel'] or time.monotonic()-start>TIMEOUT or disk_usage(d)>MAX_BYTES:
     kill(p);p.wait();finish(j,'cancelled' if j['cancel'] else 'failed',None if j['cancel'] else 'Time or disk budget exceeded');return
    time.sleep(.2)
  if j['cancel']:finish(j,'cancelled');return
  if p.returncode or not (d/'result.json').is_file():
   msg='Engine failed; inspect worker.log.'
   if (d/'error.json').is_file():msg=json.loads((d/'error.json').read_text()).get('error',msg)
   finish(j,'failed',msg);return
  if disk_usage(d)>MAX_BYTES:finish(j,'failed','Disk budget exceeded');return
  r=json.loads((d/'result.json').read_text());
  with LOCK:j['result']=r; j['result_sha256']=sha(d/'result.json')
  finish(j,'completed')
 except Exception as e:
  if p and p.poll() is None:kill(p);p.wait()
  finish(j,'failed',str(e)[:500])
 finally:
  # Do not retain licensed POTCARs or large QE scratch files in exported job folders.
  for name in ('POTCAR',): (d/name).unlink(missing_ok=True)
  for name in ('scratch','pseudo'): shutil.rmtree(d/name,ignore_errors=True)
@router.get('/engines')
def engines(request:Request):
 local(request)
 try: rows=[public.restrict(availability(x)) for x in ENGINES]
 except Exception as e:raise HTTPException(503,'Invalid local engine configuration: '+str(e)[:150])
 for row in rows:
  if row['id']=='pyscf' and not has('geometric'):row['tasks']=['energy'];row['scope']+='; optimization requires geomeTRIC'
  
 return {'engines':rows,'max_active':1,'timeout_seconds':TIMEOUT,'mode':('public demo; ' if public.PUBLIC else 'local only; ')+'no scientific qualification implied'}
@router.post('/jobs',status_code=202)
async def submit(request:Request):
 p=await body(request)
 try:q=validate(p)
 except (ValueError,TypeError,KeyError,OverflowError) as e:raise HTTPException(400,str(e)[:200])
 try:a=public.restrict(availability(q['engine']))
 except Exception:raise HTTPException(503,'Invalid local engine configuration; inspect operator config file')
 if not a['available']:raise HTTPException(503,'; '.join(a['missing']))
 if q['engine']=='pyscf' and q['task']=='optimize' and not has('geometric'):raise HTTPException(503,'Install geomeTRIC')
 owner=public.client_id(request) if public.PUBLIC else None
 if public.PUBLIC:
  q['threads']=min(q['threads'],public.MAX_THREADS)
 with LOCK:
  if any(j['status'] in ACTIVE for j in JOBS.values()):raise HTTPException(409,'Another visitor\'s calculation is running. Please try again in a few seconds.' if public.PUBLIC else 'One calculation at a time')
  if public.PUBLIC and not public.rate_ok(owner):raise HTTPException(429,'Demo limit reached for now. Please try again in a few minutes, or run MATIVEO locally.')
  RUNS.mkdir(parents=True,exist_ok=True)
  if public.PUBLIC:public.prune(RUNS,JOBS,ACTIVE)
  if sum(1 for x in RUNS.iterdir() if x.is_dir())>=MAX_JOBS:raise HTTPException(409,'Run limit reached. Archive old runs locally and restart.')
  id=uuid.uuid4().hex;d=RUNS/id;d.mkdir(mode=0o700);(d/'request.json').write_text(json.dumps(p,indent=2,allow_nan=False));(d/'normalized.json').write_text(json.dumps(q,indent=2,allow_nan=False));j={'id':id,'engine':q['engine'],'task':q['task'],'status':'queued','created_at':time.time(),'request_sha256':sha(d/'request.json'),'dir':d,'cancel':False,'owner':owner};JOBS[id]=j
  threading.Thread(target=run,args=(j,q),daemon=True).start();return snapshot(j)
@router.get('/jobs/{id}')
def poll(id:str,request:Request):
 local(request)
 with LOCK:return snapshot(job(id))
@router.get('/jobs')
def jobs(request:Request):
 local(request)
 owner=public.client_id(request) if public.PUBLIC else None
 with LOCK:return [snapshot(j) for j in reversed(list(JOBS.values())) if owner is None or j.get('owner')==owner]
@router.post('/jobs/{id}/cancel')
def cancel(id:str,request:Request):
 local(request)
 with LOCK:
  j=job(id)
  if j['status'] in ACTIVE:j['cancel']=True;j['status']='cancelling'
  return snapshot(j)
@router.get('/jobs/{id}/artifact/{name}')
def artifact(id:str,name:str,request:Request):
 local(request)
 allowed=ARTIFACTS
 if name not in allowed:raise HTTPException(404,'Artifact unavailable')
 with LOCK:
  j=job(id); p=j['dir']/name
  if j['status'] in ACTIVE or (j['status']!='completed' and name in ('result.json','md-observables.csv','trajectory.xyz')) or not p.is_file() or p.is_symlink():raise HTTPException(404,'Artifact unavailable')
  return FileResponse(p,filename=name,media_type='application/octet-stream')
