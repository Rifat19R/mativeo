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
short_description: Interactive computational materials & chemistry laboratory
---

# MATIVEO

An interactive laboratory for computational materials science and computational chemistry. You can build structures, explore them in 3D, and run real calculations with RDKit, ASE, CHGNet and MACE.

**Every result is a model prediction** (force field or machine-learned potential), not DFT. Each result says so and carries its method, files and provenance.

## Two ways to run it

| | Public demo (this Space) | Local (your computer) |
|---|---|---|
| Engines | RDKit, ASE/EMT, pymatgen, CHGNet, MACE-MP small, RDKit+NumPy MD | Same, plus PySCF, xTB, ORCA, QE, LAMMPS, VASP and MLIP-MD if you install or configure them |
| Limits | One job at a time, 180 s per job, per-visitor rate limit, old runs deleted automatically | 600 s per job, runs kept on disk |
| Materials Project search | Off | On with your own `MP_API_KEY` |

## Run locally (Linux / WSL / macOS)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

```bash
uv venv ~/.venvs/mativeo --python 3.12
```

```bash
source ~/.venvs/mativeo/bin/activate
```

```bash
uv pip install torch==2.13.0 --index-url https://download.pytorch.org/whl/cpu
```

```bash
uv pip install -r requirements-deploy.txt
```

```bash
python -c "from mace.calculators import mace_mp; mace_mp(model='small', device='cpu')"
```

```bash
python deploy/make_engine_config.py
```

```bash
export MATIVEO_ENGINE_CONFIG="$PWD/engine-config.local.json"
```

```bash
python server.py
```

Open http://127.0.0.1:8765. In a second terminal, check that every engine really computes:

```bash
python deploy/check_engines.py
```

## Deploy

**Free Hugging Face Space (Gradio SDK, ZeroGPU):**
- `app.py` serves the full MATIVEO app; the header above configures the Space.
- Pushing to GitHub `main` deploys automatically through `.github/workflows/deploy-space.yml`, once the `HF_TOKEN` secret and the `HF_SPACE` variable are set.
- MATIVEO computes on CPU only; the GPU is never used.

**Docker** (paid Hugging Face Docker Space, Google Cloud Run or any server): the `Dockerfile` builds the same public demo on port 7860.

See [DEPLOY.md](DEPLOY.md).

## Tests

```bash
uv pip install pytest
```

```bash
python -m pytest tests/test_public_mode.py tests/test_gateway.py tests/test_simulation.py tests/test_dynamics.py tests/test_mlmd.py
```

## Security model

- **Locally,** the server listens on 127.0.0.1 only and accepts its own page only.
- **In public-demo mode** (`MATIVEO_PUBLIC=1`, set in the `Dockerfile`):
  - only the host allow-list (`MATIVEO_ALLOWED_HOSTS`, default `*.hf.space`) and same-origin requests are accepted;
  - only self-contained engines are offered;
  - no file paths, scripts or executables are ever taken from the browser;
  - each visitor sees only their own jobs.

## Documentation

- Design: [REDESIGN.md](REDESIGN.md)
- Engines: [ENGINE-SETUP.md](ENGINE-SETUP.md)
- Molecular dynamics: [MD-README.md](MD-README.md) and [MLMD-README.md](MLMD-README.md)
- Release history: [README-HISTORY.md](README-HISTORY.md)
- Release status: [release-status.json](release-status.json)

Frontend sources are in `source/`. Rebuild `index.html` with `python build.py`.
