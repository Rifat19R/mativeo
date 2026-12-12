"""Bounded classical MD. All quantities eV, Å, fs, amu, K unless stated.
No force-field inference for arbitrary systems. NVE / Langevin; no DFT.
"""
import json, math, re, csv
from pathlib import Path
import numpy as np
from .core import number, integer, validate, executable, config
K=8.617333262145e-5
M=103.64269652680505 # 1 amu (Å/fs)^2 in eV
KCAL=0.04336411530877

def validate_md(p,q):
 key=q['engine']; model=p.get('model','bulk')
 if model not in ('bulk','surface','cluster','molecule'): raise ValueError('Unknown MD model')
 if (key=='rdkit') != (model=='molecule'): raise ValueError('RDKit MD requires explicit molecular topology; LJ engines require an Ar model')
 q.update(model=model,steps=integer(p.get('steps',500),10,5000,'MD steps'),stride=integer(p.get('stride',10),1,500,'sampling stride'),dt=number(p.get('dt',.25 if model=='molecule' else 1),.05,.5 if model=='molecule' else 5,'time step fs'),temperature=number(p.get('temperature',80),1,500,'initial temperature K'),seed=integer(p.get('seed',42),1,899999999,'seed'),ensemble=p.get('ensemble','NVE'))
 if q['steps']%q['stride'] or q['steps']//q['stride']>200: raise ValueError('Steps must be divisible by stride; at most 201 saved frames including step zero')
 if q['ensemble'] not in ('NVE','Langevin'): raise ValueError('Choose NVE or Langevin')
 q['damping']=number(p.get('damping',100),20,10000,'Langevin damping fs')
 if model=='molecule':
  t=validate({**p,'engine':'rdkit','task':'optimize_geometry'});q.update(structure=t['structure'],topology=t['topology'],forcefield=t['forcefield'])
  if len(t['structure']['atoms'])<2:raise ValueError('Molecular MD requires at least two atoms')
 else:
  q.update(epsilon=number(p.get('epsilon',.0103),.001,.05,'epsilon eV'),sigma=number(p.get('sigma',3.4),2,5,'sigma Å'),spacing=number(p.get('spacing',1.18),1.08,1.8,'spacing / sigma'))
 return q

def build_lj(q):
 s=q['sigma']; a=s*q['spacing']; model=q['model']; cutoff=2.5*s
 # Orthorhombic fixed box. For surface, vacuum also periodic in z; detect crossings.
 if model=='bulk':
  p=np.array([[i,j,k] for i in range(5) for j in range(5) for k in range(5)],float)*a+a/2;box=np.array([5*a]*3);fixed=np.zeros(len(p),bool);pbc=True
 elif model=='surface':
  p=np.array([[i*a+a/2,j*a+a/2,6*s+k*a] for k in range(2) for i in range(5) for j in range(5)]+[[2.5*a,2.5*a,6*s+2*a]],float);box=np.array([5*a,5*a,15*s]);fixed=np.arange(len(p))<50;pbc=True
 else:
  p=np.array([[i,j,k] for i in range(2) for j in range(2) for k in range(2)],float)*a+10*s;box=np.array([24*s]*3);fixed=np.zeros(len(p),bool);pbc=False
 return p,box,fixed,pbc,cutoff

def lj_eval(p,box,pbc,eps,sigma,cutoff):
 i,j=np.triu_indices(len(p),1);d=p[i]-p[j]
 if pbc:d-=box*np.rint(d/box)
 r2=np.einsum('ij,ij->i',d,d)
 if np.min(r2)<(.65*sigma)**2:raise RuntimeError('LJ close contact; reduce timestep or temperature / inspect geometry')
 use=r2<cutoff**2;i,j,d,r2=i[use],j[use],d[use],r2[use];sr6=(sigma*sigma/r2)**3;sc6=(sigma/cutoff)**6
 e=np.sum(4*eps*(sr6*sr6-sr6-sc6*sc6+sc6));v=(24*eps*(2*sr6*sr6-sr6)/r2)[:,None]*d;f=np.zeros_like(p);np.add.at(f,i,v);np.add.at(f,j,-v)
 return float(e),f

def molecular(q):
 from rdkit import Chem,rdBase
 from rdkit.Chem import AllChem
 atoms=q['structure']['atoms'];rw=Chem.RWMol()
 for a,c in zip(atoms,q['topology']['charges']):
  at=Chem.Atom(a['s']);at.SetFormalCharge(c);at.SetNoImplicit(True);rw.AddAtom(at)
 for i,j,t in q['topology']['bonds']:rw.AddBond(i,j,getattr(Chem.BondType,t))
 mol=rw.GetMol();Chem.SanitizeMol(mol)
 if len(Chem.GetMolFrags(mol))!=1 or any(a.GetNumRadicalElectrons() for a in mol.GetAtoms()):raise ValueError('One connected nonradical molecule required')
 p=np.array([a['p'] for a in atoms]);conf=Chem.Conformer(len(p))
 for i,v in enumerate(p):conf.SetAtomPosition(i,v.tolist())
 mol.AddConformer(conf)
 # Build with broad nonbonded threshold and explicitly evaluate current coordinates.
 if q['forcefield']=='MMFF94':
  props=AllChem.MMFFGetMoleculeProperties(mol,mmffVariant='MMFF94');ff=AllChem.MMFFGetMoleculeForceField(mol,props,nonBondedThresh=100.0) if props else None
 else:ff=AllChem.UFFGetMoleculeForceField(mol,vdwThresh=100.0) if AllChem.UFFHasAllMoleculeParams(mol) else None
 if ff is None:raise ValueError('Force field unavailable for selected molecule')
 def ef(x):
  i,j=np.triu_indices(len(x),1)
  if np.min(np.linalg.norm(x[i]-x[j],axis=1))<.25:raise RuntimeError('Molecular close contact')
  flat=x.ravel().tolist();return ff.CalcEnergy(flat)*KCAL,-np.array(ff.CalcGrad(flat)).reshape(-1,3)*KCAL
 return p,np.array([a.GetMass() for a in mol.GetAtoms()]),[a['s'] for a in atoms],ef,rdBase.rdkitVersion

def initial_velocity(q,mass,fixed):
 rng=np.random.default_rng(q['seed']);v=rng.normal(size=(len(mass),3))*np.sqrt(K*q['temperature']/(M*mass[:,None]));v[fixed]=0
 # No COM removal: the stated temperature uses all 3N_mobile degrees of freedom.
 v*=np.sqrt(3*sum(~fixed)*K*q['temperature']/(M*np.sum(mass[:,None]*v*v)))
 return v,rng

def sample(q,p,v,e,mass,fixed,p0,box,pbc,step):
 if not np.isfinite(p).all() or not np.isfinite(v).all() or not math.isfinite(e):raise RuntimeError('Nonfinite trajectory')
 if q['model']=='surface' and np.any((p[~fixed,2]<2*q['sigma'])|(p[~fixed,2]>box[2]-2*q['sigma'])):raise RuntimeError('Mobile particle approached z boundary; vacuum model no longer isolated')
 ke=float(.5*M*np.sum(mass[~fixed,None]*v[~fixed]**2));dr=p[~fixed]-p0[~fixed];f={'step':step,'time_fs':step*q['dt'],'potential_eV':float(e),'kinetic_eV':ke,'total_eV':float(e+ke),'temperature_K':2*ke/(3*sum(~fixed)*K),'msd_A2':float(np.mean(np.sum(dr*dr,axis=1))),'msd_xy_A2':float(np.mean(np.sum(dr[:,:2]**2,axis=1))),'positions_A':(p%box if pbc else p).tolist(),'unwrapped_A':p.tolist()}
 if q['model']=='surface':f['height_A']=float(p[~fixed,2].mean()-p0[fixed,2].max())
 return f

def integrate(q,p,mass,fixed,ef,box,pbc):
 p=p.copy();p0=p.copy();v,rng=initial_velocity(q,mass,fixed);dt=q['dt'];e,f=ef(p);f[fixed]=0;acc=1/(M*mass[:,None]);frames=[sample(q,p,v,e,mass,fixed,p0,box,pbc,0)];c=np.exp(-dt/q['damping']);noise=np.sqrt((1-c*c)*K*q['temperature']/(M*mass[:,None]))
 for step in range(1,q['steps']+1):
  v+=.5*dt*f*acc
  if q['ensemble']=='Langevin':
   p+=.5*dt*v;v=c*v+noise*rng.normal(size=v.shape);v[fixed]=0;p+=.5*dt*v
  else:p+=dt*v
  e,f=ef(p);f[fixed]=0;v+=.5*dt*f*acc
  if step%q['stride']==0:frames.append(sample(q,p,v,e,mass,fixed,p0,box,pbc,step))
 return frames

def lammps_input(q,p,box,fixed,pbc,cutoff,v):
 data='MATIVEO MD Ar model\n\n'+str(len(p))+' atoms\n1 atom types\n\n'+'\n'.join(f'0 {box[i]:.15g} {c}lo {c}hi' for i,c in enumerate('xyz'))+'\n\nMasses\n\n1 39.948\n\nAtoms # atomic\n\n'+'\n'.join(f'{i+1} 1 '+' '.join(f'{x:.15g}' for x in a) for i,a in enumerate(p))+'\n\nVelocities\n\n'+'\n'.join(f'{i+1} '+' '.join(f'{1000*x:.15g}' for x in a) for i,a in enumerate(v))+'\n'
 script=f'''units metal
atom_style atomic
boundary {'p p p' if pbc else 'f f f'}
read_data argon.data
pair_style lj/cut {cutoff}
pair_coeff 1 1 {q['epsilon']} {q['sigma']}
pair_modify shift yes
neighbor 1.0 bin
neigh_modify every 1 delay 0 check yes
'''
 if fixed.any():script+=f'group fixed id 1:{int(fixed.sum())}\ngroup mobile subtract all fixed\nfix freeze fixed setforce 0.0 0.0 0.0\n'
 else:script+=f'group mobile id 1:{len(p)}\n'
 script+='fix integrate mobile nve\n'
 if q['ensemble']=='Langevin':script+=f"fix bath mobile langevin {q['temperature']} {q['temperature']} {q['damping']/1000} {q['seed']}\n"
 script+=f'''timestep {q['dt']/1000}
thermo {q['stride']}
thermo_style custom step pe
thermo_modify norm no lost error format float %.15g
dump md all custom {q['stride']} trajectory.lammpstrj id type xu yu zu vx vy vz
dump_modify md sort id format float %.15g
run {q['steps']}
'''
 return data,script

def parse_lammps(q,text,dump,p,box,fixed,pbc,mass,ef):
 energies={};inside=False
 for line in text.splitlines():
  a=line.split()
  if a==['Step','PotEng']:inside=True;continue
  if inside:
   if len(a)==2 and a[0].isdigit():energies[int(a[0])]=float(a[1])
   else:inside=False
 lines=iter(dump.splitlines());frames=[];expected=list(range(0,q['steps']+1,q['stride']))
 for step in expected:
  if next(lines,None)!='ITEM: TIMESTEP' or int(next(lines))!=step:raise RuntimeError('Missing/misaligned LAMMPS trajectory frame')
  if next(lines)!='ITEM: NUMBER OF ATOMS' or int(next(lines))!=len(p):raise RuntimeError('LAMMPS atom count changed')
  if not next(lines).startswith('ITEM: BOX BOUNDS'):raise RuntimeError('Missing LAMMPS box')
  bounds=np.array([[float(x) for x in next(lines).split()] for _ in range(3)])
  if bounds.shape!=(3,2) or not np.allclose(bounds[:,0],0) or not np.allclose(bounds[:,1],box):raise RuntimeError('Unexpected LAMMPS box')
  if next(lines)!='ITEM: ATOMS id type xu yu zu vx vy vz':raise RuntimeError('Unexpected LAMMPS columns')
  rows=np.array([[float(x) for x in next(lines).split()] for _ in p]);rows=rows[np.argsort(rows[:,0])]
  if rows.shape!=(len(p),8) or not np.array_equal(rows[:,0],np.arange(1,len(p)+1)) or not np.all(rows[:,1]==1):raise RuntimeError('Invalid atom identities')
  x=rows[:,2:5];v=rows[:,5:8]/1000;e=energies.get(step)
  if e is None or not np.isfinite(e) or abs(e-ef(x)[0])>1e-6*max(1,abs(e)):raise RuntimeError('LAMMPS PE disagrees with explicit LJ reference or is missing')
  if not np.allclose(x[fixed],p[fixed],atol=1e-8) or not np.allclose(v[fixed],0):raise RuntimeError('Frozen substrate moved')
  frames.append(sample(q,x,v,e,mass,fixed,p,box,pbc,step))
 if next(lines,None) is not None:raise RuntimeError('Unexpected extra trajectory data')
 return frames

def openmm_run(q,p,box,fixed,pbc,cutoff,mass,ef):
 import openmm as mm
 from openmm import unit as u
 sys=mm.System();conv=96.4853321233;sig=q['sigma']*.1;rc=cutoff*.1;eps=q['epsilon']*conv
 force=mm.CustomNonbondedForce('4*eps*((sig/r)^12-(sig/r)^6-shift)');force.addGlobalParameter('eps',eps);force.addGlobalParameter('sig',sig);force.addGlobalParameter('shift',(sig/rc)**12-(sig/rc)**6);force.setCutoffDistance(rc);force.setNonbondedMethod(mm.CustomNonbondedForce.CutoffPeriodic if pbc else mm.CustomNonbondedForce.CutoffNonPeriodic)
 if pbc:sys.setDefaultPeriodicBoxVectors(*[mm.Vec3(*x) for x in np.diag(box*.1)])
 for m,f in zip(mass,fixed):sys.addParticle(0 if f else float(m));force.addParticle([])
 sys.addForce(force);dt=q['dt']/1000;integ=mm.CustomIntegrator(dt);integ.setRandomNumberSeed(q['seed']);integ.addComputePerDof('v','v+0.5*dt*f/m')
 if q['ensemble']=='Langevin':
  c=math.exp(-q['dt']/q['damping']);integ.addGlobalVariable('c',c);integ.addGlobalVariable('kT',K*q['temperature']*conv);integ.addComputePerDof('x','x+0.5*dt*v');integ.addComputePerDof('v','c*v+sqrt((1-c*c)*kT/m)*gaussian');integ.addComputePerDof('x','x+0.5*dt*v')
 else:integ.addComputePerDof('x','x+dt*v')
 integ.addComputePerDof('v','v+0.5*dt*f/m');ctx=mm.Context(sys,integ,mm.Platform.getPlatformByName('Reference'));ctx.setPositions(p*.1*u.nanometer);v,_=initial_velocity(q,mass,fixed);ctx.setVelocities(v*100*u.nanometer/u.picosecond);frames=[]
 for step in range(0,q['steps']+1,q['stride']):
  if step:integ.step(q['stride'])
  st=ctx.getState(getPositions=True,getVelocities=True,getEnergy=True,enforcePeriodicBox=False);x=st.getPositions(asNumpy=True).value_in_unit(u.angstrom);vel=st.getVelocities(asNumpy=True).value_in_unit(u.angstrom/u.picosecond)/1000;e=st.getPotentialEnergy().value_in_unit(u.kilojoule_per_mole)/conv
  if abs(e-ef(x)[0])>1e-6*max(1,abs(e)) or not np.allclose(x[fixed],p[fixed]):raise RuntimeError('OpenMM reference energy or frozen substrate mismatch')
  frames.append(sample(q,x,vel,e,mass,fixed,p,box,pbc,step))
 return frames,mm.__version__

def run_md(q):
 from .adapters import run_cmd
 key=q['engine'];bonds=[]
 if q['model']=='molecule':p,mass,symbols,ef,version=molecular(q);fixed=np.zeros(len(p),bool);box=None;pbc=False;bonds=q['topology']['bonds'];method='RDKit '+q['forcefield']+' forces / NumPy integrator'
 else:
  p,box,fixed,pbc,cutoff=build_lj(q);mass=np.full(len(p),39.948);symbols=['Ar']*len(p);ef=lambda x:lj_eval(x,box,pbc,q['epsilon'],q['sigma'],cutoff);method=key+' shifted Lennard–Jones';version=np.__version__
 if key=='lammps':
  v,_=initial_velocity(q,mass,fixed);data,script=lammps_input(q,p,box,fixed,pbc,cutoff,v);Path('argon.data').write_text(data);Path('lammps.in').write_text(script);text=run_cmd('lammps',['-in','lammps.in'],'lammps.out');frames=parse_lammps(q,text,Path('trajectory.lammpstrj').read_text(),p,box,fixed,pbc,mass,ef);version=text.splitlines()[0]
 elif key=='openmm':frames,version=openmm_run(q,p,box,fixed,pbc,cutoff,mass,ef)
 else:frames=integrate(q,p,mass,fixed,ef,box,pbc)
 # Diagnostic, not universal acceptance. Report absolute maximum energy drift per mobile atom.
 drift=max(abs(f['total_eV']-frames[0]['total_eV']) for f in frames)/int(sum(~fixed));
 with open('md-observables.csv','w',newline='') as out:
  fields=[k for k in frames[0] if k not in ('positions_A','unwrapped_A')];w=csv.DictWriter(out,fieldnames=fields);w.writeheader();w.writerows({k:f[k] for k in fields} for f in frames)
 with open('trajectory.xyz','w') as out:
  for f in frames:out.write(f'{len(symbols)}\nstep={f["step"]} time_fs={f["time_fs"]} unwrapped Angstrom\n'+''.join(s+' '+' '.join(f'{x:.12g}' for x in r)+'\n' for s,r in zip(symbols,f['unwrapped_A'])))
 return {'method':method,'engine_version':version,'energy':frames[-1]['potential_eV'],'energy_unit':'eV','meaning':'Classical finite-time model; no electronic structure, reactions or validated diffusion coefficient.','model':q['model'],'ensemble':q['ensemble'],'parameters':{k:v for k,v in q.items() if k not in ('structure','topology')},'symbols':symbols,'fixed':fixed.tolist(),'bonds':bonds,'box_A':box.tolist() if pbc else None,'periodic':pbc,'frames':frames,'max_energy_change_eV_per_mobile_atom':drift,'mobile_count':int(sum(~fixed)),'temperature_dof':int(3*sum(~fixed)),'msd_reference':'Initial unwrapped position, lab frame, mobile atoms only; not time-origin averaged.'}
