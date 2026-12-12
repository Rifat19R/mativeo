import sys, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from unittest.mock import patch
from fastapi.testclient import TestClient
import httpx, pytest
import server
C=TestClient(server.app)
MP={'material_id':'mp-test','formula_pretty':'NaCl','structure':{'lattice':{'matrix':[[4,0,0],[0,4,0],[0,0,4]]},'sites':[{'species':[{'element':'Na','occu':1}],'abc':[0,0,0]},{'species':[{'element':'Cl','occu':1}],'abc':[.5,.5,.5]}]},'band_gap':0,'energy_above_hull':0}
COD={'id':'1234567','attributes':{'chemical_formula_reduced':'ClNa','dimension_types':[1,1,1],'lattice_vectors':[[4,0,0],[1,4,0],[0,0,4]],'cartesian_site_positions':[[0,0,0],[2.5,2,2]],'species_at_sites':['Na','Cl'],'species':[{'name':'Na','chemical_symbols':['Na'],'concentration':[1]},{'name':'Cl','chemical_symbols':['Cl'],'concentration':[1]}]}}

def fake_response(payload,code=200):
    return httpx.Response(code,json=payload,request=httpx.Request('GET','https://example.com'))

def test_status_and_key():
    with patch.dict(os.environ,{'MP_API_KEY':''}):
        assert C.get('/api/status').json()['gateway']
        assert C.get('/api/search',params={'provider':'mp','formula':'Si'}).status_code==503

def test_mp_adapter():
    with patch.dict(os.environ,{'MP_API_KEY':'test-key'}),patch('server.OutboundClient.get',return_value=fake_response({'data':[MP]})) as g:
        # mock only outbound calls; TestClient uses its own get implementation
        r=C.get('/api/search',params={'provider':'mp','formula':'Na2Cl2'}); assert r.status_code==200,r.text
        d=r.json()['records'][0];assert d['properties']['band_gap']==0;assert d['properties']['energy_above_hull']==0;assert d['structure']['volume']==pytest.approx(64)
        assert g.call_args.kwargs['params']['formula']=='ClNa';assert g.call_args.kwargs['headers']['X-API-KEY']=='test-key';assert 'test-key' not in r.text

def test_cod_adapter():
    with patch('server.OutboundClient.get',return_value=fake_response({'data':[COD],'links':{'next':None}})) as g:
        r=C.get('/api/search',params={'provider':'cod','elements':'Na,Cl'});assert r.status_code==200,r.text
        d=r.json()['records'][0];assert d['structure']['sites'][1]['f']==pytest.approx([.5,.5,.5]);assert d['source']=='COD';assert 'band_gap' not in d['properties'];assert 'HAS ONLY' in g.call_args.kwargs['params']['filter']

def test_disorder_and_invalid():
    import copy
    d=copy.deepcopy(MP);d['structure']['sites'][0]['species'][0]['occu']=.5
    with pytest.raises(ValueError):server.mp_record(d)
    for params in [{'provider':'cod','formula':'Xx2'},{'provider':'cod','formula':'Si','elements':'Si'},{'provider':'x','formula':'Si'},{'provider':'cod','material_id':'"bad'}]:assert C.get('/api/search',params=params).status_code==400

def test_provider_failure():
    with patch('server.OutboundClient.get',return_value=fake_response({},429)):
        r=C.get('/api/search',params={'provider':'cod','formula':'Si'}); assert r.status_code==502;assert 'No results fabricated' in r.text

def test_geometry_optional():
    if not server.status()['pymatgen']:
        assert C.post('/api/import',json={'format':'cif','text':'not a cif'}).status_code==503
        assert C.post('/api/transform',json={}).status_code==503
    else: pytest.skip('Dependency installed; use geometry-specific tests')
