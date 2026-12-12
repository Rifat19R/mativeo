"""One calculation per process. Successful result emitted only after finite serialization."""
import json,sys,traceback,os,platform
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulation.core import validate,availability,config
from simulation.adapters import ADAPTERS
if __name__=='__main__':
 try:
  # Input already normalized by gateway; raw original revalidated here.
  q=validate(json.loads(Path('request.json').read_text())); a=availability(q['engine'])
  if not a['available']: raise RuntimeError('; '.join(a['missing']))
  if q['engine'] in ('mace-md','chgnet-md'):
   if q!=json.loads(Path('normalized.json').read_text()):raise RuntimeError('MLMD configuration changed since submission')
   from simulation.mlmd import run_mlmd
   r=run_mlmd(q)
  elif q['task']=='dynamics':
   from simulation.dynamics import run_md
   r=run_md(q)
  else:r=ADAPTERS[q['engine']](q)
  r.update(engine=q['engine'],task=q['task'],python=platform.python_version(),platform=platform.platform(),scientific_qualification='Not independently reference-qualified; inspect raw output and method assumptions.')
  Path('result.tmp').write_text(json.dumps(r,indent=2,allow_nan=False));os.replace('result.tmp','result.json')
 except Exception as e:
  traceback.print_exc();Path('error.json').write_text(json.dumps({'error':str(e)[:500]}));sys.exit(1)
