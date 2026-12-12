"""Adapters run in isolated local job directories. No shell/user command execution."""
import os, sys, json, re, math, subprocess, shutil, importlib.metadata as md
from pathlib import Path
import numpy as np
from .core import HA, RY, config, executable, sha, ENGINES

def version(pkg):
 try: return md.version(pkg)
 except md.PackageNotFoundError: return 'unknown'
def xyz(atoms): return str(len(atoms))+'\nMATIVEO input / angstrom\n'+'\n'.join(a['s']+' '+' '.join(f'{x:.12f}' for x in a['p']) for a in atoms)+'\n'
def atom_list(symbols,positions): return [{'s':s,'p':[float(x) for x in p]} for s,p in zip(symbols,positions)]
def result(energy,unit,method,**kw):
 if not math.isfinite(float(energy)): raise RuntimeError('Nonfinite energy')
 return {'energy':float(energy),'energy_unit':unit,'method':method,**kw}
def run_cmd(key,args,filename):
 exe=executable(key,config())
 if not exe: raise RuntimeError('Executable missing')
 with open(filename,'w') as f: p=subprocess.run([exe,*args],stdout=f,stderr=subprocess.STDOUT,check=False)
 if p.returncode: raise RuntimeError(f'{key} exited with code {p.returncode}; see raw log')
 return Path(filename).read_text(errors='replace')
def last(pattern,text):
 m=re.findall(pattern,text,re.I|re.M)
 if not m: raise RuntimeError('Expected energy record not found')
 return float(m[-1].replace('D','E').replace('d','e'))
F=r'([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[EeDd][-+]?\d+)?)'
def rdkit(q):
 from rdkit import Chem,rdBase
 from rdkit.Chem import AllChem
 if q['task']=='conformer':
  m=Chem.MolFromSmiles(q['smiles'])
  if m is None or len(Chem.GetMolFrags(m))!=1: raise ValueError('Use a valid single connected molecule')
  if m.GetNumAtoms()>48: raise ValueError('SMILES too large')
  m=Chem.AddHs(m)
  if m.GetNumAtoms()>128: raise ValueError('Hydrogenated structure too large')
  p=AllChem.ETKDGv3();p.randomSeed=42;p.numThreads=1
  if AllChem.EmbedMolecule(m,p)!=0: raise RuntimeError('Conformer embedding failed')
 else:
  atoms=q['structure']['atoms'];rw=Chem.RWMol()
  for a,charge in zip(atoms,q['topology']['charges']):
   atom=Chem.Atom(a['s']);atom.SetFormalCharge(charge);atom.SetNoImplicit(True);rw.AddAtom(atom)
  for i,j,t in q['topology']['bonds']:rw.AddBond(i,j,getattr(Chem.BondType,t))
  m=rw.GetMol();Chem.SanitizeMol(m)
  if len(Chem.GetMolFrags(m))!=1:raise ValueError('Require one connected molecule')
  if any(a.GetNumRadicalElectrons() for a in m.GetAtoms()):raise ValueError('Explicit-topology force field does not support radical states')
  conf=Chem.Conformer(len(atoms));conf.Set3D(True)
  for i,a in enumerate(atoms):conf.SetAtomPosition(i,a['p'])
  m.AddConformer(conf)
 if q['forcefield']=='MMFF94':
  props=AllChem.MMFFGetMoleculeProperties(m,mmffVariant='MMFF94')
  if props is None: raise ValueError('MMFF94 parameters unavailable; explicitly select UFF if suitable')
  ff=AllChem.MMFFGetMoleculeForceField(m,props)
 else:
  if not AllChem.UFFHasAllMoleculeParams(m): raise ValueError('UFF parameters unavailable')
  ff=AllChem.UFFGetMoleculeForceField(m)
 if ff is None: raise RuntimeError('Force field unavailable')
 before=ff.CalcEnergy();initial_atoms=atom_list([a.GetSymbol() for a in m.GetAtoms()],m.GetConformer().GetPositions())
 if q['task']=='scan':
  i,j=q['atom_a'],q['atom_b'];conf=m.GetConformer();pos=np.array(conf.GetPositions());direction=pos[i]-pos[j];direction/=np.linalg.norm(direction);samples=[]
  for d in np.linspace(q['scan_start'],q['scan_end'],q['scan_points']):
   p=pos.copy();p[i]=p[j]+direction*d
   if min(np.linalg.norm(p[i]-p[k]) for k in range(len(p)) if k!=i)<.25:raise ValueError('Scan point overlaps atoms; change scan interval')
   e=float(ff.CalcEnergy(p.ravel().tolist()))
   if not math.isfinite(e):raise RuntimeError('Nonfinite scan energy')
   samples.append({'distance_A':float(d),'energy_kcal_mol':e})
  return result(before,'kcal/mol',q['forcefield'],scan=samples,scan_atom_indices=[i,j],engine_version=rdBase.rdkitVersion,meaning='Rigid single-atom distance scan; other coordinates fixed. Force-field energy, not relaxed PES or DFT.')
 status=ff.Minimize(maxIts=1000); after=ff.CalcEnergy()
 if status!=0: raise RuntimeError('Force-field minimization did not converge')
 if after>before+1e-7: raise RuntimeError('Minimization increased energy')
 atoms=atom_list([a.GetSymbol() for a in m.GetAtoms()],m.GetConformer().GetPositions());Path('geometry.xyz').write_text(xyz(atoms));Path('geometry.mol').write_text(Chem.MolToMolBlock(m))
 return result(after,'kcal/mol',q['forcefield'],initial_energy=before,initial_atoms=initial_atoms,atoms=atoms,bonds=[[b.GetBeginAtomIdx(),b.GetEndAtomIdx()] for b in m.GetBonds()],topology={'charges':[a.GetFormalCharge() for a in m.GetAtoms()],'bonds':[[b.GetBeginAtomIdx(),b.GetEndAtomIdx(),str(b.GetBondType())] for b in m.GetBonds()]},engine_version=rdBase.rdkitVersion,converged=True,meaning='Force-field potential energy; not DFT or formation energy.')
def pyscf(q):
 import pyscf
 from pyscf import gto,scf,dft,lib
 lib.num_threads(q['threads']); s=q['structure']['atoms'];mol=gto.M(atom=[(a['s'],a['p']) for a in s],unit='Angstrom',basis=q['basis'],charge=q['charge'],spin=q['multiplicity']-1,verbose=4,max_memory=1500)
 def mf_for(m):
  obj=(scf.UHF(m) if m.spin else scf.RHF(m)) if q['method']=='HF' else (dft.UKS(m) if m.spin else dft.RKS(m))
  if q['method']!='HF': obj.xc=q['method'];obj.grids.level=3
  obj.conv_tol=1e-9;obj.max_cycle=100;return obj
 mf=mf_for(mol);mf.kernel()
 if not mf.converged: raise RuntimeError('SCF not converged')
 if q['task']=='optimize':
  from pyscf.geomopt.geometric_solver import kernel
  converged,mol=kernel(mf,maxsteps=60)
  if not converged: raise RuntimeError('Geometry optimization not converged')
  mf=mf_for(mol);mf.kernel()
  if not mf.converged: raise RuntimeError('Final SCF not converged')
 grad=np.asarray(mf.nuc_grad_method().kernel()); energies=np.asarray(mf.mo_energy);occ=np.asarray(mf.mo_occ); coords=atom_list([a['s'] for a in s],mol.atom_coords(unit='Angstrom'));Path('geometry.xyz').write_text(xyz(coords))
 return result(mf.e_tot,'Hartree',q['method']+'/'+q['basis'],energy_eV=mf.e_tot*HA,atoms=coords,forces_eV_A=(-grad*HA/.529177210903).tolist(),orbital_energies_eV=(energies*HA).tolist(),occupations=occ.tolist(),engine_version=pyscf.__version__,converged=True,meaning='Molecular electronic + nuclear total energy; basis and spin dependent.')
def xtb(q):
 Path('geometry.xyz').write_text(xyz(q['structure']['atoms']));t=run_cmd('xtb',['geometry.xyz','--gfn','2','--sp','--chrg',str(q['charge']),'--uhf',str(q['multiplicity']-1),'--parallel',str(q['threads'])],'xtb.out')
 if not re.search(r'normal termination of xtb',t,re.I) or re.search(r'SCC.*(?:not converged|failed)|abnormal termination',t,re.I) or not re.search(r'SCC converged|convergence criteria satisfied',t,re.I): raise RuntimeError('xTB convergence/termination not verified')
 e=last(r'TOTAL ENERGY\s+'+F,t);return result(e,'Hartree','GFN2-xTB',energy_eV=e*HA,meaning='Semiempirical total energy; not DFT.',converged=True)
def orca(q):
 s=q['structure']['atoms'];method={'HF':'HF','PBE':'PBE','B3LYP':'B3LYP'}[q['method']];basis={'STO-3G':'STO-3G','def2-SVP':'def2-SVP','def2-TZVP':'def2-TZVP'}[q['basis']]
 Path('orca.inp').write_text(f'! {method} {basis} TightSCF\n%pal nprocs {q["threads"]} end\n%maxcore 500\n* xyz {q["charge"]} {q["multiplicity"]}\n'+xyz(s).split('\n',2)[2]+'*\n');t=run_cmd('orca',['orca.inp'],'orca.out')
 if 'ORCA TERMINATED NORMALLY' not in t or 'SCF CONVERGED' not in t or re.search(r'SCF NOT CONVERGED',t,re.I): raise RuntimeError('ORCA convergence/termination not verified')
 e=last(r'FINAL SINGLE POINT ENERGY\s+'+F,t);return result(e,'Hartree',method+'/'+basis,energy_eV=e*HA,converged=True,meaning='Molecular total energy.')
def ase_atoms(s):
 from ase import Atoms
 return Atoms([a['s'] for a in s['atoms']],positions=[a['p'] for a in s['atoms']],cell=s.get('B'),pbc=s['periodic'])
def periodic_atoms(q): return ase_atoms(q['structure'])
def ase_emt(q):
 from ase.calculators.emt import EMT
 a=periodic_atoms(q)
 if not set(a.get_chemical_symbols())<=set('Al Cu Ag Au Ni Pd Pt'.split()): raise ValueError('EMT scope limited to Al Cu Ag Au Ni Pd Pt')
 a.calc=EMT()
 if q['task']=='optimize':
  from ase.optimize import BFGS
  if not BFGS(a,logfile='optimization.log',trajectory='optimization.traj').run(fmax=.03,steps=100): raise RuntimeError('EMT relaxation did not converge')
 return result(a.get_potential_energy(),'eV','ASE EMT',forces_eV_A=a.get_forces().tolist(),atoms=atom_list(a.get_chemical_symbols(),a.positions),cell_A=a.cell.array.tolist(),periodic=True,engine_version=version('ase'),meaning='Empirical effective-medium potential, not DFT.',converged=True)
def pmg_structure(s):
 from pymatgen.core import Structure
 return Structure(s['B'],[a['s'] for a in s['atoms']],[a['f'] for a in s['atoms']])
def pmg(q):
 from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
 s=pmg_structure(q['structure']);a=SpacegroupAnalyzer(s,symprec=.01,angle_tolerance=5)
 def norm(x): return {'B':x.lattice.matrix.tolist(),'sites':[{'s':v.specie.symbol,'f':v.frac_coords.tolist()} for v in x]}
 return {'method':'pymatgen symmetry, symprec=0.01 Å, angle tolerance=5°','space_group':a.get_space_group_symbol(),'space_group_number':a.get_space_group_number(),'primitive':norm(a.get_primitive_standard_structure()),'conventional':norm(a.get_conventional_standard_structure()),'engine_version':version('pymatgen'),'meaning':'Geometry analysis only; no total energy.'}
def chgnet(q):
 from chgnet.model.model import CHGNet
 m=CHGNet.load(use_device='cpu');s=pmg_structure(q['structure']);p=m.predict_structure(s,task='ef')
 e=float(p['e']);return result(e*len(s),'eV','CHGNet pretrained',energy_per_atom_eV=e,forces_eV_A=np.asarray(p['f']).tolist(),engine_version=version('chgnet'),model_version=str(getattr(m,'version','default checkpoint')),meaning='Model prediction; not converged DFT or independently qualified for this structure.')
def mace(q):
 from mace.calculators import MACECalculator
 path=Path(config()['mace_model']).expanduser().resolve();a=periodic_atoms(q);a.calc=MACECalculator(model_paths=str(path),device='cpu',default_dtype='float64')
 return result(a.get_potential_energy(),'eV','MACE local checkpoint',forces_eV_A=a.get_forces().tolist(),model_sha256=sha(path),engine_version=version('mace-torch'),meaning='Model prediction; domain and accuracy require independent validation.')
def configured_files(key,syms):
 mapping=config().get(key,{})
 out={}
 for s in syms:
  p=Path(mapping.get(s,'')).expanduser().resolve()
  if not p.is_file(): raise ValueError('Missing operator pseudopotential for '+s)
  out[s]=p
 return out
def qe(q):
 s=q['structure'];syms=list(dict.fromkeys(a['s'] for a in s['atoms']));files=configured_files('qe_pseudos',syms);Path('pseudo').mkdir();pseudo={}
 for sym,p in files.items():
  local=Path('pseudo')/(sym+'.UPF');shutil.copyfile(p,local);pseudo[sym]=sha(p)
 k=q['kpoints'];B=s['B'];a=s['atoms'];from_mass={sym:float(SYMBOL_MASS(sym)) for sym in syms}
 t=f"&CONTROL\n calculation='scf', prefix='mativeo', pseudo_dir='./pseudo', outdir='./scratch', tprnfor=.true.\n/\n&SYSTEM\n ibrav=0, nat={len(a)}, ntyp={len(syms)}, ecutwfc={q['cutoff']}, ecutrho={q['rho_cutoff']}, input_dft='PBE', occupations='smearing', smearing='gaussian', degauss=0.01, nspin=1\n/\n&ELECTRONS\n conv_thr=1.0d-8, electron_maxstep=100\n/\nATOMIC_SPECIES\n"+'\n'.join(f'{x} {from_mass[x]} {x}.UPF' for x in syms)+'\nCELL_PARAMETERS angstrom\n'+'\n'.join(' '.join(map(str,v)) for v in B)+'\nATOMIC_POSITIONS crystal\n'+'\n'.join(x['s']+' '+' '.join(map(str,x['f'])) for x in a)+'\nK_POINTS automatic\n'+' '.join(map(str,k))+' 0 0 0\n'
 Path('qe.in').write_text(t);t=run_cmd('qe',['-in','qe.in'],'qe.out')
 if 'JOB DONE.' not in t or 'convergence has been achieved' not in t or 'convergence NOT achieved' in t: raise RuntimeError('QE SCF convergence/termination not verified')
 e=last(r'^\s*!\s*total energy\s*=\s*'+F,t);return result(e,'Ry','QE PBE nonmagnetic, Gaussian smearing 0.01 Ry',energy_eV=e*RY,pseudopotential_sha256=pseudo,converged=True,meaning='Total energy under specified pseudopotential/cutoff; convergence study still required.')
def SYMBOL_MASS(s):
 # PW electronic SCF does not depend on masses; real masses from RDKit or ASE required.
 try:
  from rdkit import Chem
  return Chem.GetPeriodicTable().GetAtomicWeight(s)
 except ImportError:
  from ase.data import atomic_masses,atomic_numbers
  return atomic_masses[atomic_numbers[s]]
def vasp(q):
 from pymatgen.io.vasp.outputs import Vasprun
 s=q['structure'];syms=list(dict.fromkeys(a['s'] for a in s['atoms']));files=configured_files('vasp_potcars',syms); hashes={x:sha(p) for x,p in files.items()}
 with open('POTCAR','wb') as dst:
  for sym in syms:
   with open(files[sym],'rb') as src: shutil.copyfileobj(src,dst)
 Path('POSCAR').write_text('MATIVEO\n1.0\n'+'\n'.join(' '.join(map(str,v)) for v in s['B'])+'\n'+' '.join(syms)+'\n'+' '.join(str(sum(a['s']==x for a in s['atoms'])) for x in syms)+'\nDirect\n'+'\n'.join(' '.join(map(str,a['f'])) for x in syms for a in s['atoms'] if a['s']==x)+'\n')
 Path('INCAR').write_text(f'ENCUT = {q["cutoff"]}\nGGA = PE\nISPIN = 1\nEDIFF = 1E-7\nNELM = 100\nISMEAR = 0\nSIGMA = 0.1\nNSW = 0\nIBRION = -1\nLWAVE = .FALSE.\nLCHARG = .FALSE.\n');Path('KPOINTS').write_text('MATIVEO mesh\n0\nGamma\n'+' '.join(map(str,q['kpoints']))+'\n0 0 0\n')
 t=run_cmd('vasp',[],'vasp.out');v=Vasprun('vasprun.xml',parse_dos=False,parse_eigen=False,parse_potcar_file=False)
 if not v.converged_electronic: raise RuntimeError('VASP electronic convergence not verified')
 return result(v.final_energy,'eV','VASP PBE nonmagnetic, Gaussian smearing',pseudopotential_sha256=hashes,converged=True,meaning='VASP reported final energy; check smearing and convergence before comparison.')
def openmm(q):
 import openmm as mm
 from openmm import unit as u
 a=q['structure']['atoms'];sys=mm.System();force=mm.CustomNonbondedForce('4*eps*((sig/r)^12-(sig/r)^6)');force.addGlobalParameter('eps',q['epsilon']*96.4853321233);force.addGlobalParameter('sig',q['sigma']*.1);force.setNonbondedMethod(mm.CustomNonbondedForce.NoCutoff)
 for _ in a: sys.addParticle(39.948);force.addParticle([])
 sys.addForce(force);integ=mm.LangevinMiddleIntegrator(q.get('temperature',80),1,.001);integ.setRandomNumberSeed(42);ctx=mm.Context(sys,integ,mm.Platform.getPlatformByName('Reference'));ctx.setPositions(np.array([x['p'] for x in a])*.1*u.nanometer)
 def sample():
  state=ctx.getState(getEnergy=True,getPositions=True,getForces=True);return (state.getPotentialEnergy().value_in_unit(u.kilojoule_per_mole)/96.4853321233,state.getPositions(asNumpy=True).value_in_unit(u.angstrom).tolist(),(state.getForces(asNumpy=True).value_in_unit(u.kilojoule_per_mole/u.nanometer)/964.853321233).tolist())
 frames=[]
 if q['task']=='md':
  ctx.setVelocitiesToTemperature(q['temperature'],42);stride=max(1,q['steps']//100);done=0
  while done<q['steps']:
   step=min(stride,q['steps']-done);integ.step(step);done+=step;e,p,f=sample();frames.append({'step':done,'potential_eV':e,'positions_A':p})
 e,p,f=sample();return result(e,'eV','OpenMM explicit Ar Lennard-Jones, no cutoff',atoms=atom_list([x['s'] for x in a],p),forces_eV_A=f,trajectory=frames,engine_version=mm.__version__,meaning='Classical model only; not general molecular force field or DFT.')
def lammps(q):
 a=q['structure']['atoms'];p=np.array([x['p'] for x in a]);span=np.max(p,axis=0)-np.min(p,axis=0);cutoff=float(np.linalg.norm(span)+2);lo=p.min(axis=0)-3;hi=p.max(axis=0)+3
 data='MATIVEO Ar cluster\n\n'+str(len(a))+' atoms\n1 atom types\n\n'+'\n'.join(f'{lo[i]} {hi[i]} {c}lo {c}hi' for i,c in enumerate('xyz'))+'\n\nMasses\n\n1 39.948\n\nAtoms # atomic\n\n'+'\n'.join(f'{i+1} 1 '+' '.join(map(str,x)) for i,x in enumerate(p))+'\n';Path('argon.data').write_text(data)
 Path('lammps.in').write_text(f'units metal\natom_style atomic\nboundary f f f\nread_data argon.data\npair_style lj/cut {cutoff}\npair_coeff 1 1 {q["epsilon"]} {q["sigma"]}\nthermo_style custom step pe\nthermo_modify norm no\nrun 0\nvariable en equal pe\nprint "MATIVEO_ENERGY ${{en}}"\n');t=run_cmd('lammps',['-in','lammps.in'],'lammps.out');e=last(r'^MATIVEO_ENERGY\s+'+F,t);return result(e,'eV','LAMMPS explicit Ar LJ cluster',meaning='Classical model only; not DFT.')
from .dynamics import run_md
ADAPTERS={'numpy-md':run_md,'rdkit':rdkit,'pyscf':pyscf,'xtb':xtb,'orca':orca,'ase':ase_emt,'pymatgen':pmg,'qe':qe,'chgnet':chgnet,'mace':mace,'vasp':vasp,'openmm':openmm,'lammps':lammps}
