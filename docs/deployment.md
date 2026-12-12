# Deployment

MATIVEO runs in three ways:

| Target | Entry point | Use |
|---|---|---|
| Local computer | `server.py` | Full engine set, private, `127.0.0.1` only |
| Hugging Face Space (free) | `app.py` | Public demo, deployed automatically from GitHub |
| Any container host | `Dockerfile` | Public demo on Docker Spaces, Google Cloud Run or a server |

The public demo always runs with `MATIVEO_PUBLIC=1`: self-contained engines only, per-visitor limits, private jobs.

## 1. Local installation

Use **Python 3.12** (CHGNet has no Python 3.13 wheel). On Windows, use WSL and keep the virtual environment in the Linux home directory: PyTorch installed on `/mnt/c` or `/mnt/d` is slow and can break.

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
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

Open http://127.0.0.1:8765. In a second terminal, from the repository folder:

```bash
python deploy/check_engines.py
```

All five checks must report `PASS`. Reference values: RDKit ethanol ≈ −1.34 kcal/mol, CHGNet Cu −16.33 eV, MACE Cu −16.36 eV.

In every new terminal, activate the environment and repeat the `export MATIVEO_ENGINE_CONFIG=...` line before `python server.py`.

## 2. Hugging Face Space (free tier)

The Space uses the **Gradio SDK on ZeroGPU hardware**. `app.py` serves the complete MATIVEO application at the Space root; the GPU is never used. The front matter of `README.md` configures the Space.

1. **Create the Space** at huggingface.co/new-space: SDK **Gradio → Blank**, hardware **ZeroGPU (Free)**, visibility **Public**.
2. **Create a token.** Hugging Face → Settings → Access Tokens → **Fine-grained**, with write access to this Space only.
3. **Store the token and the Space name in GitHub** (never in code or chat):

   ```bash
   gh secret set HF_TOKEN
   ```

   ```bash
   gh variable set HF_SPACE --body "HF-USERNAME/mativeo"
   ```

4. **Deploy.** Every push to `main` runs [`tests.yml`](../.github/workflows/tests.yml); when it passes, [`deploy-space.yml`](../.github/workflows/deploy-space.yml) pushes the tested commit to the Space. To deploy by hand:

   ```bash
   gh workflow run "deploy to Hugging Face Space" && gh run watch
   ```

5. **Verify.** When the Space shows **Running** (first build: about 15–20 minutes):

   ```bash
   python deploy/check_engines.py --url https://HF-USERNAME-mativeo.hf.space
   ```

## 3. Docker

```bash
docker build -t mativeo .
```

```bash
docker run --rm -p 7860:7860 mativeo
```

The image installs CPU PyTorch, bakes in the MACE-MP small and CHGNet weights, runs as a non-root user and starts the public demo on port 7860. Open http://localhost:7860. For a public host, set `MATIVEO_ALLOWED_HOSTS` to the host name it is served from.

## Embedding in a website

Link to the Space's direct URL (`https://HF-USERNAME-mativeo.hf.space`), not to the `huggingface.co/spaces/...` page. The direct URL passes MATIVEO's same-origin checks.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `check_engines.py`: server not reachable | The server is not running, or runs from another folder. |
| `check_engines.py`: answered with a web page | The Space is building, starting or asleep. Wait for **Running**. |
| MACE `SKIP … checkpoint` | Run the MACE download and `make_engine_config.py`, export the variable, restart. |
| `port 8765 already in use` | Another local server is running. Stop it with Ctrl+C. |
| Space is **Sleeping** | Free Spaces sleep when idle. The next visitor wakes it in about 1–3 minutes. |
| `Invalid host header` | Add the Space variable `MATIVEO_ALLOWED_HOSTS` = `*.hf.space`, then restart the Space. |
| `address already in use` on port 7860 | Gradio SSR started a Node server. `app.py` disables it; keep `ssr_mode=False`. |
| ZeroGPU `torch version` error | Use a ZeroGPU-supported PyTorch version in `requirements.txt` (currently 2.13.0). |
| Build cannot open `requirements-*.txt` | The Space build reads only `requirements.txt`, which must not include other files. |
