"""Public demo mode (MATIVEO_PUBLIC=1): host/origin rules, engine allow-list, privacy, rate limit."""
import sys, os, time, importlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest
from fastapi.testclient import TestClient

HOST = 'rifat-mativeo.hf.space'
H = {'host': HOST, 'X-Mativeo-Local': '1'}


def load(env):
    for k, v in env.items():
        os.environ[k] = v
    import simulation.public, simulation.gateway, server
    importlib.reload(simulation.public); importlib.reload(simulation.gateway); importlib.reload(server)
    return server


@pytest.fixture
def public(tmp_path):
    keys = ['MATIVEO_PUBLIC', 'MATIVEO_RUNS', 'MATIVEO_PUBLIC_RATE_JOBS']
    old = {k: os.environ.get(k) for k in keys}
    srv = load({'MATIVEO_PUBLIC': '1', 'MATIVEO_RUNS': str(tmp_path / 'runs'), 'MATIVEO_PUBLIC_RATE_JOBS': '2'})
    yield TestClient(srv.app)
    for k, v in old.items():
        if v is None: os.environ.pop(k, None)
        else: os.environ[k] = v
    load({})


def wait(c, jid, headers):
    for _ in range(300):
        j = c.get(f'/api/simulation/jobs/{jid}', headers=headers).json()
        if j['status'] not in ('queued', 'running', 'cancelling'):
            return j
        time.sleep(.2)
    raise AssertionError('job did not finish')


def test_hosts_and_origin(public):
    assert public.get('/api/status', headers={'host': 'evil.example.com'}).status_code == 400
    s = public.get('/api/status', headers={'host': HOST}).json()
    assert s['public_demo'] is True and s['mp_key_configured'] is False
    assert public.get('/api/simulation/engines', headers={**H, 'origin': 'https://evil.example.com'}).status_code == 403
    assert public.get('/api/simulation/engines', headers={**H, 'origin': 'https://' + HOST}).status_code == 200
    assert public.get('/api/simulation/engines', headers={'host': HOST}).status_code == 403  # custom header still required
    # behind a proxy that rewrites Host: origin matched via X-Forwarded-Host or the *.hf.space allow-list
    assert public.get('/api/simulation/engines', headers={'host': 'localhost', 'X-Mativeo-Local': '1', 'x-forwarded-host': HOST, 'origin': 'https://' + HOST}).status_code == 200
    assert public.get('/api/simulation/engines', headers={'host': 'localhost', 'X-Mativeo-Local': '1', 'origin': 'https://' + HOST}).status_code == 200
    assert public.get('/api/simulation/engines', headers={'host': 'localhost', 'X-Mativeo-Local': '1', 'origin': 'http://' + HOST}).status_code == 403


def test_engine_allow_list(public):
    rows = {e['id']: e for e in public.get('/api/simulation/engines', headers=H).json()['engines']}
    for k in ('qe', 'vasp', 'orca', 'xtb', 'lammps', 'pyscf', 'openmm', 'mace-md', 'chgnet-md'):
        assert rows[k]['available'] is False and 'public demo' in rows[k]['missing'][0]
    r = public.post('/api/simulation/jobs', headers=H, json={'engine': 'xtb', 'task': 'energy', 'structure': {'atoms': [{'s': 'H', 'p': [0, 0, 0]}, {'s': 'H', 'p': [.74, 0, 0]}]}})
    assert r.status_code in (400, 503)


def test_mp_search_disabled(public):
    os.environ['MP_API_KEY'] = 'secret-should-not-be-used'
    try:
        r = public.get('/api/search', params={'provider': 'mp', 'formula': 'Si'}, headers={'host': HOST})
        assert r.status_code == 503 and 'local' in r.json()['detail']
    finally:
        os.environ.pop('MP_API_KEY', None)


@pytest.mark.skipif(importlib.util.find_spec('rdkit') is None, reason='RDKit not installed')
def test_privacy_and_rate_limit(public):
    a = {**H, 'user-agent': 'visitor-a'}; b = {**H, 'user-agent': 'visitor-b'}
    job = {'engine': 'rdkit', 'task': 'conformer', 'threads': 4, 'forcefield': 'MMFF94', 'smiles': 'CCO'}
    r = public.post('/api/simulation/jobs', headers=a, json=job); assert r.status_code == 202, r.text
    j = wait(public, r.json()['id'], a); assert j['status'] == 'completed', j
    assert 'owner' not in j
    assert len(public.get('/api/simulation/jobs', headers=a).json()) == 1
    assert public.get('/api/simulation/jobs', headers=b).json() == []
    r = public.post('/api/simulation/jobs', headers=a, json=job); assert r.status_code == 202
    wait(public, r.json()['id'], a)
    assert public.post('/api/simulation/jobs', headers=a, json=job).status_code == 429
    assert public.post('/api/simulation/jobs', headers=b, json=job).status_code == 202
