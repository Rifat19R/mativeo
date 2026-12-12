# MATIVEO — design-system frontend

Current frontend: see [redesign.md](redesign.md) for the design system, change log, validation and limitations. Build with `python scripts/build.py` (edit `source/`, not `index.html`). Scientific scope and engine status below are unchanged.

---

# MLIP Molecular Dynamics update

See [../ml-molecular-dynamics.md](../ml-molecular-dynamics.md) for new MACE/CHGNet MD, model registration, uncertainty and local qualification. Actual MACE/CHGNet execution remains unverified. Existing instructions below are inherited from MATIVEO-MD.

# MATIVEO — Molecular Dynamics edition

**Current release:** [../molecular-dynamics.md](../molecular-dynamics.md) · [md-audit.md](md-audit.md) · [release-status.json](../validation/release-status.json). Targeted tests passed; LAMMPS and OpenMM runtime qualification remains pending. Start `python server.py` and use Molecular dynamics from either scientific workspace. Offline HTML can view ordinary XYZ trajectories.

---

# Historical MATIVEO Final documentation

**Targeted correction tests passed. Full production and scientific acceptance remain NOT QUALIFIED.** See [final-audit.md](final-audit.md), [release-status.json](../validation/release-status.json) and [../engine-setup.md](../engine-setup.md).

## Start here

- Offline: open `index.html` in a modern browser. Choose Computational Materials Science or Computational Chemistry; switch any time. Geometry editing, educational models and workflow planning work offline.
- Real local calculations (Linux/WSL, from this directory):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt rdkit
python server.py
```

Open http://127.0.0.1:8765. Do not expose the service to public internet. See ../engine-setup.md for optional engines and operator configuration; do not install all engines in an existing research environment blindly.

Chemistry: open Molecular laboratory → Measure or Edit geometry. Select atoms; Apply edit changes atom A only. Undo restores the previous model. Optimize / scan opens the Simulation Laboratory with current geometry; RDKit optimization and rigid distance scan require explicit valid chemical topology. A manually modified atom count or schematic bond graph invalidates that topology. For a new molecule, generate a conformer from SMILES. The workflow guidance is an editable draft, not scientific validation. Use the configured single-task handoff only for a supported engine/task.

## Historical feature descriptions

The following retained documentation describes earlier architecture and limitations at the indicated versions. For current capability and acceptance, the Final audit above supersedes historical statements.

---

# MATIVEO 12 — Two scientific workspaces

Independent interactive materials science platform. This update extends v10.2, retaining its offline lessons, research pathways, scientific plots, 3D studio, calculator and light/dark themes. The new modules are **Material Explorer**, **Material Designer** and **Workflow Architect**. This is a tested local MVP, not a production-qualified research engine.

## 0. Workspace selection (new in v12)

The initial page offers **Computational Materials Science** and **Computational Chemistry**. Choose one; the other domain’s content is hidden. The header Workspace selector can switch directly or return to the chooser. A Switch workspace button in material dialogs closes the dialog and returns to the chooser. The MATIVEO logo returns to the active workspace. No permanent account setting is required. Shared theme and developer profile are available in both domains. Materials audio/settings remain in Materials Science.

Materials Science retains the v11 curriculum, research game, material search/design and workflow editor. Chemistry is a separate introductory workspace with five illustrative molecule presets (H₂, H₂O, CO₂, NH₃, CH₄), local single-frame XYZ import/export (1–500 atoms, Cartesian Å), 3D rotation/pan/zoom and distance/angle measurement, a live synthetic reaction-energy graph, and three molecular planning templates (geometry/frequencies, single-point energy, reaction/transition state). Charge–multiplicity parity and required text fields are checked, but no quantum chemistry calculation is executed. XYZ import displays atomic coordinates without inferring bond order or bonding. Preset and manually edited geometries are unvalidated; actual optimization results are labeled separately. Chemistry has no new online molecular database, orbital solver, MD or graded campaign.

Switching preserves chemistry inputs and the existing in-memory materials workflow state during the current open page session. Materials learning progress retains the existing storage behavior. Closing/reloading may lose unsaved research drafts: export the material, molecule or workflow first. The chemistry plan is JSON export only; the molecule can be re-imported from XYZ. No cloud persistence is implemented.

`python tests/test_domains.py` tests the two workspaces, switching, chemistry interaction and theme; `node tests/test_chemistry_model.js` checks molecular geometry, XYZ, electron count and energy equations. The previous browser tests have only been updated to enter Materials Science through the new chooser. Fresh reports are in the release root; v11 historical reports are under `evidence/v11/`.

## 1. Open the offline version

Open `index.html` in a modern browser. No installation or API key is needed for lessons, the existing ideal crystal/slab laboratories, offline prototypes, custom geometry edits, local MATIVEO structure JSON import, workflow planning or export. Online search and general CIF/POSCAR parsing require the gateway described below.

## 2. Enable database search (local computer, Python 3.11/3.12 recommended)

Extract the whole ZIP. Open a terminal in the `Mativeo12` directory. For Linux/WSL:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
# Optional: general CIF/POSCAR import and standard-cell/slab transformations
python -m pip install -r requirements/geometry.txt
# Optional for Materials Project; COD does not require this key.
read -rs -p 'Materials Project API key: ' MP_API_KEY; echo
export MP_API_KEY
python server.py
```

For Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
# Optional geometry dependency:
.venv\Scripts\python.exe -m pip install -r requirements/geometry.txt
# Optional: enter your MP key locally, without embedding it in the HTML.
$secret = Read-Host 'Materials Project API key' -AsSecureString
$env:MP_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
.venv\Scripts\python.exe server.py
```

Open **http://127.0.0.1:8765** in the browser. Use `http://127.0.0.1:8765/api/status` to check gateway, MP key presence, and optional pymatgen availability. Stop the server with Ctrl+C. Obtain an MP key from your Materials Project account (https://docs.materialsproject.org/downloading-data/using-the-api/getting-started). Never place a key in the HTML or shared project files. Remove the environment variable after use if desired (`unset MP_API_KEY` or `Remove-Item Env:MP_API_KEY`). Live jobs are available through the separate Simulation Laboratory when a supported local engine is installed.

The gateway binds to loopback only. It is not designed for internet-facing deployment or multi-user credentials. No provider credentials or data are bundled. Online requests go to the selected provider; local imports stay on your machine. Provider terms and rate limits still apply. No persistent online cache, cross-provider merge, or redistributable database dump is implemented.

## 3. Material Explorer and Designer

Open **Material explorer** on the homepage. Use formula, database ID, or the existing periodic table's multi-select mode (exact chemical system). Search results are limited to 12 per page. The source record determines structure, not the formula alone. Unsupported disordered, partial-occupancy or non-3D COD records are omitted and counted. For formula search, simple integer compositions, nested parentheses and Unicode subscripts are supported by the frontend; charges, hydrates, fractional occupancies and isotope notation are not.

- MP adapter: summary endpoint with structure and selected reported energy, band gap, density, symmetry and magnetic fields. Missing values remain unavailable.
- COD adapter: OPTIMADE ordered structural data, DOI and limited reference metadata when supplied. No invented band gaps or formation energies.
- Offline: choose an explicitly ideal prototype or reopen a MATIVEO JSON structure file. The ideal models are NOT retrieved database records.
- Designer: rotate/pan/zoom, atom hover, species legend, inspect coordinates, construct independently sized supercells, create vacancies, substitute species, move fractional positions, undo and reset. Maximum 4096 unique atoms, 128 repeats per axis and 50 edit operations per session.
- Optional backend: general ordered CIF/POSCAR import, pymatgen primitive/conventional standardization and slab terminations (three signed indices, each −8 to +8; min slab thickness 2–40 Å, vacuum 3–40 Å, input at most 128 sites). Indices refer to the supplied cell. Returned terminations are candidates, not relaxed or physical stability predictions. This optional path is implemented but was not runtime-qualified in the build environment.
- Exports: geometry JSON with provenance/operations, P1 CIF (explicit sites; no claim of true P1 symmetry), POSCAR, and QE geometry cards. Geometry-only exports do not include converged computational parameters.

Reference properties stay associated with the original record. Any geometry modification marks the candidate unvalidated; imported formation energy/band gap are reference-only, never recalculated for the modified structure. Cell volume, atom count and cell-average mass density are geometric calculations; slab density includes vacuum. Atomic coordinates are wrapped into the periodic cell. No energy minimization, symmetry inference in the offline editor, or physical clash check is performed.

## 4. Workflow Architect

Open **Scientific workflow architect** directly or use **Use in workflow** from a selected material. Four templates: DFT, MLIP, Active learning, ML. Add, remove, reorder and connect nodes; configure each selected node. The validation engine checks upstream artifact types, missing/forward dependencies, duplicate IDs and required parameter text. It does not verify pseudopotential files, calculate convergence, inspect datasets for leakage, calibrate uncertainty or execute models. A complete plan is not an execution-ready or scientifically qualified workflow. Active learning describes a conditional retraining gate; there is no automatic loop execution.

Export JSON (including attached structure and source), Markdown methodology or SVG diagram. Reopen saved JSON plans. Export QE geometry if a structure is attached. No generated runnable Python workflow, complete QE input, HPC submission or training execution is claimed. Save work via exports; research editor state is in memory while the page is open.

## 5. Developer

Md. Rifat Khandaker — Developer · Computational Materials Scientist. Exact portrait and public links extracted from the supplied `Rifat_Science_V12(1).html` only:
- GitHub: https://github.com/Rifat19R
- ORCID: https://orcid.org/0000-0003-0520-4654
- LinkedIn: https://www.linkedin.com/in/quantumboy/
- Google Scholar: https://scholar.google.com/citations?user=dp3Vs-QAAAAJ&hl=en

## 6. Rebuild and validation

`python scripts/build.py` regenerates the standalone HTML from `source/`. Runtime dependencies are listed separately from optional geometry requirements. Tested gateway versions: Python environment with FastAPI 0.128.2, Uvicorn 0.48.0, httpx 0.28.1, NumPy 2.3.5. Browser tests require Playwright and Chromium (`/usr/bin/chromium` in the build environment). For gateway tests install pytest and run `pytest -q tests/test_gateway.py`. Run `node tests/test_research_model.js`, `node test_v10_models.js`, `node test_workbench_models.js`, `node test_calculation.js`, and `node test_atlas_models.js` for numerical regression. Browser scripts: `python tests/test_browser.py`, `python tests/test_browser_provider.py`. The provider fixture test uses synthetic data only, not public material data. In the restricted build environment native navigation was blocked, so the fixture test bypassed only the protocol guard in its injected test HTML and mocked fetch; shipped HTML remains unchanged.

See `release-status.json` for current checks and limitations. The `evidence/` directory contains historical v10.2 reports, not claims of fresh full validation. Live COD failed DNS resolution in the build environment; MP key absent; pymatgen unavailable and dependency installation failed. Full production acceptance is NOT qualified. Native browser persistence, live provider schema behavior and complete historical game regression remain unqualified.
