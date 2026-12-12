# MATIVEO: local check → GitHub → Hugging Face

Follow the steps in order. Each step ends with a check; continue only when it passes.

## 0. Folder

The repository goes in `D:\Rifat_kh\Website\mativeo`. In WSL that folder is:

```bash
cd /mnt/d/Rifat_kh/Website/mativeo
```

The Python environment lives in your WSL home (`~/.venvs/mativeo`), **not on D:**. PyTorch installs on `/mnt/d` are very slow and can break.

## 1. Local engines (WSL)

Install uv (a fast Python installer that also fetches Python 3.12):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

```bash
source ~/.local/bin/env
```

Create the environment:

```bash
uv venv ~/.venvs/mativeo --python 3.12
```

```bash
source ~/.venvs/mativeo/bin/activate
```

Install CPU PyTorch, then the pinned engines (about 1–2 GB):

```bash
uv pip install torch==2.13.0 --index-url https://download.pytorch.org/whl/cpu
```

```bash
uv pip install -r requirements-deploy.txt
```

Download the MACE-MP small model and write the engine config:

```bash
python -c "from mace.calculators import mace_mp; mace_mp(model='small', device='cpu')"
```

```bash
python deploy/make_engine_config.py
```

```bash
export MATIVEO_ENGINE_CONFIG="$PWD/engine-config.local.json"
```

Start the server and leave it running:

```bash
python server.py
```

**Check A (automatic).** Open a second WSL terminal and run:

```bash
cd /mnt/d/Rifat_kh/Website/mativeo && source ~/.venvs/mativeo/bin/activate && python deploy/check_engines.py
```

All five lines must say `PASS`. Expected values:
- RDKit ethanol: ≈ −1.34 kcal/mol
- CHGNet Cu: −16.33 eV
- MACE Cu: −16.36 eV

**Check B (by hand).** Open http://127.0.0.1:8765 in Windows Chrome:
- Open Chemistry → Simulate → Run calculation
- Open Materials Science → Simulate → choose CHGNet, then MACE → Run calculation

Every time you open a new terminal, run `source ~/.venvs/mativeo/bin/activate` and the `export MATIVEO_ENGINE_CONFIG=...` line again before `python server.py`.

## 2. GitHub

1. On github.com, create a new **empty** repository named `mativeo` (no README, no .gitignore, no licence).
2. Push from WSL (replace `YOUR-GITHUB-USERNAME`):

```bash
git init -b main
```

```bash
git add -A
```

```bash
git commit -m "MATIVEO with public demo mode and Hugging Face deployment"
```

```bash
git remote add origin https://github.com/YOUR-GITHUB-USERNAME/mativeo.git
```

```bash
git push -u origin main
```

If Git asks for a password, use a GitHub personal access token, not your account password.

**Check:** on GitHub, the **Actions** tab shows the `tests` workflow turning green within about 5 minutes.

## 3. Hugging Face Space (free)

1. Create the Space at huggingface.co/new-space:
   - **Owner** your account, **Space name** `mativeo`
   - **SDK:** **Gradio → Blank**
   - **Hardware:** **ZeroGPU (Free)**
   - **Storage Bucket:** off
   - **Visibility:** Public

   Create it. The header of `README.md` sets everything else on the first deploy.
2. Go to huggingface.co → **Settings → Access Tokens → Create new token**. Choose type **Write** and copy the token. Never paste it into chat or code.
3. Save the token and the Space name in GitHub, from the repository folder:

```bash
gh secret set HF_TOKEN
```

Paste the token at the prompt with right-click or Ctrl+Shift+V, then press Enter.

```bash
gh variable set HF_SPACE --body "YOUR-HF-USERNAME/mativeo"
```

4. Deploy. Pushing to `main` runs the tests, then deploys. To deploy now:

```bash
gh workflow run "deploy to Hugging Face Space"
```

```bash
gh run watch
```

**Check:** the Space page shows **Building**, then **Running**. The first build takes about 15–20 minutes. Then:

```bash
~/.venvs/mativeo/bin/python deploy/check_engines.py --url https://YOUR-HF-USERNAME-mativeo.hf.space
```

All five lines must say `PASS`. This runs on Hugging Face's computer, not yours.

## 4. Connect the portfolio

Send the Space URL (`https://YOUR-HF-USERNAME-mativeo.hf.space`). The portfolio's MATIVEO button will open it, with the live engines.

## Troubleshooting

- **`check_engines.py` says the server is not reachable:** the server is not running in the other terminal, or it is running from another folder.
- **MACE says `SKIP … Configure trusted local model checkpoint`:** run the `make_engine_config.py` and `export` lines again, then restart the server.
- **`port 8765 already in use`:** NEBwalk or an old MATIVEO is still running. Stop it with Ctrl+C.
- **The Space is "Sleeping":** free Spaces sleep when unused. The first visitor wakes it, which takes about 30–60 s.
- **The Space page shows `Invalid host header`:** in the Space, go to **Settings → Variables**, add `MATIVEO_ALLOWED_HOSTS` = `*.hf.space,*.huggingface.co`, then restart the Space.
- **The Space shows a ZeroGPU or torch-version error in Logs:** send the last lines of the Space's **Logs** tab; the fix is a one-line change in `requirements.txt` or `README.md`.
- **The Space build fails:** open the Space's **Logs** tab and send the last lines.
