"""Operator-run qualification harness. Never equates dependency detection with validation."""
import time,json,math
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # run from anywhere: python scripts/<name>.py
from fastapi.testclient import TestClient
from server import app
from simulation.core import ENGINES
from simulation import gateway
H={'X-Mativeo-Local':'1'};c=TestClient(app)
H2={'atoms':[{'s':'H','p':[0,0,0]},{'s':'H','p':[.74,0,0]}]}
AR={'atoms':[{'s':'Ar','p':[0,0,0]},{'s':'Ar','p':[3.816,0,0]}]}
CU={'B':[[3.6,0,0],[0,3.6,0],[0,0,3.6]],'sites':[{'s':'Cu','f':p} for p in [[0,0,0],[0,.5,.5],[.5,0,.5],[.5,.5,0]]]}
SI={'B':[[0,2.715,2.715],[2.715,0,2.715],[2.715,2.715,0]],'sites':[{'s':'Si','f':p} for p in [[0,0,0],[.25,.25,.25]]]}
rows=[]
def save(): (ROOT/'docs'/'validation'/'qualification-local.json').write_text(json.dumps({'full_scientific_acceptance':'NOT QUALIFIED','engines':rows},indent=2,allow_nan=False))
for a in c.get('/api/simulation/engines',headers=H).json()['engines']:
 k=a['id'];
 if k in ('numpy-md','mace-md','chgnet-md'):continue # MD-specific qualification harness
 r={'engine':k,'availability':a['available'],'status':'NOT RUN'};rows.append(r)
 if not a['available']:r.update(status='UNAVAILABLE',reason=a['missing']);print(k,r['status'],flush=True);save();continue
 p={'engine':k,'task':a['tasks'][0],'smiles':'CCO','forcefield':'MMFF94','structure':AR if k in ('openmm','lammps') else H2 if a['domain']=='chemistry' else SI if k in ('qe','vasp','chgnet','mace') else CU,'ack_nonmagnetic':True,'threads':1}
 response=c.post('/api/simulation/jobs',headers=H,json=p)
 if response.status_code!=202:r.update(status='FAILED',reason=response.text);save();continue
 id=response.json()['id'];r['job_id']=id
 while True:
  j=c.get('/api/simulation/jobs/'+id,headers=H).json()
  if j['status'] not in gateway.ACTIVE:break
  time.sleep(.5)
 if j['status']!='completed':r.update(status='FAILED',reason=j.get('error',j['status']))
 else:
  v=j['result'];r['result_sha256']=j['result_sha256'];r['energy']=v.get('energy');r['unit']=v.get('energy_unit');r['status']='SMOKE PASS — independent reference pending'
  if k in ('openmm','lammps'):
   reference=4*.0103*((3.4/3.816)**12-(3.4/3.816)**6);r['reference']=reference;r['absolute_error']=abs(v['energy']-reference);r['status']='ANALYTICAL CASE PASS' if r['absolute_error']<1e-6 else 'FAILED'
  if k=='pyscf':
   reference=-1.1167593074;r['reference']=reference;r['absolute_error']=abs(v['energy']-reference);r['status']='H2 HF/STO-3G REFERENCE CASE PASS' if r['absolute_error']<1e-6 else 'FAILED'
  if k=='pymatgen':r['status']='FCC GEOMETRY CASE PASS' if v['space_group_number']==225 and len(v['primitive']['sites'])==1 else 'FAILED'
  if k=='rdkit':r['status']='CONFORMER CASE PASS' if v['converged'] and len(v['atoms'])==9 and v['energy']<=v['initial_energy'] else 'FAILED'
 print(k,r['status'],flush=True);save()
print('Full acceptance: NOT QUALIFIED. See docs/validation/qualification-local.json.');sys.exit(2)
