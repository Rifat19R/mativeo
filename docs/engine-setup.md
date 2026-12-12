> Historical base-release content. For the current MD extension and engine availability, see [molecular-dynamics.md](molecular-dynamics.md) and [history/md-audit.md](history/md-audit.md).

# MATIVEO Final | Local engine integration

**Status: development integration, NOT full scientific qualification.** Twelve engine/utility adapters are implemented. Only RDKit was installed and executed in the build environment. The other eleven are unverified until installed, configured and tested. No proprietary binaries, pseudopotentials or model weights are distributed. The HTML remains usable offline; actual jobs require the local Python gateway. No calculation is faked if an engine is unavailable or fails.

## 1. Start the application (recommended: WSL Linux)

Use a new or compatible Python 3.11/3.12 environment. The gateway itself was tested with Python 3.13.5; the full dependency set was not installed here. Existing working environments may be reused after checking versions. Do not overwrite an active research environment.

```bash
cd /path/to/Mativeo13
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python server.py
```

Open `http://127.0.0.1:8765` in Chrome/Edge. Select a workspace, then **Simulate**. The gateway binds to loopback only. Do not use `--host 0.0.0.0`, a public reverse proxy, or a public hosting service for this local execution API. Windows native use is not qualified; WSL is preferred.

## 2. Install only the engines you need

Stop the gateway before changing dependencies. Install each group separately and run qualification after each addition. Python package version ranges are starting constraints, not a proven lock file. GPU-specific libraries, MPI and model compatibility may require a different environment; this release runs CPU only.

```bash
# Chemistry: initially RDKit only, then the quantum stack.
python -m pip install rdkit
python -m pip install -r requirements/chemistry.txt
# Materials geometry and ASE
python -m pip install -r requirements/materials.txt
# Optional pretrained models (heavy dependencies; install individually)
python -m pip install -r requirements/chgnet.txt
python -m pip install -r requirements/mace.txt
```

Use your existing QE, xTB and LAMMPS binaries or install from the upstream instructions. ORCA and VASP must come from your own authorized installation under applicable licenses. Do not redistribute their software or POTCARs. CHGNet loads its packaged default pretrained checkpoint; MACE requires an administrator-supplied trusted local checkpoint. Check model licensing and training domain before use. Never load an untrusted PyTorch checkpoint.

Copy `examples/engine-config.example.json` to `engine-config.local.json`; remove entries for unavailable engines and replace remaining placeholders with **absolute paths**. For example, if pw.x is on PATH, omit the `qe` entry under `executables` and provide only the UPF mapping. The server will not download potentials or checkpoints. Use a compatible PBE pseudopotential set, correct elemental mapping and validated cutoffs. Example entries are placeholders, not files. QE uses explicit scalar-relativistic/nonmagnetic settings only as appropriate for the chosen potential; spin/SOC and magnetic systems are outside the adapter scope. VASP requires separately licensed elemental PBE POTCARs. xTB and ORCA also depend on their normal program-specific runtime environment (e.g. data paths and MPI where relevant).

```bash
export MATIVEO_ENGINE_CONFIG="$(realpath engine-config.local.json)"
# Optional: keep calculation runs outside the source folder
export MATIVEO_RUNS="$HOME/mativeo-runs"
# Optional, for Materials Project only (not passed to simulation subprocesses)
read -rs -p 'MP API key: ' MP_API_KEY; echo; export MP_API_KEY
python server.py
```

PowerShell equivalents: activate `.venv\Scripts\Activate.ps1`, set `$env:MATIVEO_ENGINE_CONFIG = (Resolve-Path engine-config.local.json).Path`, then `python server.py`. Native Windows binaries are not validated here.

## 3. Supported operations and boundaries

| Adapter | Operation | Build evidence |
|---|---|---|
| RDKit | SMILES, ETKDGv3, explicit H, MMFF94/UFF minimization, XYZ/MOL and geometry handoff | Executed actual engine, repeatability, valid/invalid input checks |
| PySCF | Molecular RHF/UHF or RKS/UKS, HF/PBE/B3LYP, selected basis sets, gradients, MO eigenvalues/occupations, optional geomeTRIC optimization | Code only; runtime unverified |
| xTB | GFN2 molecular single point | Code only |
| ORCA | Molecular HF/PBE/B3LYP single point | Code only; license/configuration required |
| OpenMM | Neutral isolated Ar LJ energy/forces and bounded Langevin MD | Code only; not a biomolecular or general molecular force field |
| ASE | EMT supported elemental metals, energy/forces and fixed-cell relaxation | Code only; not DFT |
| pymatgen | Symmetry and standard primitive/conventional cells | Code only; not solver |
| Quantum ESPRESSO | Nonmagnetic periodic PBE SCF, explicit k mesh and cutoffs | Code only; UPF mapping required |
| CHGNet | CPU pretrained energy/forces on ordered periodic structure | Code only; no model-specific qualification |
| MACE | CPU energy/forces with trusted local model | Code only; checkpoint required |
| LAMMPS | Neutral isolated Ar LJ single point with metal units | Code only; not general potential/MD runner |
| VASP | Nonmagnetic PBE single point; vasprun.xml electronic convergence check | Code only; license/POTCAR required |

The gateway accepts typed, bounded inputs; it does not accept arbitrary scripts, shell commands, custom input decks, raw force-field files or user-selected executable paths. A structure can be transferred from Material Designer or Molecular Laboratory. If no material was selected, a clearly labeled Cu FCC example is used. LJ tasks start with a clearly labeled argon dimer example. Molecular inputs are nonperiodic; solid inputs are fully periodic. PySCF geometry optimization uses geomeTRIC defaults, with a 60-step limit. ASE relaxation is fixed cell. No live bands, DOS, frequency, transition-state, general MD, MLIP training, automated active learning, workflow execution scheduler, GPU compute or HPC submission is implemented. Previous workflow tools remain planning-only. Surface jobs require suitable vacuum and convergence studies; no dipole correction or spin automation is provided.

## 4. Validation and local qualification

```bash
python tests/test_simulation.py
python scripts/qualify_engines.py
```

The first command includes negative tests and runs RDKit if installed. A missing engine is NOT a numerical PASS. The second command runs bounded real examples for all detected engines, records per-engine evidence, and exits nonzero if any engine is unavailable, fails, or lacks an independent reference benchmark. See `qualification-local.json`; results remain in `runs/` (or `MATIVEO_RUNS`). For QE, VASP and model predictions, a finite converged result is only a smoke test; provide an independent reference with identical method/model, structure, pseudopotentials and settings before a scientific acceptance decision. The script intentionally does not certify those engines from a finite number alone. Do not run this suite while an application job is active.

## 5. Data, resource and security limitations

* One active calculation per running server; max 4 requested CPU threads; 10-minute timeout and monitored 250 MB per-job disk threshold. These are convenience limits, not hard OS-level sandbox or memory quotas; a process may exceed limits between checks. Keep the gateway private and run as a normal, nonprivileged user. Use WSL resource controls separately if needed.
* At most 30 run directories before archiving is required. Job history is session-local; raw files remain on disk after restart. Archive your run directory manually. Licensed POTCAR and QE pseudopotential/scratch copies are removed at job termination; hashes remain. Do not share raw licensed files. Sudden machine or server termination may leave orphan processes/files; inspect and clean them locally.
* Result and request files preserve exact method/configuration, structure, raw logs and hashes. External binary provenance depends on your installed binary and raw log. No automated physical accuracy guarantee; inspect convergence and numerical references. The example test cases are intentionally small.
* Existing live MP/COD connectivity and pymatgen runtime remain unqualified. Public platform hosting, authentication, hardened job sandboxing, GPU/HPC resource management and independent scientific review are separate future work.

## Upstream reference documentation

- PySCF: https://pyscf.org/quickstart ; https://pyscf.org/user/scf.html
- RDKit: https://www.rdkit.org/docs/GettingStartedInPython.html
- ASE: https://ase.gitlab.io/ase/ase/calculators/espresso.html
- QE input: https://www.quantum-espresso.org/Doc/INPUT_PW.html
- xTB: https://xtb-docs.readthedocs.io/en/latest/commandline.html
- OpenMM: https://docs.openmm.org/latest/userguide/theory/02_standard_forces.html
- LAMMPS: https://docs.lammps.org/pair_lj.html
- CHGNet: https://github.com/CederGroupHub/chgnet
- MACE: https://github.com/ACEsuit/mace
- pymatgen: https://pymatgen.org/
- ORCA: https://www.faccts.de/docs/orca/
- VASP: https://www.vasp.at/wiki/

## Final correction: RDKit current geometry and rigid scan

Use explicit molecular topology from supported presets or a RDKit conformer, then choose Optimize current geometry or Rigid distance energy scan. XYZ import or schematic connectivity edits alone are insufficient. The scan moves one atom, holds all other coordinates fixed, evaluates actual MMFF94/UFF energy and reports kcal/mol. It is not relaxed PES, DFT or TS search. The result viewer can toggle initial/computed geometry for RDKit optimization. All other engine runtime qualifications remain pending. Operator paths in JSON are resolved relative to the configuration file.
