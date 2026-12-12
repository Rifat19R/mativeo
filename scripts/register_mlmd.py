"""Register trusted LOCAL checkpoints. Does not load or download model files."""
import argparse,json,os
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # run from anywhere: python scripts/<name>.py
from simulation.core import sha
from simulation.mlmd import profiles
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--config',default='engine-config.json');p.add_argument('--id',required=True);p.add_argument('--engine',choices=['mace-md','chgnet-md'],required=True);p.add_argument('--family',required=True);p.add_argument('--domain',choices=['molecule','periodic'],required=True);p.add_argument('--elements',nargs='+',required=True);p.add_argument('--checkpoint',nargs='+',required=True);p.add_argument('--training-reference',default='');p.add_argument('--head');p.add_argument('--dtype',choices=['float32','float64']);p.add_argument('--trusted-and-licensed',action='store_true');p.add_argument('--independent-same-target',action='store_true');p.add_argument('--allow-cuda',action='store_true');a=p.parse_args()
f=Path(a.config).expanduser().resolve();cfg=json.loads(f.read_text()) if f.is_file() else {};members=[]
for name in a.checkpoint:
 x=Path(name).expanduser().resolve()
 if not x.is_file():p.error(f'Checkpoint does not exist: {x}')
 members.append({'path':str(x),'sha256':sha(x)})
reg=cfg.setdefault('mlmd_profiles',{})
if a.id in reg:p.error('Profile already exists; choose a new ID or edit operator config deliberately')
reg[a.id]={'engine':a.engine,'family':a.family,'domain':a.domain,'elements':a.elements,'members':members,'training_reference':a.training_reference,'head':a.head,'dtype':a.dtype or ('float32' if a.engine=='chgnet-md' else 'float64'),'trusted_and_licensed':a.trusted_and_licensed,'independent_same_target':a.independent_same_target}
if a.allow_cuda:cfg['mlmd_allow_cuda']=True
try:profiles(cfg,a.engine)
except (TypeError,ValueError) as e:p.error(str(e))
f.parent.mkdir(parents=True,exist_ok=True);tmp=f.with_suffix('.tmp');tmp.write_text(json.dumps(cfg,indent=2,allow_nan=False));os.replace(tmp,f);print(f'Registered {a.id} in {f}. Checkpoint hashes recorded; no numerical qualification performed.')
