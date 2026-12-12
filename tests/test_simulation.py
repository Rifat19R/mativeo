import sys, unittest, tempfile, time, json, math, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from server import app
from simulation import gateway
from simulation.core import ENGINES,validate,availability,has,HA
from simulation.adapters import ADAPTERS,last,F
H={'X-Mativeo-Local':'1'}
CUBE={'B':[[3.6,0,0],[0,3.6,0],[0,0,3.6]],'sites':[{'s':'Cu','f':[0,0,0]}]}
H2={'atoms':[{'s':'H','p':[0,0,0]},{'s':'H','p':[.74,0,0]}],'topology':{'charges':[0,0],'bonds':[[0,1,'SINGLE']]}}
AR={'atoms':[{'s':'Ar','p':[0,0,0]},{'s':'Ar','p':[3.816,0,0]}]}
class TestSimulation(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();gateway.RUNS=Path(self.tmp.name);gateway.JOBS.clear();self.c=TestClient(app)
 def tearDown(self):
  for j in list(gateway.JOBS.values()):
   if j['status'] in gateway.ACTIVE:j['cancel']=True
  for _ in range(100):
   if all(j['status'] not in gateway.ACTIVE for j in gateway.JOBS.values()):break
   time.sleep(.05)
  self.tmp.cleanup()
 def complete(self,p):
  r=self.c.post('/api/simulation/jobs',json=p,headers=H);self.assertEqual(r.status_code,202,r.text);id=r.json()['id']
  for _ in range(150):
   j=self.c.get('/api/simulation/jobs/'+id,headers=H).json()
   if j['status'] not in gateway.ACTIVE:return j
   time.sleep(.1)
  self.fail('Job did not finish')
 def test_registry(self):
  r=self.c.get('/api/simulation/engines',headers=H);self.assertEqual(r.status_code,200);self.assertEqual(set(ADAPTERS),set(ENGINES)-{'mace-md','chgnet-md'});self.assertEqual(len(r.json()['engines']),15)
 def test_all_input_contracts(self):
  for k,v in ENGINES.items():
   if k in ('mace-md','chgnet-md'):continue # separate explicit-profile contract suite
   for task in v[2]:
    p={'engine':k,'task':task,'smiles':'CCO','structure':AR if k in ('openmm','lammps') else H2 if v[1]=='chemistry' else CUBE,'ack_nonmagnetic':True,'atom_a':1,'atom_b':0,'scan_start':.5,'scan_end':1.2};
    if task=='dynamics' and k=='rdkit':p.update(model='molecule',dt=.25)
    self.assertEqual(validate(p)['task'],task)
 def test_bad_inputs(self):
  inputs=[{}, {'engine':'evil','task':'energy'}, {'engine':'rdkit','task':'conformer','smiles':''}, {'engine':'rdkit','task':'conformer','smiles':'C','threads':0}, {'engine':'pyscf','task':'energy','structure':H2,'multiplicity':2}, {'engine':'qe','task':'energy','structure':CUBE}, {'engine':'qe','task':'energy','structure':CUBE,'ack_nonmagnetic':True,'kpoints':[0,1,1]}, {'engine':'pyscf','task':'energy','structure':{'atoms':[{'s':'H','p':[0,0,0]}]*2}}, {'engine':'openmm','task':'lj','structure':H2}, {'engine':'ase','task':'energy','structure':{'B':[[0,0,0]]*3,'sites':CUBE['sites']}}]
  for p in inputs:self.assertEqual(self.c.post('/api/simulation/jobs',json=p,headers=H).status_code,400,p)
 def test_local_guard(self):
  self.assertEqual(self.c.get('/api/simulation/engines').status_code,403);self.assertEqual(self.c.get('/api/simulation/engines',headers={**H,'Origin':'https://example.com'}).status_code,403);self.assertEqual(self.c.post('/api/simulation/jobs',headers=H,content=b'{' + b' '*260000).status_code,413)
 def test_missing_engine(self):
  missing=[k for k in ENGINES if not availability(k)['available']]
  for k in missing:
   if k in ('mace-md','chgnet-md'):continue # registry must be supplied first; tested separately
   v=ENGINES[k];p={'engine':k,'task':v[2][0],'smiles':'CCO','structure':AR if k in ('openmm','lammps') else H2 if v[1]=='chemistry' else CUBE,'ack_nonmagnetic':True};self.assertEqual(self.c.post('/api/simulation/jobs',headers=H,json=p).status_code,503,k)
 @unittest.skipUnless(has('rdkit'),'RDKit not installed')
 def test_real_rdkit(self):
  p={'engine':'rdkit','task':'conformer','smiles':'CCO','forcefield':'MMFF94'};a=self.complete(p);b=self.complete(p);self.assertEqual(a['status'],'completed',a);self.assertEqual(b['status'],'completed');r=a['result'];self.assertEqual(len(r['atoms']),9);self.assertEqual(len(r['bonds']),8);self.assertLessEqual(r['energy'],r['initial_energy']);self.assertAlmostEqual(r['energy'],b['result']['energy'],places=10);self.assertTrue(r['converged']);self.assertEqual(r['energy_unit'],'kcal/mol');self.assertAlmostEqual(r['energy'],-1.3368570639,places=5) if r['engine_version']=='2025.09.4' else None
  for f in ('result.json','geometry.xyz','worker.log','request.json','normalized.json'):self.assertEqual(self.c.get(f"/api/simulation/jobs/{a['id']}/artifact/{f}",headers=H).status_code,200)
  self.assertEqual(self.c.get(f"/api/simulation/jobs/{a['id']}/artifact/POTCAR",headers=H).status_code,404)
  print('ACTUAL RDKit MMFF94 ethanol',r['initial_energy'],r['energy'],r['engine_version'])
 @unittest.skipUnless(has('rdkit'),'RDKit not installed')
 def test_rdkit_uff_and_failure(self):
  j=self.complete({'engine':'rdkit','task':'conformer','smiles':'O','forcefield':'UFF'});self.assertEqual(j['status'],'completed',j);self.assertEqual(len(j['result']['atoms']),3);self.assertLessEqual(j['result']['energy'],j['result']['initial_energy']);j=self.complete({'engine':'rdkit','task':'conformer','smiles':'nonsense'});self.assertEqual(j['status'],'failed');self.assertNotIn('result',j)
 @unittest.skipUnless(has('rdkit'),'RDKit not installed')
 def test_edited_water_and_scan(self):
  water={'atoms':[{'s':'O','p':[0,0,0]},{'s':'H','p':[1.3,0,0]},{'s':'H','p':[0,1,0]}],'topology':{'charges':[0,0,0],'bonds':[[0,1,'SINGLE'],[0,2,'SINGLE']]}}
  p={'engine':'rdkit','task':'optimize_geometry','structure':water,'forcefield':'MMFF94'};j=self.complete(p);self.assertEqual(j['status'],'completed',j);r=j['result'];self.assertGreater(r['initial_energy'],r['energy']);self.assertNotEqual(r['atoms'],water['atoms']);self.assertTrue(r['converged']);self.assertEqual(r['topology'],water['topology'])
  p.update(task='scan',atom_a=1,atom_b=0,scan_start=.8,scan_end=1.5,scan_points=5);j=self.complete(p);self.assertEqual(j['status'],'completed',j);r=j['result'];self.assertEqual(len(r['scan']),5);self.assertAlmostEqual(r['scan'][0]['distance_A'],.8);self.assertAlmostEqual(r['scan'][-1]['distance_A'],1.5);self.assertGreater(r['scan'][-1]['energy_kcal_mol'],r['scan'][1]['energy_kcal_mol']);self.assertNotIn('converged',r)
  # Rebuild each geometry independently to check scanned values and units.
  from rdkit import Chem
  from rdkit.Chem import AllChem
  for point in r['scan']:
   m=Chem.AddHs(Chem.MolFromSmiles('O'));conf=Chem.Conformer(3);conf.SetAtomPosition(0,(0,0,0));conf.SetAtomPosition(1,(point['distance_A'],0,0));conf.SetAtomPosition(2,(0,1,0));m.AddConformer(conf);f=AllChem.MMFFGetMoleculeForceField(m,AllChem.MMFFGetMoleculeProperties(m));self.assertAlmostEqual(f.CalcEnergy(),point['energy_kcal_mol'],places=7)
  print('ACTUAL RDKit rigid scan',r['scan'])
 def test_periodic_self_image_and_invalid_topology(self):
  with self.assertRaises(ValueError):validate({'engine':'ase','task':'energy','structure':{'B':[[.2,0,0],[0,2,0],[0,0,2]],'sites':[{'s':'Cu','f':[0,0,0]}]}})
  for top in [None,{'charges':[0,0],'bonds':[[0,0,'SINGLE']]},{'charges':[0,0],'bonds':[[0,1,'SINGLE'],[1,0,'SINGLE']]}]:
   with self.assertRaises(ValueError):validate({'engine':'rdkit','task':'optimize_geometry','structure':{**H2,'topology':top}})
 def test_config_failure_status(self):
  from unittest.mock import patch
  with patch.dict(os.environ,{'MATIVEO_ENGINE_CONFIG':'/nonexistent-mativeo-config.json'}):
   self.assertEqual(self.c.get('/api/simulation/engines',headers=H).status_code,503)
   self.assertEqual(self.c.post('/api/simulation/jobs',headers=H,json={'engine':'rdkit','task':'conformer','smiles':'CCO'}).status_code,503)
 def test_parsing(self):
  self.assertAlmostEqual(last(r'^\s*!\s*total energy\s*=\s*'+F,'! total energy = -1.0D+01 Ry'),-10);self.assertAlmostEqual(last(r'FINAL SINGLE POINT ENERGY\s+'+F,'FINAL SINGLE POINT ENERGY -75.0'),-75)
if __name__=='__main__':unittest.main(verbosity=2)
