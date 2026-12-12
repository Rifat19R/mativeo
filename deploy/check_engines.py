"""Run one real calculation per MATIVEO engine against a running server and report PASS/FAIL.

  python deploy/check_engines.py                                   # local: http://127.0.0.1:8765
  python deploy/check_engines.py --url https://USER-SPACE.hf.space # deployed Space
"""
import argparse, sys, time
import httpx

CU = {'B': [[3.6, 0, 0], [0, 3.6, 0], [0, 0, 3.6]], 'sites': [{'s': 'Cu', 'f': f} for f in ([0, 0, 0], [0, .5, .5], [.5, 0, .5], [.5, .5, 0])]}
WATER = {'name': 'Water', 'formula': 'H2O', 'atoms': [{'s': 'O', 'p': [0, 0, 0]}, {'s': 'H', 'p': [0.757, 0, 0.586]}, {'s': 'H', 'p': [-0.757, 0, 0.586]}],
         'bonds': [[0, 1], [0, 2]], 'provenance': {'state': 'illustrative preset'}, 'topology': {'charges': [0, 0, 0], 'bonds': [[0, 1, 'SINGLE'], [0, 2, 'SINGLE']]}}
CHECKS = [
    ('RDKit conformer (ethanol, MMFF94)', {'engine': 'rdkit', 'task': 'conformer', 'threads': 1, 'forcefield': 'MMFF94', 'smiles': 'CCO'}),
    ('RDKit + NumPy MD (water, NVE)', {'engine': 'rdkit', 'task': 'dynamics', 'model': 'molecule', 'threads': 1, 'temperature': 80, 'dt': 0.25, 'steps': 200, 'stride': 10, 'seed': 42, 'ensemble': 'NVE', 'damping': 100, 'structure': WATER, 'forcefield': 'MMFF94'}),
    ('ASE / EMT (Cu fcc)', {'engine': 'ase', 'task': 'energy', 'threads': 1, 'structure': CU}),
    ('CHGNet (Cu fcc)', {'engine': 'chgnet', 'task': 'energy', 'threads': 1, 'structure': CU}),
    ('MACE-MP small (Cu fcc)', {'engine': 'mace', 'task': 'energy', 'threads': 1, 'structure': CU}),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--url', default='http://127.0.0.1:8765')
    a = ap.parse_args()
    c = httpx.Client(base_url=a.url.rstrip('/'), headers={'X-Mativeo-Local': '1', 'User-Agent': 'mativeo-check-engines'}, timeout=60)
    try:
        status = c.get('/api/status').json()
    except httpx.HTTPError as e:
        sys.exit(f'Server not reachable at {a.url}: {e}\nStart it first: python server.py')
    except ValueError:
        sys.exit(f'{a.url} answered with a web page, not MATIVEO data.\n'
                 'The Space is probably still building, starting or asleep: open it in a browser, '
                 'wait until it shows "Running", then run this check again.')
    print(f"Server: {a.url}  public_demo={status.get('public_demo', False)}")
    ready = {e['id']: e for e in c.get('/api/simulation/engines').json()['engines']}
    print('Engines ready:', ', '.join(k for k, e in ready.items() if e['available']) or 'none')
    failed = 0
    for name, job in CHECKS:
        if not ready.get(job['engine'], {}).get('available'):
            print(f'  SKIP  {name}: ' + '; '.join(ready.get(job['engine'], {}).get('missing', ['unknown engine']))); failed += 1; continue
        t0 = time.time()
        for _ in range(60):  # wait while another job is running (public demo)
            r = c.post('/api/simulation/jobs', json=job)
            if r.status_code != 409: break
            time.sleep(2)
        if r.status_code != 202:
            print(f'  FAIL  {name}: HTTP {r.status_code} {r.text[:200]}'); failed += 1; continue
        jid = r.json()['id']
        while True:
            j = c.get(f'/api/simulation/jobs/{jid}').json()
            if j['status'] not in ('queued', 'running', 'cancelling'): break
            time.sleep(.5)
        if j['status'] == 'completed':
            res = j.get('result') or {}
            val = f"{res['energy']:.6g} {res.get('energy_unit', '')}" if isinstance(res.get('energy'), (int, float)) else res.get('method', 'completed')
            print(f"  PASS  {name}: {val}  ({time.time() - t0:.1f} s)")
        else:
            print(f"  FAIL  {name}: {j['status']} {j.get('error', '')}"); failed += 1
    print('\nAll engine checks passed.' if not failed else f'\n{failed} check(s) did not pass.')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
