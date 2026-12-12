import unittest, tempfile, os, sys, time, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from simulation.core import validate, availability
from simulation.dynamics import build_lj,lj_eval,initial_velocity,integrate,parse_lammps,lammps_input,molecular,run_md,K,M
from simulation import gateway
from fastapi.testclient import TestClient
from server import app
H={'X-Mativeo-Local':'1'}
WATER={'atoms':[{'s':'O','p':[0,0,0]},{'s':'H','p':[.958,0,0]},{'s':'H','p':[-.240,.927,0]}],'topology':{'charges':[0,0,0],'bonds':[[0,1,'SINGLE'],[0,2,'SINGLE']]}}
def q(**kw):return validate({'engine':'numpy-md','task':'dynamics','model':'cluster','steps':100,'stride':10,**kw})
def model(v):
 p,b,f,pbc,c=build_lj(v);m=np.full(len(p),39.948);ef=lambda x:lj_eval(x,b,pbc,v['epsilon'],v['sigma'],c);return p,b,f,pbc,c,m,ef
class MD(unittest.TestCase):
 def test_gradient_and_newton(self):
  v=q();p,b,f,pbc,c,m,ef=model(v);e,forces=ef(p);self.assertTrue(np.allclose(forces.sum(0),0,atol=1e-12));dx=1e-5
  a=p.copy();z=p.copy();a[0,0]+=dx;z[0,0]-=dx;self.assertAlmostEqual(forces[0,0],-(ef(a)[0]-ef(z)[0])/(2*dx),places=8)
 def test_pair_energy(self):
  v=q();s=v['sigma'];r=2**(1/6)*s;rc=2.5*s;e,f=lj_eval(np.array([[0.,0,0],[r,0,0]]),None,False,v['epsilon'],s,rc);self.assertAlmostEqual(e,-v['epsilon']-4*v['epsilon']*((s/rc)**12-(s/rc)**6),places=12);self.assertLess(np.max(abs(f)),1e-12)
 def test_periodic_translation(self):
  v=q(model='bulk');p,b,f,pbc,c,m,ef=model(v);e,F=ef(p);p[0]+=b*np.array([2,-3,1]);e2,F2=ef(p);self.assertAlmostEqual(e,e2,places=10);np.testing.assert_allclose(F,F2,atol=1e-10)
 def test_nve(self):
  for name in ['bulk','surface','cluster']:
   v=q(model=name);p,b,f,pbc,c,m,ef=model(v);fs=integrate(v,p,m,f,ef,b,pbc);self.assertEqual(len(fs),11);self.assertAlmostEqual(fs[0]['temperature_K'],80,places=9);self.assertEqual(fs[0]['msd_A2'],0);self.assertGreater(fs[-1]['msd_A2'],0);self.assertLess(max(abs(x['total_eV']-fs[0]['total_eV']) for x in fs)/sum(~f),1e-5);np.testing.assert_allclose(np.array(fs[-1]['unwrapped_A'])[f],p[f]);self.assertEqual(fs[-1]['time_fs'],100)
 def test_langevin_repeatability(self):
  v=q(ensemble='Langevin');p,b,f,pbc,c,m,ef=model(v);a=integrate(v,p,m,f,ef,b,pbc);z=integrate(v,p,m,f,ef,b,pbc);self.assertEqual(a,z);self.assertGreater(a[-1]['msd_A2'],0)
 def test_invalid(self):
  for kw in [{'dt':0},{'temperature':float('nan')},{'steps':99},{'stride':1,'steps':500},{'model':'molecule'},{'model':'abc'},{'ensemble':'NPT'},{'seed':False},{'spacing':1}]:
   with self.subTest(kw=kw),self.assertRaises(ValueError):q(**kw)
 def test_lammps_parser_fixture(self):
  # Synthetic serialization of actual NumPy trajectory, tests parser only, NOT LAMMPS runtime.
  v=q(model='surface');p,b,f,pbc,c,m,ef=model(v);fs=integrate(v,p,m,f,ef,b,pbc);data,script=lammps_input(v,p,b,f,pbc,c,initial_velocity(v,m,f)[0]);self.assertIn('fix integrate mobile nve',script);self.assertIn('group fixed id 1:50',script);self.assertIn('pair_modify shift yes',script);self.assertIn('Velocities',data)
  # Use zero velocity fixture (KE not validated against source in parser test).
  log='Step PotEng\n';dump=''
  for a in fs:
   log+=f"{a['step']} {a['potential_eV']:.15g}\n";dump+=f"ITEM: TIMESTEP\n{a['step']}\nITEM: NUMBER OF ATOMS\n{len(p)}\nITEM: BOX BOUNDS pp pp pp\n"+''.join(f'0 {x:.15g}\n' for x in b)+'ITEM: ATOMS id type xu yu zu vx vy vz\n'+''.join(f'{i+1} 1 '+' '.join(str(x) for x in r)+' 0 0 0\n' for i,r in enumerate(a['unwrapped_A']))
  got=parse_lammps(v,log,dump,p,b,f,pbc,m,ef);self.assertEqual(len(got),len(fs));self.assertAlmostEqual(got[-1]['msd_A2'],fs[-1]['msd_A2'],places=10)
  with self.assertRaises(RuntimeError):parse_lammps(v,log.replace('Step PotEng','Step E'),dump,p,b,f,pbc,m,ef)
  with self.assertRaises(RuntimeError):parse_lammps(v,log,dump.replace('ITEM: TIMESTEP\n0','ITEM: TIMESTEP\n1',1),p,b,f,pbc,m,ef)
 def test_rdkit_force_and_nve(self):
  for ff in ['MMFF94','UFF']:
   v=q(engine='rdkit',model='molecule',structure=WATER,forcefield=ff,dt=.1);p,m,s,ef,ver=molecular(v);e,f=ef(p);a=p.copy();b=p.copy();a[1,0]+=1e-5;b[1,0]-=1e-5;self.assertAlmostEqual(f[1,0],-(ef(a)[0]-ef(b)[0])/2e-5,places=5);fs=integrate(v,p,m,np.zeros(len(p),bool),ef,None,False);self.assertLess(max(abs(x['total_eV']-fs[0]['total_eV']) for x in fs)/len(p),1e-4)
 def test_gateway_real_job(self):
  old=gateway.RUNS
  try:
   with tempfile.TemporaryDirectory() as tmp:
    gateway.RUNS=Path(tmp);gateway.JOBS.clear();c=TestClient(app);r=c.post('/api/simulation/jobs',headers=H,json={'engine':'numpy-md','task':'dynamics','model':'surface','steps':100,'stride':10});self.assertEqual(r.status_code,202,r.text);job=r.json()['id']
    for _ in range(150):
     j=c.get('/api/simulation/jobs/'+job,headers=H).json()
     if j['status'] not in gateway.ACTIVE:break
     time.sleep(.1)
    self.assertEqual(j['status'],'completed',j);self.assertEqual(len(j['result']['frames']),11);self.assertEqual(j['result']['mobile_count'],1)
    for name in ['trajectory.xyz','md-observables.csv','result.json']:
     self.assertIn(name,j['artifacts']);self.assertEqual(c.get(f'/api/simulation/jobs/{job}/artifact/{name}',headers=H).status_code,200)
    self.assertEqual(c.get(f'/api/simulation/jobs/{job}/artifact/trajectory.xyz').status_code,403)
  finally:gateway.RUNS=old;gateway.JOBS.clear()
if __name__=='__main__':unittest.main(verbosity=2)
