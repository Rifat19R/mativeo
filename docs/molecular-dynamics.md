# MATIVEO — Molecular Dynamics update

This is a focused extension of the exact MATIVEO-Final.zip release. All previous learning, design, workflow and simulation modules remain in place. It adds a dedicated Molecular Dynamics dialog, linked from Computational Chemistry, the header in either workspace, and the Materials Workbench Surface Builder. The Surface Builder link opens a separate ideal argon tracer model; it does not silently apply an Ar force field to the selected material.

## Start

From the extracted `MativeoMD` directory in Linux/WSL:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt rdkit
python server.py
```

Open `http://127.0.0.1:8765`. Select Computational Chemistry → Molecular dynamics. For the selected molecule, use RDKit forces + NumPy. For LAMMPS choose the argon bulk, cluster or surface model. The offline HTML supports XYZ trajectory inspection but cannot submit Python/engine calculations.

## LAMMPS / OpenMM

For Ubuntu/WSL, if available in your configured Ubuntu repositories:

```bash
sudo apt update
sudo apt install lammps
command -v lmp
```

Alternatively install a supported LAMMPS distribution and configure the actual executable path. No executable is bundled. If the executable is not called `lmp`, create a local `engine-config.json` containing, for example, `{"executables":{"lammps":"/usr/bin/lmp"}}` with the actual path, then `export MATIVEO_ENGINE_CONFIG="$PWD/engine-config.json"` before starting the server. Existing engine configurations can be retained. Do not put secrets or proprietary engine files in public project files.

Optional OpenMM in the same virtual environment: `python -m pip install openmm` (or use an independently tested compatible environment). Restart the server or refresh detection. LAMMPS and OpenMM are not installed or execution-qualified in the build environment. No automatic substitute is used. Choose NumPy reference MD explicitly if desired. Run `python scripts/qualify_md.py` locally to perform three bounded NVE comparison cases per LJ engine. Its nonzero exit status when an engine is unavailable is intentional. Passing these short NVE cases does not qualify all temperatures, timesteps, ensembles, force fields or engine versions. NVT/Langevin still needs its own statistical validation.

## Model contract

| Model | Engines | Physical scope |
|---|---|---|
| Periodic bulk | LAMMPS, OpenMM, NumPy | 125 Ar sites on initial simple cubic grid, cubic fixed box, shifted LJ cutoff 2.5 sigma |
| Cluster | Same | 8 Ar atoms, nonperiodic; fixed enclosing box in LAMMPS |
| Surface tracer | Same | 50 frozen ideal Ar substrate atoms in two layers, one mobile Ar tracer; periodic x/y/z with vacuum; no chemical bonds or actual catalyst |
| Current molecule | RDKit + NumPy | One connected nonradical explicit-topology molecule, up to 64 atoms, MMFF94 or UFF forces; fixed chemical topology |

NVE velocity-Verlet; stochastic Langevin option (BAOAB for the NumPy/custom OpenMM integrator; LAMMPS fix langevin + fix nve, not identical stochastic trajectories). Initial velocities are seeded and rescaled for 3N mobile degrees of freedom, with no COM removal. Energies are in eV, positions in Å, timestep in fs, temperature in K. For LAMMPS `units metal`, timesteps are converted to ps and velocities to Å/ps. OpenMM conversion uses kJ/mol and nm internally. The LAMMPS and OpenMM saved potential energies are checked against the explicit LJ reference; this is a consistency check, not independent force-field validation.

The observable MSD is the mobile-atom mean squared displacement from the initial unwrapped positions, in the lab frame. The XY projection and tracer height above the top frozen layer are additionally available for the surface model. No diffusion coefficient is inferred from these short runs. Energy change per mobile atom is reported as a diagnostic for NVE only; the shifted-cutoff LJ force is discontinuous at the cutoff, so finite-step drift may arise. A real scientific investigation requires timestep, cutoff, finite-size, ensemble and force-field qualification. Surface isolation check is at saved frames for external engines, not a guarantee between frames. The surface model does not describe chemisorption, bond breaking, or real surface diffusion barriers.

Limits: 10–5000 integration steps, timestep 0.05–5 fs for LJ / 0.05–0.5 fs for molecular force fields, maximum 201 saved frames including step zero; steps must divide by sampling stride. Temperature 1–500 K. Jobs share the existing local single-active-job gateway (600 s, bounded disk). The code is not a public multiuser sandbox.

## Outputs

- `trajectory.xyz`: computed unwrapped coordinates with step/time comments, multi-frame XYZ.
- `md-observables.csv`: actual sampled potential, kinetic, total energy, temperature, time, MSD, and surface tracer data as applicable.
- `result.json`: model, engine version, settings, wrapped/unwrapped trajectory, and diagnostics.
- `request.json`, `normalized.json`, `status.json`, `worker.log`: job provenance.
- For LAMMPS: `lammps.in`, `argon.data`, `lammps.out`, `trajectory.lammpstrj`. LAMMPS input is generated from validated parameters; no arbitrary input-script execution is exposed via the browser.

General water, biomolecular, polymer, electrolyte, catalytic and reactive MD require a specifically parameterized external force field or other qualified engine workflow. Run those externally and import an ordinary multi-frame XYZ with chemical symbols in column 1 and Cartesian Å in columns 2–4. The viewer does not invent energies, temperature, times, PBC, atom identities or bond topology. For LAMMPS, an operator may configure an XYZ dump with `dump_modify ... element ...` mapped to the actual atom types. The importer accepts at most 201 frames, 256 atoms/frame, 5 MB, constant atom order and species; it does not parse arbitrary LAMMPS data or dump files directly. Raw MD results are held in the server's runs directory; the frontend's recent jobs are session-local. Download/archive evidence before restarting.

## Tests and review

- `md-validation.txt` — nine new backend test methods, including analytic LJ energy, finite-difference force, Newton's third law, periodic translation, NVE, seeded Langevin, bad input, fixture parser and actual gateway subprocess; water MMFF94 and UFF checks.
- `md-browser-validation.json` — nine actual browser flows against a real FastAPI TestClient/subprocess; test-only bridge and mock storage, not native HTTP navigation.
- `md-simulation-regression.txt`, `md-gateway-regression.txt`, `md-inherited-models.txt`, `final-browser-validation.json` — fresh inherited regressions.
- `md-local-qualification.json` — actual NumPy cases passed; LAMMPS/OpenMM unavailable, full comparison not qualified.
- `evidence/md-real/` — four actual small NVE computations and raw trajectory/observable results.

See `history/md-audit.md` for identified defects, corrections and remaining boundaries. Do not treat previous release reports as current acceptance for the new engines. Current status is `release-status.json`.

References: https://docs.lammps.org/fix_nve.html ; https://docs.lammps.org/fix_langevin.html ; https://docs.lammps.org/dump.html ; https://docs.lammps.org/compute_msd.html ; https://docs.openmm.org/latest/userguide/theory/04_integrators.html .
