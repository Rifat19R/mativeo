"""Bounded input contract and operator-controlled engine configuration."""
import os, re, json, math, shutil, importlib.util, hashlib
from pathlib import Path
import numpy as np
SYMBOLS='H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og'.split()
HA=27.211386245988; RY=HA/2
# Scope is deliberately small; no engine's installation implies scientific qualification.
ENGINES={
 'rdkit':('RDKit','chemistry',['conformer','optimize_geometry','scan','dynamics'],'rdkit',None,'SMILES conformer or explicit-topology geometry optimization / rigid distance scan (MMFF94 or UFF)'),
 'pyscf':('PySCF','chemistry',['energy','optimize'],'pyscf',None,'Molecular HF/PBE/B3LYP; orbitals and gradients; optional geomeTRIC'),
 'xtb':('xTB','chemistry',['energy'],'', 'xtb','GFN2-xTB molecular single point'),
 'orca':('ORCA','chemistry',['energy'],'','orca','Molecular HF/PBE/B3LYP single point; operator installation and license'),
 'openmm':('OpenMM','chemistry',['lj','md','dynamics'],'openmm',None,'Explicit nonperiodic neutral argon Lennard–Jones model only'),
 'ase':('ASE / EMT','materials',['energy','optimize'],'ase',None,'EMT energy and forces for supported elemental metals'),
 'pymatgen':('pymatgen','materials',['symmetry'],'pymatgen',None,'Ordered-cell symmetry and standard cells; not an energy solver'),
 'qe':('Quantum ESPRESSO','materials',['energy'],'','pw.x','Nonmagnetic PBE periodic SCF; explicit UPF mapping and cutoffs'),
 'chgnet':('CHGNet','materials',['energy'],'chgnet',None,'Pretrained CHGNet energy and forces, per-atom energy converted to total'),
 'mace':('MACE','materials',['energy'],'mace',None,'Trusted local MACE checkpoint, CPU energy and forces'),
 'lammps':('LAMMPS','materials',['lj','dynamics'],'','lmp','Explicit isolated neutral argon Lennard–Jones single point'),
 'numpy-md':('NumPy reference MD','chemistry',['dynamics'],'numpy',None,'Explicit classical Lennard–Jones reference integration'),
 'mace-md':('MACE MLMD','chemistry',['dynamics'],'mace',None,'Local MACE checkpoint profile; molecular or periodic MD'),
 'chgnet-md':('CHGNet MLMD','materials',['dynamics'],'chgnet',None,'Local CHGNet crystal checkpoint profile; periodic MD only'),
 'vasp':('VASP','materials',['energy'],'pymatgen','vasp_std','Nonmagnetic PBE periodic single point; licensed local executable and POTCARs')}

def config():
 p=os.getenv('MATIVEO_ENGINE_CONFIG')
 if not p: return {}
 path=Path(p).expanduser().resolve();d=json.loads(path.read_text());
 if not isinstance(d,dict): raise ValueError('Engine config must be an object')
 for key in ('qe_pseudos','vasp_potcars'):
  if key in d:
   if not isinstance(d[key],dict):raise ValueError('Invalid '+key+' mapping')
   d[key]={k:str((path.parent/Path(v).expanduser()).resolve()) for k,v in d[key].items()}
 if d.get('mace_model'):d['mace_model']=str((path.parent/Path(d['mace_model']).expanduser()).resolve())
 if isinstance(d.get('mlmd_profiles'),dict):
  for r in d['mlmd_profiles'].values():
   if isinstance(r,dict) and isinstance(r.get('members'),list):
    for m in r['members']:
     if isinstance(m,dict) and isinstance(m.get('path'),str):m['path']=str((path.parent/Path(m['path']).expanduser()).resolve())
 if 'executables' in d:
  if not isinstance(d['executables'],dict):raise ValueError('Invalid executables mapping')
  d['executables']={k:str((path.parent/Path(v).expanduser()).resolve()) if isinstance(v,str) and ('/' in v or '\\' in v) else v for k,v in d['executables'].items()}
 return d

def executable(key,cfg):
 default=ENGINES[key][4]; x=cfg.get('executables',{}).get(key,default)
 return shutil.which(x) if isinstance(x,str) and x else None

def has(name):
 try: return bool(importlib.util.find_spec(name))
 except (ImportError,ValueError): return False

def availability(key,cfg=None):
 if cfg is None: cfg=config()
 name,domain,tasks,module,cmd,note=ENGINES[key]; missing=[]
 if module and not has(module): missing.append('Install '+module)
 if cmd and not executable(key,cfg): missing.append('Configure executable '+cmd)
 if key=='qe' and not (has('rdkit') or has('ase')): missing.append('Install RDKit or ASE for element masses')
 if key=='qe' and not cfg.get('qe_pseudos'): missing.append('Configure element → PBE UPF paths')
 if key=='vasp' and not cfg.get('vasp_potcars'): missing.append('Configure licensed element → PBE POTCAR paths')
 if key=='mace':
  if not has('ase'): missing.append('Install ASE')
  if not cfg.get('mace_model') or not Path(cfg['mace_model']).expanduser().is_file(): missing.append('Configure trusted local model checkpoint')
 if key=='chgnet' and not has('pymatgen'): missing.append('Install pymatgen')
 extra={}
 if key in ('mace-md','chgnet-md'):
  from .mlmd import public_profiles
  if not has('ase'):missing.append('Install ASE')
  if not has('torch'):missing.append('Install PyTorch')
  if key=='chgnet-md' and not has('pymatgen'):missing.append('Install pymatgen')
  try:extra['profiles']=public_profiles(cfg,key)
  except (ValueError,TypeError) as e:extra['profiles']=[];missing.append(str(e))
  if not any(r['ready'] for r in extra['profiles']):missing.append('Register trusted local checkpoint profile in MATIVEO_ENGINE_CONFIG')
 return dict(id=key,name=name,domain=domain,tasks=tasks,scope=note,available=not missing,missing=missing,qualification='Installation detected only; numerical qualification requires actual run.',**extra)

def number(x,lo,hi,label):
 if type(x) not in (int,float) or not math.isfinite(x) or not lo<=x<=hi: raise ValueError('Invalid '+label)
 return float(x)
def integer(x,lo,hi,label):
 if type(x)!=int or not lo<=x<=hi: raise ValueError('Invalid '+label)
 return x

def structure(s,periodic):
 if not isinstance(s,dict): raise ValueError('Supply a structure')
 if periodic:
  B=np.array(s.get('B'),float); sites=s.get('sites')
  if B.shape!=(3,3) or not np.isfinite(B).all() or np.max(np.abs(B))>150 or np.linalg.det(B)<=1e-5 or np.linalg.cond(B)>100: raise ValueError('Require right-handed, nonsingular cell with bounded vectors')
  if not isinstance(sites,list) or not 1<=len(sites)<=128: raise ValueError('Periodic jobs support 1–128 ordered sites')
  atoms=[]
  for a in sites:
   if not isinstance(a,dict) or a.get('s') not in SYMBOLS or not isinstance(a.get('f'),list) or len(a['f'])!=3: raise ValueError('Invalid fractional site')
   f=[number(v,-100,100,'fractional coordinate')%1 for v in a['f']]; atoms.append({'s':a['s'],'f':f,'p':(np.array(f)@B).tolist()})
  f=np.array([a['f'] for a in atoms]); inv=np.linalg.inv(B)
  # If |d @ B| < r, each fractional component is bounded by r*||B^-1[:,i]||.
  # Reject ill-conditioned/tiny cells before enumerating integer translations.
  bounds=.25*np.linalg.norm(inv,axis=0)
  if max(bounds)>2: raise ValueError('Cell too thin for safe periodic overlap validation')
  import itertools
  for i in range(len(f)):
   for j in range(i,len(f)):
    d=f[j]-f[i]; ranges=[range(math.ceil(-x-b-1e-12),math.floor(-x+b+1e-12)+1) for x,b in zip(d,bounds)]
    for shift in itertools.product(*ranges):
     if i==j and shift==(0,0,0): continue
     if np.linalg.norm((d+shift)@B)<.25: raise ValueError('Overlapping periodic sites or self images')
  return {'B':B.tolist(),'atoms':atoms,'periodic':True}
 atoms=s.get('atoms')
 if not isinstance(atoms,list) or not 1<=len(atoms)<=64: raise ValueError('Molecular jobs support 1–64 atoms')
 out=[]
 for a in atoms:
  if not isinstance(a,dict) or a.get('s') not in SYMBOLS or not isinstance(a.get('p'),list) or len(a['p'])!=3: raise ValueError('Invalid Cartesian site')
  out.append({'s':a['s'],'p':[number(v,-150,150,'Cartesian coordinate') for v in a['p']]})
 p=np.array([a['p'] for a in out]); d=np.linalg.norm(p[:,None,:]-p[None,:,:],axis=-1); np.fill_diagonal(d,np.inf)
 if d.min()<.25: raise ValueError('Overlapping atoms')
 return {'atoms':out,'periodic':False}

def validate(p):
 if not isinstance(p,dict): raise ValueError('Expected object')
 key=p.get('engine'); task=p.get('task');
 if not isinstance(key,str) or key not in ENGINES or not isinstance(task,str) or task not in ENGINES[key][2]: raise ValueError('Unknown engine/task')
 q={'engine':key,'task':task,'threads':integer(p.get('threads',1),1,4,'threads')}
 if key in ('mace-md','chgnet-md'):
  from .mlmd import validate_mlmd
  return validate_mlmd(p,q)
 if task=='dynamics':
  from .dynamics import validate_md
  return validate_md(p,q)
 if key=='rdkit':
  q['forcefield']=p.get('forcefield','MMFF94')
  if q['forcefield'] not in ('MMFF94','UFF'): raise ValueError('Select MMFF94 or UFF')
  if task=='conformer':
   sm=p.get('smiles')
   if not isinstance(sm,str) or not 1<=len(sm)<=240 or any(ord(c)<32 for c in sm): raise ValueError('Enter a bounded SMILES string')
   q['smiles']=sm;return q
  raw=p.get('structure');q['structure']=structure(raw,False);n=len(q['structure']['atoms']);top=raw.get('topology')
  if not isinstance(top,dict) or not isinstance(top.get('charges'),list) or len(top['charges'])!=n or not isinstance(top.get('bonds'),list): raise ValueError('Explicit chemical topology required; XYZ alone is not a bond-order model')
  charges=[integer(x,-4,4,'formal charge') for x in top['charges']]; bonds=[];seen=set()
  for b in top['bonds']:
   if not isinstance(b,list) or len(b)!=3:raise ValueError('Invalid chemical bond')
   i,j=integer(b[0],0,n-1,'bond index'),integer(b[1],0,n-1,'bond index');t=b[2];pair=tuple(sorted((i,j)))
   if i==j or pair in seen or t not in ('SINGLE','DOUBLE','TRIPLE','AROMATIC'):raise ValueError('Invalid or duplicate bond')
   seen.add(pair);bonds.append([i,j,t])
  q['topology']={'charges':charges,'bonds':bonds}
  if task=='scan':
   i=integer(p.get('atom_a'),0,n-1,'atom A');j=integer(p.get('atom_b'),0,n-1,'atom B')
   if i==j:raise ValueError('Choose distinct scan atoms')
   lo=number(p.get('scan_start'),.3,10,'scan start Å');hi=number(p.get('scan_end'),.3,10,'scan end Å')
   if hi<=lo:raise ValueError('Scan end must exceed start')
   q.update(atom_a=i,atom_b=j,scan_start=lo,scan_end=hi,scan_points=integer(p.get('scan_points',11),3,51,'scan points'))
  return q
 q['structure']=structure(p.get('structure'),ENGINES[key][1]=='materials' and key!='lammps')
 if key in ('pyscf','orca','xtb'):
  c=integer(p.get('charge',0),-8,8,'charge'); m=integer(p.get('multiplicity',1),1,9,'multiplicity'); n=sum(SYMBOLS.index(a['s'])+1 for a in q['structure']['atoms'])-c
  if n<1 or m>n+1 or (n-m+1)%2: raise ValueError('Electron count and multiplicity inconsistent')
  if n>150: raise ValueError('Molecular electronic jobs limited to 150 electrons')
  q.update(charge=c,multiplicity=m)
 if key in ('pyscf','orca'):
  method=p.get('method','HF'); basis=p.get('basis','STO-3G')
  if method not in ('HF','PBE','B3LYP') or basis not in ('STO-3G','def2-SVP','def2-TZVP'): raise ValueError('Unsupported method/basis')
  q.update(method=method,basis=basis)
 if key in ('qe','vasp'):
  if p.get('ack_nonmagnetic') is not True: raise ValueError('Confirm nonmagnetic PBE model and pseudopotential compatibility')
  k=p.get('kpoints',[2,2,2]);
  if not isinstance(k,list) or len(k)!=3: raise ValueError('Require three k-point counts')
  q['kpoints']=[integer(v,1,8,'k-point count') for v in k];q['cutoff']=number(p.get('cutoff',40 if key=='qe' else 400),10 if key=='qe' else 100,120 if key=='qe' else 800,'cutoff');q['rho_cutoff']=number(p.get('rho_cutoff',4*q['cutoff']),q['cutoff'],1200,'density cutoff') if key=='qe' else None
 if key in ('lammps','openmm'):
  if any(a['s']!='Ar' for a in q['structure']['atoms']) or len(q['structure']['atoms'])<2: raise ValueError('This explicit LJ model requires at least two neutral Ar atoms')
  q.update(epsilon=number(p.get('epsilon',.0103),.0001,.1,'epsilon eV'),sigma=number(p.get('sigma',3.4),2,5,'sigma Å'))
  if task=='md': q.update(steps=integer(p.get('steps',100),1,1000,'MD steps'),temperature=number(p.get('temperature',80),1,300,'temperature K'))
 return q

def sha(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
