"""Operator-run MLIP-only smoke/force consistency check. No DFT or training."""
import argparse,json,os,tempfile
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # run from anywhere: python scripts/<name>.py
import numpy as np
from simulation.core import validate,availability,config
from simulation.mlmd import profiles,load_evaluators,run_mlmd
p=argparse.ArgumentParser(description=__doc__);p.add_argument('request',help='JSON input matching MD gateway request');p.add_argument('--output',default=str(ROOT/'docs'/'validation'/'mlmd-local-qualification.json'));a=p.parse_args();out=Path(a.output).resolve();report={'scientific_accuracy':'NOT QUALIFIED — no independent reference labels','DFT_runs':0};code=2
try:
 q=validate(json.loads(Path(a.request).read_text()));assert q['engine'] in ('mace-md','chgnet-md'), 'MLIP only';r=availability(q['engine']);report['availability']=r
 if not r['available']:raise RuntimeError('; '.join(r['missing']))
 profile=profiles(config(),q['engine'])[q['profile']];ev,_=load_evaluators(q,profile);x=np.array([a['p'] for a in q['structure']['atoms']]);h=.002 if profile['dtype']=='float32' else .0001;errors=[];tolerance=.05 if profile['dtype']=='float32' else .005
 for fn in ev:
  e,f=fn(x);local=[]
  for i,j in [(0,0),(0,1),(len(x)-1,2)]:
   plus=x.copy();minus=x.copy();plus[i,j]+=h;minus[i,j]-=h;numeric=-(fn(plus)[0]-fn(minus)[0])/(2*h);local.append(abs(float(f[i,j])-numeric))
  errors.append(max(local))
 report.update(force_fd_max_errors_eV_A=errors,force_fd_absolute_tolerance_eV_A=tolerance,force_fd_step_A=h)
 if not np.isfinite(errors).all() or max(errors)>tolerance:raise RuntimeError('Finite difference diagnostic failed')
 with tempfile.TemporaryDirectory() as tmp:
  old=os.getcwd();os.chdir(tmp)
  try:result=run_mlmd(q)
  finally:os.chdir(old)
 report.update(frames=len(result['frames']),uq=result['uq'],model_hashes=result['model_hashes'],max_energy_change_eV_per_mobile_atom=result['max_energy_change_eV_per_mobile_atom'],status='MLIP SMOKE AND LIMITED FORCE CONSISTENCY PASS — physical accuracy not qualified');code=0
except Exception as e:report.update(status='NOT PASSED',reason=str(e))
out.write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report,indent=2,allow_nan=False));sys.exit(code)
