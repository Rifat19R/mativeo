"""Local MLIP MD: real ASE calculator forces, bounded NumPy time integration.
Committee spread is an uncalibrated disagreement proxy, never an error bar.
No downloads, DFT calls, fallback, or training. Operator-owned trusted checkpoints only.
"""
import csv, json, math, re
from pathlib import Path
from importlib.metadata import version
import numpy as np
from .core import number, integer, structure, SYMBOLS, sha, config
from .dynamics import K, M, initial_velocity, sample

OFF=set('H C N O F P S Cl Br I'.split())
FAMILIES={'mace-off23','mace-mp','mace-mpa','mace-omat','mace-mh','mace-omol','mace-custom','chgnet'}

def profiles(cfg, engine):
    """Registry is local operator data, not browser-supplied paths."""
    out={}
    entries=cfg.get('mlmd_profiles',{})
    if not isinstance(entries,dict): raise ValueError('mlmd_profiles must be an object')
    for ident,r in entries.items():
        if not isinstance(r,dict) or r.get('engine')!=engine: continue
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',ident): raise ValueError('Invalid profile ID')
        family=r.get('family'); domain=r.get('domain'); symbols=r.get('elements'); members=r.get('members')
        if not isinstance(family,str) or family not in FAMILIES or (engine=='chgnet-md')!=(family=='chgnet'): raise ValueError('Invalid model family')
        if domain not in ('molecule','periodic') or (family=='chgnet' and domain!='periodic') or (family=='mace-off23' and domain!='molecule') or (family in ('mace-mp','mace-mpa','mace-omat') and domain!='periodic') or (family=='mace-omol' and domain!='molecule'): raise ValueError('Incompatible model domain')
        if not isinstance(symbols,list) or not symbols or any(s not in SYMBOLS for s in symbols): raise ValueError('Declare supported elements')
        if family=='mace-off23' and not set(symbols)<=OFF: raise ValueError('OFF23 element scope exceeded')
        if not isinstance(members,list) or not 1<=len(members)<=4: raise ValueError('Register 1–4 checkpoints per profile')
        if not all(isinstance(m,dict) and isinstance(m.get('path'),str) and re.fullmatch(r'[0-9a-f]{64}',str(m.get('sha256',''))) for m in members): raise ValueError('Each checkpoint requires a local path and SHA256')
        if len({m['sha256'] for m in members})!=len(members): raise ValueError('Duplicate checkpoint hashes are not a committee')
        if len(members)>1 and (r.get('independent_same_target') is not True or not str(r.get('training_reference','')).strip()): raise ValueError('Committee requires operator-attested independent training and common target/head/units')
        if r.get('trusted_and_licensed') is not True: raise ValueError('Operator must confirm checkpoint trust and license')
        head=r.get('head'); dtype=r.get('dtype','float32' if family=='chgnet' else 'float64')
        if head is not None and (not isinstance(head,str) or not head or len(head)>100): raise ValueError('Invalid MACE head')
        if family=='mace-mh' and not head: raise ValueError('Multihead MACE requires explicit head')
        if dtype not in ('float32','float64'): raise ValueError('Unsupported precision')
        if family=='chgnet' and dtype!='float32':raise ValueError('CHGNet adapter expects float32 checkpoints')
        if family=='chgnet' and head is not None: raise ValueError('CHGNet does not accept MACE head')
        if family=='mace-omol': raise ValueError('OMol charge/spin model adapter not qualified; use a standard neutral MACE energy/force model')
        out[ident]={**r,'id':ident,'dtype':dtype,'ready':all(Path(m['path']).is_file() for m in members)}
    return out

def public_profiles(cfg,key):
    return [{'id':i,'family':r['family'],'domain':r['domain'],'elements':r['elements'],'members':len(r['members']),'ready':r['ready'],'cuda':cfg.get('mlmd_allow_cuda') is True} for i,r in profiles(cfg,key).items()]

def validate_mlmd(p,q,cfg=None):
    cfg=config() if cfg is None else cfg
    ident=p.get('profile'); ps=profiles(cfg,q['engine'])
    if not isinstance(ident,str) or ident not in ps: raise ValueError('Select a registered local MLIP profile')
    r=ps[ident]; model=p.get('model'); domain='periodic' if model=='periodic' else 'molecule' if model=='molecule' else None
    if domain!=r['domain']: raise ValueError('Model profile incompatible with selected system')
    if not r['ready']: raise ValueError('Local checkpoint missing')
    s=structure(p.get('structure'),domain=='periodic'); syms=[a['s'] for a in s['atoms']]
    if len(syms)<2 or not set(syms)<=set(r['elements']): raise ValueError('Require at least two atoms and supported elements')
    if p.get('ack_scope') is not True: raise ValueError('Confirm nonreactive, model-compatible system and exploratory status')
    if domain=='molecule':
        if p.get('charge')!=0 or type(p.get('charge'))!=int or p.get('multiplicity')!=1 or type(p.get('multiplicity'))!=int or sum(SYMBOLS.index(s)+1 for s in syms)%2: raise ValueError('Only neutral, closed-shell molecular input is supported')
        top=p['structure'].get('topology')
        if isinstance(top,dict) and isinstance(top.get('charges'),list) and sum(top['charges'])!=0: raise ValueError('Explicit topology has nonzero total charge')
    device=p.get('device','cpu')
    if device not in ('cpu','cuda') or (device=='cuda' and cfg.get('mlmd_allow_cuda') is not True): raise ValueError('CUDA requires local operator permission')
    n=len(r['members']); threshold=None
    if n>1: threshold=number(p.get('uq_threshold'),.0001,10,'force disagreement stop threshold eV/Å')
    elif p.get('ack_no_uq') is not True: raise ValueError('Single checkpoint has no committee UQ; acknowledge explicitly')
    steps=integer(p.get('steps',100),10,5000,'MLMD steps'); stride=integer(p.get('stride',10),1,500,'sampling stride')
    if steps%stride or steps//stride>200: raise ValueError('Steps must be divisible by stride; at most 201 saved frames')
    ens=p.get('ensemble','NVE'); opt=p.get('optimize',True)
    if ens not in ('NVE','Langevin') or type(opt)!=bool: raise ValueError('Invalid ensemble or optimization choice')
    import hashlib
    fingerprint=hashlib.sha256(json.dumps(r,sort_keys=True,allow_nan=False).encode()).hexdigest()
    q.update(profile=ident,profile_fingerprint=fingerprint,profile_hashes=[m['sha256'] for m in r['members']],model=model,structure=s,device=device,steps=steps,stride=stride,dt=number(p.get('dt',.5),.05,1,'MLMD timestep fs'),temperature=number(p.get('temperature',300),1,500,'temperature K'),seed=integer(p.get('seed',42),1,899999999,'seed'),ensemble=ens,damping=number(p.get('damping',100),20,10000,'damping fs'),optimize=opt,fmax=number(p.get('fmax',.05),.005,.2,'optimization fmax eV/Å'),opt_steps=integer(p.get('opt_steps',100),1,300,'optimization steps'),uq_threshold=threshold)
    return q

def disagreement(forces):
    f=np.asarray(forces,dtype=float)
    if f.ndim!=3 or f.shape[0]<2 or f.shape[2]!=3 or not np.isfinite(f).all(): raise ValueError('Require finite committee force arrays')
    # RMS Euclidean deviation about mean for each atom, population normalization (1/M).
    return np.sqrt(np.mean(np.sum((f-f.mean(axis=0))**2,axis=2),axis=0))

def write_xyz(path,symbols,positions,comment):
    with open(path,'w') as out:out.write(f'{len(symbols)}\n{comment}\n'+''.join(s+' '+' '.join(f'{x:.12g}' for x in p)+'\n' for s,p in zip(symbols,positions)))

class Committee:
    def __init__(self,evaluators,symbols,threshold,cell=None):
        self.evaluators=evaluators;self.symbols=symbols;self.cell=None if cell is None else np.asarray(cell,float);self.inv=None if cell is None else np.linalg.inv(self.cell);self.threshold=threshold;self.latest={};self.count=0;self.max_seen=None;self.phase='initial';self.step=0
    def __call__(self,p):
        self.count+=1
        if not np.isfinite(p).all() or np.max(np.abs(p))>1e5: raise RuntimeError('Nonfinite or runaway geometry')
        d=p[:,None,:]-p[None,:,:];r2=np.sum(d*d,axis=2);np.fill_diagonal(r2,np.inf)
        if r2.min()<.25**2:raise RuntimeError('Atomic close contact; stopped')
        if self.cell is not None:
            # Exact bounded image test: fractional component bound follows from inverse-cell columns.
            import itertools
            delta=d@self.inv;delta-=np.rint(delta);bounds=.25*np.linalg.norm(self.inv,axis=0)
            if max(bounds)>2:raise RuntimeError('Cell too thin for bounded overlap test')
            for shift in itertools.product(*(range(-math.ceil(b+.5),math.ceil(b+.5)+1) for b in bounds)):
                r2=np.sum(((delta+shift)@self.cell)**2,axis=2)
                if shift==(0,0,0):np.fill_diagonal(r2,np.inf)
                if r2.min()<.25**2:raise RuntimeError('Periodic close contact; stopped')
        vals=[fn(p) for fn in self.evaluators]; e=np.array([v[0] for v in vals],float); f=np.array([v[1] for v in vals],float)
        if f.shape!=(len(vals),len(p),3) or not np.isfinite(e).all() or not np.isfinite(f).all(): raise RuntimeError('Invalid MLIP energy or forces')
        self.latest={'max_force_eV_A':float(np.linalg.norm(f.mean(0),axis=1).max())}
        if len(vals)>1:
            u=disagreement(f);mx=float(u.max());self.max_seen=mx if self.max_seen is None else max(mx,self.max_seen);self.latest.update(uq_max_eV_A=mx,uq_mean_eV_A=float(u.mean()),uq_per_atom_eV_A=u.tolist())
            if mx>self.threshold:
                write_xyz('uq-candidate.xyz',self.symbols,p,'Uncalibrated committee disagreement threshold exceeded; not a reference label')
                Path('uq-stop.json').write_text(json.dumps({'reason':'committee force disagreement exceeded threshold','phase':self.phase,'step':self.step,'force_evaluations':self.count,'threshold_eV_A':self.threshold,'cell_A':None if self.cell is None else self.cell.tolist(),'periodic':self.cell is not None,'atom_index_1based':int(np.argmax(u))+1,**self.latest},indent=2,allow_nan=False))
                raise RuntimeError(f'UQ stop: {mx:.6g} eV/Å > {self.threshold:.6g} eV/Å; candidate saved, no DFT labeling')
        return float(e.mean()),f.mean(axis=0)

def load_evaluators(q,r):
    import torch
    from ase import Atoms
    if q['device']=='cuda' and not torch.cuda.is_available(): raise RuntimeError('CUDA unavailable; no CPU fallback')
    s=q['structure'];symbols=[a['s'] for a in s['atoms']];p=[a['p'] for a in s['atoms']]; ev=[]; masses=None
    for member in r['members']:
        path=Path(member['path'])
        if sha(path)!=member['sha256']:raise RuntimeError('Checkpoint SHA256 mismatch; refusing to load')
        # Checkpoint deserialization may execute code: only operator-trusted local files.
        if q['engine']=='mace-md':
            from mace.calculators import MACECalculator
            kwargs={'model_paths':str(path),'device':q['device'],'default_dtype':r['dtype']}
            if r.get('head'):kwargs['head']=r['head']
            calc=MACECalculator(**kwargs)
        else:
            from chgnet.model.model import CHGNet
            from chgnet.model.dynamics import CHGNetCalculator
            model=CHGNet.from_file(str(path),use_device=q['device']);
            if next(model.parameters()).dtype!=torch.float32:raise RuntimeError('CHGNet checkpoint precision is not float32')
            calc=CHGNetCalculator(model=model,use_device=q['device'],on_isolated_atoms='error')
        a=Atoms(symbols,positions=p,pbc=s['periodic'],cell=s.get('B')); a.calc=calc;masses=a.get_masses()
        def evaluate(x,a=a):
            a.set_positions(x);return a.get_potential_energy(),a.get_forces()
        ev.append(evaluate)
    return ev,masses

def relax(p,ef,q):
    # Bounded steepest descent with backtracking on mean committee energy.
    p=p.copy();ef.phase='relaxation';ef.step=0;e,f=ef(p);log=[]
    for i in range(q['opt_steps']+1):
        ef.step=i;mx=float(np.linalg.norm(f,axis=1).max());log.append({'step':i,'energy_eV':e,'fmax_eV_A':mx})
        if mx<=q['fmax']:return p,log
        if i==q['opt_steps']:break
        alpha=min(.05,.04/mx)
        for _ in range(14):
            trial=p+alpha*f; ef.step=i+1; en,fn=ef(trial)
            if en<=e-1e-4*alpha*np.sum(f*f):p,e,f=trial,en,fn;break
            alpha*=.5
        else:raise RuntimeError('Pre-relaxation line search failed; MD not started')
    raise RuntimeError('Pre-relaxation did not converge; MD not started')

def propagate(q, p, mass, ef):
    p=p.copy();p0=p.copy();fixed=np.zeros(len(p),bool);v,rng=initial_velocity(q,mass,fixed);dt=q['dt'];acc=1/(M*mass[:,None]);c=math.exp(-dt/q['damping']);noise=np.sqrt((1-c*c)*K*q['temperature']/(M*mass[:,None]));frames=[];ef.phase='dynamics';ef.step=0;e,f=ef(p)
    B=np.asarray(q['structure']['B']) if q['structure']['periodic'] else None;inv=np.linalg.inv(B) if B is not None else None
    def save(step):
        row=sample(q,p,v,e,mass,fixed,p0,None,False,step);row.update(ef.latest)
        if B is not None:row['positions_A']=(((p@inv)%1)@B).tolist()
        frames.append(row)
    save(0)
    for step in range(1,q['steps']+1):
        v+=.5*dt*f*acc
        if q['ensemble']=='Langevin':p+=.5*dt*v;v=c*v+noise*rng.normal(size=v.shape);p+=.5*dt*v
        else:p+=dt*v
        ef.step=step;e,f=ef(p);v+=.5*dt*f*acc
        if not np.isfinite(v).all():raise RuntimeError('Nonfinite velocity')
        if step%q['stride']==0:save(step)
    return frames

def run_mlmd(q):
    r=profiles(config(),q['engine'])[q['profile']]
    import hashlib
    if hashlib.sha256(json.dumps(r,sort_keys=True,allow_nan=False).encode()).hexdigest()!=q['profile_fingerprint']:raise RuntimeError('Profile changed')
    ev,mass=load_evaluators(q,r);s=q['structure'];symbols=[a['s'] for a in s['atoms']];p=np.array([a['p'] for a in s['atoms']]);ef=Committee(ev,symbols,q['uq_threshold'],s.get('B'));log=[]
    if q['optimize']:p,log=relax(p,ef,q)
    Path('mlmd-relaxation.json').write_text(json.dumps(log,indent=2,allow_nan=False))
    frames=propagate(q,p,mass,ef);n=len(symbols)
    with open('md-observables.csv','w',newline='') as out:
        fields=[k for k,v in frames[0].items() if not isinstance(v,list)];w=csv.DictWriter(out,fieldnames=fields);w.writeheader();w.writerows({k:f[k] for k in fields} for f in frames)
    with open('trajectory.xyz','w') as out:
        for f in frames:out.write(f'{n}\nstep={f["step"]} time_fs={f["time_fs"]} unwrapped Angstrom\n'+''.join(s+' '+' '.join(f'{x:.12g}' for x in p)+'\n' for s,p in zip(symbols,f['unwrapped_A'])))
    uq={'mode':'committee force disagreement' if len(ev)>1 else 'unavailable (single model)','calibrated':False,'members':len(ev),'threshold_eV_A':q['uq_threshold'],'max_all_evaluations_eV_A':ef.max_seen,'force_evaluations':ef.count,'interpretation':'RMS vector spread across independently trained compatible checkpoints, not a calibrated error bound; no DFT validation.'}
    return {'method':f"{r['family']} / ASE calculator + NumPy integration ({len(ev)} checkpoint(s))",'engine_version':version('mace-torch' if q['engine']=='mace-md' else 'chgnet'),'model_profile':q['profile'],'model_hashes':q['profile_hashes'],'model_head':r.get('head'),'model_dtype':r['dtype'],'training_reference':r.get('training_reference'),'uq':uq,'energy':frames[-1]['potential_eV'],'energy_unit':'eV','meaning':'MLIP prediction; uncalibrated, no DFT or independent physical validation.','model':q['model'],'ensemble':q['ensemble'],'parameters':{k:v for k,v in q.items() if k!='structure'},'symbols':symbols,'fixed':[False]*n,'bonds':[],'cell_A':s.get('B'),'box_A':None,'periodic':s['periodic'],'frames':frames,'max_energy_change_eV_per_mobile_atom':max(abs(f['total_eV']-frames[0]['total_eV']) for f in frames)/n,'mobile_count':n,'temperature_dof':3*n,'msd_reference':'Initial unwrapped lab-frame positions; no COM removal; not a diffusion coefficient.'}
