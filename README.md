---
title: MATIVEO
emoji: ⚛️
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 6.33.0
app_file: app.py
python_version: "3.12"
pinned: false
license: mit
short_description: Interactive computational materials & chemistry laboratory
---

<div align="center">

# MATIVEO

**An interactive laboratory for computational materials science and computational chemistry.**

Build structures, explore them in 3D, and run real calculations with RDKit, ASE, pymatgen, CHGNet and MACE from the browser.

[![Live demo](https://huggingface.co/datasets/huggingface/badges/resolve/main/open-in-hf-spaces-sm.svg)](https://rifatkh19r-mativeo.hf.space)
[![tests](https://github.com/Rifat19R/mativeo/actions/workflows/tests.yml/badge.svg)](https://github.com/Rifat19R/mativeo/actions/workflows/tests.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB)
[![License: MIT](https://img.shields.io/badge/license-MIT-2E7D6B)](LICENSE)

**[Open the live demo →](https://rifatkh19r-mativeo.hf.space)**

</div>

---

## Overview

MATIVEO brings the computational-science workflow into one web interface: **build** a crystal, slab or molecule, **inspect** it in 3D, **compute** with a real engine, and **read** the result with its method and provenance attached.

It has two workspaces:

| Workspace | What you can do |
|---|---|
| **Computational Materials Science** | Build crystals, supercells and surfaces; explore and design materials; check symmetry; compute energies with EMT, CHGNet and MACE; run molecular dynamics |
| **Computational Chemistry** | Generate conformers from SMILES; edit and measure molecular geometry; optimize with MMFF94/UFF; scan bonds; run molecular dynamics |

Both workspaces also offer guided lessons, research pathways, a workflow planner, XYZ import/export and light/dark themes.

> **Scientific scope.** Every result is a model prediction from a force field or a machine-learned interatomic potential. None of them is DFT. Each result states its method so it is never mistaken for a reference calculation.

## Engines

| Engine | Domain | Tasks | Live demo | Local |
|---|---|---|:---:|:---:|
| **RDKit** | Chemistry | Conformer, geometry optimization (MMFF94/UFF), distance scan | ✅ | ✅ |
| **NumPy reference MD** | Chemistry | Classical molecular dynamics (NVE or Langevin) | ✅ | ✅ |
| **ASE / EMT** | Materials | Energy, optimization for elemental metals | ✅ | ✅ |
| **pymatgen** | Materials | Space group, primitive and standard cells | ✅ | ✅ |
| **CHGNet** | Materials | Pretrained universal-potential energy and forces | ✅ | ✅ |
| **MACE-MP (small)** | Materials | Machine-learned potential energy and forces | ✅ | ✅ |
| PySCF, xTB, ORCA | Chemistry | Quantum-chemistry single points | — | when installed |
| Quantum ESPRESSO, VASP | Materials | Periodic DFT single points | — | when installed and licensed |
| LAMMPS, OpenMM | Both | Reference Lennard–Jones MD | — | when installed |
| MACE / CHGNet MLMD | Both | MD with your own registered checkpoints | — | when configured |

The live demo runs only self-contained engines. Engines that need external programs, licences or large models are available in a local installation. See [docs/engine-setup.md](docs/engine-setup.md).

## Quick start (local)

Requires **Python 3.12** on Linux, WSL or macOS. [uv](https://docs.astral.sh/uv/) is used here; plain `pip` works too.

```bash
git clone https://github.com/Rifat19R/mativeo.git && cd mativeo
```

```bash
uv venv ~/.venvs/mativeo --python 3.12 && source ~/.venvs/mativeo/bin/activate
```

```bash
uv pip install torch==2.13.0 --index-url https://download.pytorch.org/whl/cpu
```

```bash
uv pip install -r requirements/deploy.txt
```

```bash
python -c "from mace.calculators import mace_mp; mace_mp(model='small', device='cpu')"
```

```bash
python deploy/make_engine_config.py && export MATIVEO_ENGINE_CONFIG="$PWD/engine-config.local.json"
```

```bash
python server.py
```

Open **http://127.0.0.1:8765**. To confirm that every engine really computes, run this in a second terminal:

```bash
python deploy/check_engines.py
```

The MACE step downloads the MACE-MP small model once (about 30 MB). Without the server, `index.html` still opens offline for lessons, building and viewing. Calculations need the server.

## Architecture

```
Browser ── index.html (single-page app, built from source/)
   │  same-origin JSON API
   ▼
server.py (FastAPI) ── structure search, provenance, security checks
   │
   ▼
simulation/gateway.py ── validates each job, queues it, enforces limits
   │  one isolated subprocess per job
   ▼
simulation/worker.py ── RDKit · ASE · pymatgen · CHGNet · MACE · NumPy MD · optional engines
```

Each job runs in its own working directory with a time limit. Its inputs, outputs, log and SHA-256 hashes are kept with the result.

## Repository layout

```
mativeo/
├── app.py               Hugging Face Space entry point (public demo)
├── server.py            Local web server  →  http://127.0.0.1:8765
├── index.html           Built web app (generated; edit source/ instead)
├── requirements.txt     Pinned dependencies for the Hugging Face build
├── Dockerfile           Container image of the public demo
├── simulation/          Job gateway, engine adapters, MD and MLMD integrators
├── source/              Front-end sources (HTML, CSS, JavaScript)
├── scripts/             Build and engine-qualification tools
├── deploy/              Deployment helpers and the live engine check
├── requirements/        Dependency sets: deploy, engine groups, geometry
├── tests/               Backend, browser and numerical-model tests
├── examples/            Example MD inputs and engine configuration
└── docs/                Guides, design history and validation records
```

## Deployment

The public demo is a free Hugging Face Space (Gradio SDK, ZeroGPU hardware). MATIVEO computes on CPU only.

1. A push to `main` runs the test workflow.
2. When the tests pass, [`deploy-space.yml`](.github/workflows/deploy-space.yml) pushes the same commit to the Space.

The `Dockerfile` builds the same demo for any container host, such as Google Cloud Run or a Docker Space. Full instructions are in [docs/deployment.md](docs/deployment.md).

## Testing

```bash
uv pip install pytest && python -m pytest -q tests/test_public_mode.py tests/test_gateway.py tests/test_simulation.py tests/test_dynamics.py tests/test_mlmd.py
```

These backend tests run in CI on every push. Browser tests (`tests/test_*browser*.py`, Playwright) and numerical-model tests (`node tests/<name>.js`) are run locally. Validation records are kept in [`docs/validation/`](docs/validation/).

## Security

- **Local mode.** The server listens on `127.0.0.1` only and answers its own page only.
- **Public demo** (`MATIVEO_PUBLIC=1`):
  - only allowed hosts and same-origin requests are accepted;
  - only self-contained engines are offered;
  - each job has a 180 s limit, and each visitor has a rate limit;
  - visitors see only their own jobs, and old runs are deleted automatically.
- **Inputs.** File paths, scripts and executables are never accepted from the browser.

## Privacy

The public demo counts page views and which engine each calculation used, with [GoatCounter](https://www.goatcounter.com): no cookies, no IP addresses stored, no structures, inputs or results. Counting runs only on `*.hf.space`; local and offline use send nothing. See [`source/analytics.js`](source/analytics.js).

## Documentation

| Guide | Contents |
|---|---|
| [Engine setup](docs/engine-setup.md) | Installing and configuring each engine |
| [Molecular dynamics](docs/molecular-dynamics.md) | NumPy, LAMMPS and OpenMM dynamics |
| [ML molecular dynamics](docs/ml-molecular-dynamics.md) | MACE / CHGNet MD and checkpoint registration |
| [Deployment](docs/deployment.md) | Hugging Face, Docker and troubleshooting |
| [Data sources](docs/data-sources.md) · [Element-data licence](docs/element-data-license.md) | Origin and licences of bundled data |
| [Release history](docs/history/release-history.md) | Earlier versions, design notes and audits |

## License

Released under the [MIT License](LICENSE). Bundled element data keep their own licence: see [docs/element-data-license.md](docs/element-data-license.md).

Security problems: please report them privately as described in the [security policy](.github/SECURITY.md).

## Author

**Md. Rifat Khandaker** · [GitHub @Rifat19R](https://github.com/Rifat19R)

MATIVEO builds on RDKit, ASE, pymatgen, CHGNet, MACE, PyTorch, NumPy and FastAPI. Please cite those projects when you publish results obtained with them.
