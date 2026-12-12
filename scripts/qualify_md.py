"""Local MD smoke/reference qualification. Missing engines are NOT passes.
Run from package root with the intended Python environment and LAMMPS executable.
"""
import json,tempfile,time
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # run from anywhere: python scripts/<name>.py
import numpy as np
from fastapi.testclient import TestClient
from server import app
from simulation import gateway
from simulation.core import availability
H={'X-Mativeo-Local':'1'}
report={'scope':'100-step NVE, 1 fs, 80 K, same explicit Ar LJ model and seed; not general MD validation','cases':[]}
out=ROOT/'docs'/'validation'/'md-local-qualification.json'
with tempfile.TemporaryDirectory() as t:
 gateway.RUNS=Path(t);gateway.JOBS.clear();client=TestClient(app)
 def run(engine,model):
  res=client.post('/api/simulation/jobs',headers=H,json={'engine':engine,'task':'dynamics','model':model,'steps':100,'stride':10,'dt':1,'temperature':80,'ensemble':'NVE','seed':42})
  if res.status_code!=202:raise RuntimeError(res.text)
  job=res.json()['id'];deadline=time.monotonic()+620
  while time.monotonic()<deadline:
   j=client.get('/api/simulation/jobs/'+job,headers=H).json()
   if j['status'] not in gateway.ACTIVE:
    if j['status']!='completed':raise RuntimeError(j.get('error',j['status']))
    return j['result']
   time.sleep(.3)
  client.post('/api/simulation/jobs/'+job+'/cancel',headers=H,json={});raise RuntimeError('Qualification job timed out')
 for model in ['cluster','bulk','surface']:
  ref=run('numpy-md',model)
  report['cases'].append({'engine':'numpy-md','model':model,'status':'PASS' if ref['max_energy_change_eV_per_mobile_atom']<1e-5 else 'FAIL','max_energy_change_eV_per_mobile_atom':ref['max_energy_change_eV_per_mobile_atom']})
  for engine in ['lammps','openmm']:
   rec={'engine':engine,'model':model};report['cases'].append(rec)
   try:
    av=availability(engine)
    if not av['available']:rec.update(status='UNAVAILABLE',reason=av['missing']);continue
    r=run(engine,model);a=np.array([f['unwrapped_A'] for f in ref['frames']]);b=np.array([f['unwrapped_A'] for f in r['frames']]);err=float(np.max(np.abs(a-b)));ee=max(abs(f['potential_eV']-g['potential_eV']) for f,g in zip(ref['frames'],r['frames']));rec.update(max_position_error_A=err,max_potential_error_eV=ee,max_energy_change_eV_per_mobile_atom=r['max_energy_change_eV_per_mobile_atom'],engine_version=r['engine_version']);rec['status']='PASS' if err<2e-5 and ee<2e-5 and r['max_energy_change_eV_per_mobile_atom']<1e-5 else 'FAIL'
   except Exception as e:rec.update(status='FAIL',reason=str(e))
report['bounded_nve_reference_acceptance']='PASS' if all(r['status']=='PASS' for r in report['cases']) else 'NOT QUALIFIED'
out.write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report,indent=2));sys.exit(0 if report['bounded_nve_reference_acceptance']=='PASS' else 2)
