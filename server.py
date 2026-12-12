"""Local-only materials and simulation gateway. Do not expose publicly."""
import os, re, math, json
from pathlib import Path
from datetime import datetime, timezone
from functools import reduce
from math import gcd
import numpy as np
import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from simulation import public

ROOT=Path(__file__).resolve().parent
app=FastAPI(title='MATIVEO local gateway',docs_url=None,redoc_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=public.allowed_hosts())
SYMBOLS=set('H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og'.split())
MP='https://api.materialsproject.org/materials/summary/'
COD='https://www.crystallography.net/cod/optimade/v1/structures'
class OutboundClient(httpx.Client):
    pass

FIELDS='material_id,formula_pretty,structure,band_gap,formation_energy_per_atom,energy_above_hull,density,volume,symmetry,is_magnetic,total_magnetization,last_updated,origins,theoretical,deprecated'

def fail(message,status=400): raise HTTPException(status, message)
def utc(): return datetime.now(timezone.utc).isoformat()
def ordered(B,sites,name='Imported structure'):
    try:
        B=np.array(B,dtype=float)
        if B.shape!=(3,3) or not np.isfinite(B).all() or abs(np.linalg.det(B))<1e-7 or np.max(np.abs(B))>1e5: raise ValueError('Invalid lattice')
        if not 1<=len(sites)<=4096: raise ValueError('Require 1–4096 sites')
        out=[]
        for q in sites:
            f=np.array(q['f'],dtype=float)
            if q['s'] not in SYMBOLS or f.shape!=(3,) or not np.isfinite(f).all() or np.max(np.abs(f))>1e6: raise ValueError('Invalid ordered site')
            out.append({'s':q['s'],'f':(f%1).tolist()})
        return {'name':str(name)[:120],'B':B.tolist(),'sites':out,'volume':float(abs(np.linalg.det(B)))}
    except (TypeError,KeyError,ValueError,np.linalg.LinAlgError) as exc: raise ValueError(str(exc)) from exc

def counts_formula(text):
    if not isinstance(text,str) or len(text)>160 or not re.fullmatch(r'(?:[A-Z][a-z]?[0-9]*)+',text): raise ValueError('Use a reduced, expanded formula such as LiFePO4.')
    d={}
    for s,n in re.findall(r'([A-Z][a-z]?)([0-9]*)',text):
        if s not in SYMBOLS or not 1<=int(n or 1)<=10000: raise ValueError('Invalid element/count')
        d[s]=d.get(s,0)+int(n or 1)
    g=reduce(gcd,d.values()); return ''.join(s+(str(n//g) if n//g!=1 else '') for s,n in sorted(d.items()))

def mp_record(d):
    raw=d['structure']; sites=[]
    for q in raw['sites']:
        sp=q['species'];
        if len(sp)!=1 or abs(sp[0]['occu']-1)>1e-6: raise ValueError('Partial occupancy not supported')
        sites.append({'s':sp[0]['element'],'f':q['abc']})
    ident=str(d['material_id']); form=d.get('formula_pretty') or ident
    props={k:d.get(k) for k in ['band_gap','formation_energy_per_atom','energy_above_hull','density','volume','symmetry','is_magnetic','total_magnetization','theoretical','last_updated','origins']}
    return {'source':'Materials Project','id':ident,'formula':form,'retrieved_at':utc(),'url':'https://materialsproject.org/materials/'+ident,'properties':props,'structure':ordered(raw['lattice']['matrix'],sites,form)}

def cod_record(d):
    a=d['attributes']; B=np.array(a['lattice_vectors'],float)
    if a.get('dimension_types') not in (None,[1,1,1]) or a.get('nperiodic_dimensions') not in (None,3): raise ValueError('Non-3D periodic entry unsupported')
    if a.get('site_coordinate_span') not in (None,'unit_cell','molecular_unit_cell'): raise ValueError('Incomplete cell representation')
    species={s['name']:s for s in a['species']}; positions=a['cartesian_site_positions']; names=a['species_at_sites']
    if len(positions)!=len(names): raise ValueError('Site mismatch')
    frac=np.linalg.solve(B.T,np.array(positions,float).T).T
    sites=[]
    for n,f in zip(names,frac):
        s=species[n]; cs=s['chemical_symbols']; c=s['concentration']
        if len(cs)!=1 or len(c)!=1 or abs(c[0]-1)>1e-6 or cs[0] not in SYMBOLS: raise ValueError('Partial occupancy unsupported')
        sites.append({'s':cs[0],'f':f.tolist()})
    ident=str(d['id']); form=a.get('chemical_formula_descriptive') or a.get('chemical_formula_reduced') or ident
    return {'source':'COD','id':ident,'formula':form,'retrieved_at':utc(),'url':'https://www.crystallography.net/cod/'+ident+'.html','properties':{'doi':a.get('_cod_doi'),'temperature_K':a.get('_cod_diffrtemp'),'pressure_kPa':a.get('_cod_diffrpressure'),'last_updated':a.get('last_modified')},'structure':ordered(B,sites,form)}

@app.get('/')
def index(): return FileResponse(ROOT/'index.html')
@app.get('/api/status')
def status():
    try: import pymatgen.core; geometry=True
    except ImportError: geometry=False
    return {'gateway':True,'mp_key_configured':bool(os.getenv('MP_API_KEY')) and not public.PUBLIC,'pymatgen':geometry,'public_demo':public.PUBLIC}

@app.get('/api/search')
def search(provider:str,formula:str='',elements:str='',material_id:str='',page:int=1):
    if provider not in ('mp','cod') or not 1<=page<=100: fail('Invalid source or page')
    if sum(bool(x) for x in (formula,elements,material_id))!=1: fail('Choose exactly one search mode')
    try:
        if formula: formula=counts_formula(formula)
        if elements:
            es=sorted(set(elements.split(',')))
            if not 1<=len(es)<=8 or not set(es)<=SYMBOLS: raise ValueError('Choose 1–8 valid elements')
        if material_id and not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',material_id): raise ValueError('Invalid ID')
    except ValueError as e: fail(str(e))
    try:
        if provider=='mp':
            key=None if public.PUBLIC else os.getenv('MP_API_KEY')
            if not key: fail('Materials Project search is available only in local MATIVEO.' if public.PUBLIC else 'Configure MP_API_KEY in the local server environment.',503)
            params={'_fields':FIELDS,'_limit':12,'_skip':(page-1)*12,'deprecated':'false'}
            if formula: params['formula']=formula
            elif elements: params['chemsys']='-'.join(es)
            else: params['material_ids']=material_id
            with OutboundClient(timeout=20,follow_redirects=False) as client: resp=client.get(MP,params=params,headers={'X-API-KEY':key})
            norm=mp_record
        else:
            expr=f'chemical_formula_reduced="{formula}"' if formula else ('elements HAS ONLY '+','.join(json.dumps(x) for x in es) if elements else f'id="{material_id}"')
            with OutboundClient(timeout=20,follow_redirects=False) as client: resp=client.get(COD,params={'filter':expr,'page_limit':12,'page_offset':(page-1)*12})
            norm=cod_record
        resp.raise_for_status(); payload=resp.json(); data=payload.get('data')
        if not isinstance(data,list): raise ValueError('Unexpected provider response')
    except HTTPException: raise
    except (httpx.HTTPError,ValueError,TypeError,AttributeError) as exc: fail('Provider request failed or returned unexpected data. No results fabricated. Try again or use local import.',502)
    rows=[]; rejected=0
    for row in data[:12]:
        try: rows.append(norm(row))
        except (ValueError,TypeError,KeyError,np.linalg.LinAlgError,IndexError,AttributeError): rejected+=1
    return {'records':rows,'rejected':rejected,'page':page,'has_more':bool((payload.get('links') or {}).get('next')) if provider=='cod' and isinstance(payload.get('links') or {},dict) else len(data)>=12,'provider':provider,'retrieved_at':utc()}

async def bounded_json(request):
    body=bytearray()
    async for part in request.stream():
        body.extend(part)
        if len(body)>2_000_000: fail('Request exceeds 2 MB',413)
    try:
        obj=json.loads(body,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))
        if not isinstance(obj,dict): raise ValueError()
        return obj
    except (ValueError,TypeError,UnicodeError): fail('Expected JSON object')

def pmg():
    try:
        from pymatgen.core import Structure, Lattice
        from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
        from pymatgen.core.surface import SlabGenerator
        return Structure,Lattice,SpacegroupAnalyzer,SlabGenerator
    except ImportError: fail('Install optional geometry requirements (pymatgen).',503)

def from_pmg(s):
    if not s.is_ordered: raise ValueError('Disordered occupancy is not supported in this release')
    return ordered(s.lattice.matrix,[{'s':q.specie.symbol,'f':q.frac_coords.tolist()} for q in s],s.composition.reduced_formula)

@app.post('/api/import')
async def import_structure(request:Request):
    p=await bounded_json(request); Structure,*_=pmg()
    if p.get('format') not in ('cif','poscar') or not isinstance(p.get('text'),str): fail('Choose CIF or POSCAR')
    try: return from_pmg(Structure.from_str(p['text'],fmt=p['format'],primitive=False)) if p['format']=='cif' else from_pmg(Structure.from_str(p['text'],fmt='poscar'))
    except Exception: fail('Could not parse an ordered structure from the supplied file.')

@app.post('/api/transform')
async def transform(request:Request):
    p=await bounded_json(request); Structure,Lattice,Analyzer,Slab=pmg()
    try:
        m=p['structure']; m=ordered(m['B'],m['sites'],m.get('name')); s=Structure(Lattice(m['B']),[q['s'] for q in m['sites']],[q['f'] for q in m['sites']]); action=p['action']
        if action in ('primitive','conventional'):
            a=Analyzer(s,symprec=.01,angle_tolerance=5); result=a.get_primitive_standard_structure() if action=='primitive' else a.get_conventional_standard_structure(); return {'structures':[from_pmg(result)]}
        if action=='slab':
            h=p['hkl']; thickness=float(p['thickness']); vacuum=float(p['vacuum'])
            if len(h)!=3 or any(type(x)!=int or abs(x)>8 for x in h) or not any(h) or not 2<=thickness<=40 or not 3<=vacuum<=40 or len(s)>128: raise ValueError('Outside slab limits')
            # Indices refer to the supplied input cell, not a silently standardized one.
            slabs=Slab(s,tuple(h),thickness,vacuum,center_slab=True,primitive=True).get_slabs()
            if not slabs: raise ValueError('No slab')
            return {'structures':[from_pmg(x) for x in slabs[:12]],'total_terminations':len(slabs)}
        raise ValueError('Unsupported transformation')
    except Exception: fail('Transformation failed or outside supported ordered-cell limits.')

from simulation.gateway import router as simulation_router
app.include_router(simulation_router)

if __name__=='__main__':
    import uvicorn
    # Local default: loopback only. Public demo (container) sets MATIVEO_HOST=0.0.0.0 and MATIVEO_PORT=7860.
    host=os.getenv('MATIVEO_HOST','127.0.0.1') if public.PUBLIC else '127.0.0.1'
    uvicorn.run(app,host=host,port=int(os.getenv('MATIVEO_PORT','8765')),proxy_headers=public.PUBLIC,forwarded_allow_ips='*' if public.PUBLIC else None)
