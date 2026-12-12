import sys,os,tempfile,json,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from simulation.mlmd import Committee,disagreement,profiles,validate_mlmd,propagate,relax,load_evaluators
from simulation.core import availability,validate,sha
from fastapi.testclient import TestClient
from server import app
H={'X-Mativeo-Local':'1'}
W={'atoms':[{'s':'H','p':[0,0,0]},{'s':'H','p':[.8,0,0]}]}
class MLMD(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=os.getcwd();os.chdir(self.tmp.name)
  members=[]
  for i in range(2):
   p=Path(f'm{i}');p.write_text(f'fixture {i}');members.append({'path':str(p.resolve()),'sha256':sha(p)})
  self.r=dict(engine='mace-md',family='mace-custom',domain='molecule',elements=['H'],members=members,independent_same_target=True,training_reference='fixture only',trusted_and_licensed=True)
  self.cfg={'mlmd_profiles':{'test':self.r}}
  self.p=dict(engine='mace-md',task='dynamics',model='molecule',profile='test',structure=W,charge=0,multiplicity=1,ack_scope=True,uq_threshold=.5,steps=20,stride=5,dt=.25,optimize=False)
 def tearDown(self):os.chdir(self.old);self.tmp.cleanup()
 def q(self,**kw):return validate_mlmd({**self.p,**kw},{'engine':'mace-md','task':'dynamics','threads':1},self.cfg)
 def test_contract(self):
  self.assertEqual(self.q()['steps'],20)
  for kw in [dict(charge=1),dict(multiplicity=3),dict(ack_scope=False),dict(uq_threshold=None),dict(profile='../x'),dict(device='cuda'),dict(steps=21),dict(dt=2),dict(model='periodic'),dict(structure={'atoms':[{'s':'He','p':[0,0,0]},{'s':'H','p':[1,0,0]}]})]:
   with self.subTest(kw=kw),self.assertRaises(ValueError):self.q(**kw)
 def test_profile_compatibility(self):
  for change in [dict(members=[self.r['members'][0]]*2),dict(independent_same_target=False),dict(trusted_and_licensed=False),dict(family='mace-mh'),dict(family='mace-mp')]:
   with self.subTest(change=change),self.assertRaises(ValueError):profiles({'mlmd_profiles':{'test':{**self.r,**change}}},'mace-md')
 def test_single_model(self):
  self.r['members']=self.r['members'][:1]
  with self.assertRaises(ValueError):self.q()
  self.assertIsNone(self.q(ack_no_uq=True)['uq_threshold'])
  c=Committee([lambda p:(0.,np.zeros_like(p))],['H','H'],None);c(np.array([[0.,0,0],[1,0,0]]));self.assertNotIn('uq_max_eV_A',c.latest)
 def test_disagreement(self):
  f=np.array([[[1.,0,0],[0,2,0]],[[-1.,0,0],[0,-2,0]]]);np.testing.assert_allclose(disagreement(f),[1,2]);np.testing.assert_allclose(disagreement(f+12),[1,2]);np.testing.assert_allclose(disagreement(f[:,:,::-1]),[1,2])
 def test_threshold_stop(self):
  p=np.array([[0.,0,0],[1,0,0]]);c=Committee([lambda p:(0.,np.ones_like(p)),lambda p:(0.,-np.ones_like(p))],['H','H'],.1)
  with self.assertRaisesRegex(RuntimeError,'UQ stop'):c(p)
  self.assertTrue(Path('uq-candidate.xyz').is_file());self.assertEqual(json.loads(Path('uq-stop.json').read_text())['atom_index_1based'],1)
 def test_nonfinite(self):
  c=Committee([lambda p:(np.nan,np.zeros_like(p))],['H','H'],None)
  with self.assertRaises(RuntimeError):c(np.array([[0.,0,0],[1,0,0]]))
 def test_integration_and_relax(self):
  q=self.q();p=np.array([[0.,0,0],[.8,0,0]]);ref=np.array([[0.,0,0],[.74,0,0]])
  def harmonic(k):return lambda x:(float(.5*k*np.sum((x-ref)**2)),-k*(x-ref))
  c=Committee([harmonic(1.),harmonic(1.2)],['H','H'],.5);f=propagate(q,p,np.ones(2),c);self.assertEqual(c.count,21);self.assertEqual(len(f),5);self.assertEqual(f[-1]['time_fs'],5);self.assertLess(max(abs(x['total_eV']-f[0]['total_eV']) for x in f),1e-5);self.assertIn('uq_per_atom_eV_A',f[-1]);self.assertEqual(f[0]['msd_A2'],0)
  z,log=relax(p,c,{**q,'fmax':.01,'opt_steps':100});self.assertLessEqual(log[-1]['fmax_eV_A'],.01);self.assertLess(np.linalg.norm(z-ref),np.linalg.norm(p-ref))
 def test_gate_at_unsampled_step(self):
  q=self.q();n=[0];p=np.array([[0.,0,0],[.8,0,0]])
  def a(x):n[0]+=1;return 0.,np.ones_like(x) if n[0]==3 else np.zeros_like(x)
  c=Committee([a,lambda x:(0.,np.zeros_like(x))],['H','H'],.1)
  with self.assertRaisesRegex(RuntimeError,'UQ stop'):propagate(q,p,np.ones(2),c)
  self.assertEqual(json.loads(Path('uq-stop.json').read_text())['step'],2)
 def test_periodic_cell(self):
  r={**self.r,'engine':'chgnet-md','family':'chgnet','domain':'periodic','elements':['Si']};cfg={'mlmd_profiles':{'test':r}};s={'B':[[4,0,0],[1,4,0],[0,0,5]],'sites':[{'s':'Si','f':[.99,.1,.1]},{'s':'Si','f':[.5,.5,.5]}]};q=validate_mlmd({**self.p,'model':'periodic','structure':s},{'engine':'chgnet-md','task':'dynamics','threads':1},cfg);p=np.array([a['p'] for a in q['structure']['atoms']]);c=Committee([lambda x:(0.,np.zeros_like(x))]*2,['Si','Si'],.5);fs=propagate(q,p,np.ones(2),c);frac=np.array(fs[-1]['positions_A'])@np.linalg.inv(s['B']);self.assertTrue(((frac>=-1e-12)&(frac<1+1e-12)).all())
 def test_gateway_missing_config(self):
  with patch.dict(os.environ,{'MATIVEO_ENGINE_CONFIG':''}):
   c=TestClient(app);r=c.get('/api/simulation/engines',headers=H);self.assertEqual(r.status_code,200);self.assertFalse(next(x for x in r.json()['engines'] if x['id']=='mace-md')['available']);self.assertEqual(c.post('/api/simulation/jobs',json=self.p,headers=H).status_code,400)
if __name__=='__main__':unittest.main(verbosity=2)
