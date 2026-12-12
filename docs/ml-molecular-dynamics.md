# MATIVEO — MLIP Molecular Dynamics edition

This release extends MATIVEO-MD without deleting the existing classical MD or electronic-structure tools. The new MLMD path never invokes DFT, generates DFT labels, trains models, or substitutes another potential. It uses ASE calculator energy/forces and the existing unit convention (eV, Å, fs, amu) with bounded velocity-Verlet (NVE) or BAOAB Langevin propagation. LAMMPS ML-IAP is not integrated in this release. CHGNet is crystal/periodic-only; no arbitrary isolated molecular predictions are implied.

## Local installation (WSL/Linux)

Use the existing compatible ML environment or create an isolated virtual environment. Install one engine at a time; package ranges are not a qualified lockfile. Check your PyTorch/CUDA compatibility against official engine documentation. No automatic checkpoint downloads or bundled weights.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -r requirements/mace.txt
# Optional, only if you need crystalline materials:
python -m pip install -r requirements/chgnet.txt
```

Obtain the intended checkpoint from its official source or your own independently trained models. Verify model provenance, license and target/head. PyTorch checkpoints may execute code during deserialization; only register trusted local files. Do not expose the server publicly. Checkpoint redistribution/commercial use is not granted by this software.

### Single-model example: MACE-OFF23

Replace the checkpoint path below with your own trusted, licensed OFF23 checkpoint (small, medium or large). Neutral closed-shell nonreactive molecular use only. Element support does not establish chemical applicability. Use the same model settings across a study.

```bash
python scripts/register_mlmd.py --id off23-local --engine mace-md \
  --family mace-off23 --domain molecule --elements H C N O F P S Cl Br I \
  --checkpoint /absolute/path/to/your-off23.model --trusted-and-licensed
export MATIVEO_ENGINE_CONFIG="$PWD/engine-config.json"
python scripts/qualify_mlmd.py examples/mlmd-water.json
python server.py
```

Open http://127.0.0.1:8765 → Computational Chemistry → Molecular dynamics → Current molecule → MACE MLMD. Select your local profile, confirm scope and electronic state, acknowledge single-model/no UQ, then run. CPU is default. Add `--allow-cuda` at registration (or operator set `mlmd_allow_cuda: true`) for GPU access; the worker checks CUDA availability, never falls back silently. Existing 600 s job timeout and 250 MB run disk budget remain. Start with short tests.

### Compatible model committee (UQ)

Supply 2–4 distinct checkpoints from independently trained models targeting the same reference energies/forces, units and head. A checkpoint's size or family name does not prove independence or target compatibility. Do not call OFF-small/medium/large a calibrated committee simply because the files differ; do not pool CHGNet and MACE forces or energies. Register using the following command only after verifying the training evidence:

```bash
python scripts/register_mlmd.py --id organic-committee --engine mace-md \
  --family mace-custom --domain molecule --elements H C N O \
  --checkpoint /absolute/path/seed1.model /absolute/path/seed2.model /absolute/path/seed3.model \
  --training-reference 'YOUR actual common training reference and head' \
  --independent-same-target --trusted-and-licensed --allow-cuda
```

For this profile, change `profile` in the example request, remove `ack_no_uq`, and supply an explicit numeric `uq_threshold` in eV/Å chosen for your application. There is deliberately no universal default threshold. A local example smoke run is a numerical diagnostic, not independent calibration. For genuine independent seeds the operator must provide evidence; the software verifies distinct hashes and the declared metadata, not the training history itself.

At each force evaluation, including relaxation trial points and unsampled MD steps, the committee computes mean energy and mean forces and per-atom spread `u_i = sqrt(mean_m(||F_mi - mean_m(F_mi)||^2))` (population RMS of the vector). Stop if `max_i u_i > threshold`. Export `uq-stop.json` and `uq-candidate.xyz` from a failed job (cell in stop JSON for periodic runs). They are unlabeled candidates; no DFT is triggered. Successful jobs contain sampled per-atom spreads, max/mean traces and maximum across all force evaluations. A single checkpoint reports UQ unavailable, not zero. Agreement cannot rule out shared model bias. No confidence intervals or calibrated error probabilities are claimed.

### Other MACE families and CHGNet

Standard energy/force MACE checkpoint profiles support OFF23 (molecules), MP/MPA/OMAT (periodic), MH (explicit head required) and custom (operator declares appropriate domain). These are local checkpoint selections, not automatically downloaded models. Use the documented calculator format supported by your installed MACE version. PolarMACE/dipole-only/charge-spin OMol are not enabled because their special calculator contracts are not qualified. Charged, radical, reactive and spin-changing molecular systems are excluded from this release. All molecular inputs require operator confirmation, including imported XYZ; electron parity cannot prove spin or radical state. Periodic jobs are fixed-cell, three-dimensional PBC; no NPT or arbitrary slab constraints.

For CHGNet register a trusted local float32 checkpoint supported by `CHGNet.from_file`:

```bash
python scripts/register_mlmd.py --id chgnet-local --engine chgnet-md \
  --family chgnet --domain periodic --elements Si \
  --checkpoint /absolute/path/to/chgnet-checkpoint.pth.tar --trusted-and-licensed
python scripts/qualify_mlmd.py examples/mlmd-silicon.json
```

Use Materials Science → Material Designer (select/build a periodic structure) → Molecular dynamics → Current Material Designer structure → CHGNet MLMD or MACE MLMD. CHGNet uses ASE calculator total energy (eV) and forces (eV/Å); no extra per-atom multiplication. No claim of transferability to isolated molecules or real surface chemistry. Use separate profiles for distinct targets. Register actual supported elements; the silicon example declares only Si on purpose.

## Result interpretation / limits

- Pre-relaxation is bounded steepest descent with backtracking, not an ASE optimizer. If selected and not converged, MD does not start. Its energy is the same calculator/committee energy used for MD. No automatic repair or threshold relaxation.
- NVE or Langevin; timestep 0.05–1 fs, 10–5000 steps, at most 201 sampled frames; 2–64 molecular or 2–128 periodic atoms. Fixed composition and cell. No center-of-mass removal. Temperature includes 3N DOF; MSD is lab-frame initial-origin MSD, not a diffusion coefficient.
- Results: trajectory XYZ, CSV observables, sampled per-atom UQ in result JSON, relaxation log, model SHA256, head, precision, profile, force count, input and job evidence. Viewer can plot max/mean disagreement and inspect per-atom values. No explicit bond-order inference in MLMD. Wrapped and unwrapped periodic positions are available.
- No model accuracy, uncertainty calibration, general reactive chemistry, DFT reference, training, active learning retraining, LAMMPS-MACE, or GPU performance claim. The limited finite-difference smoke script checks energy/force self-consistency only with explicitly disclosed diagnostic tolerances; physical accuracy remains unqualified.
- This environment lacks ASE, MACE and CHGNet. Installation failed. Actual MLIP model runs: 0. The implementation is runtime-unverified; use your local qualification before scientific use.

## Sources
- MACE calculator API: https://github.com/ACEsuit/mace/blob/develop/mace/calculators/mace.py
- Model factories: https://github.com/ACEsuit/mace/blob/develop/mace/calculators/foundations_models.py
- CHGNet ASE calculator: https://github.com/CederGroupHub/chgnet/blob/main/chgnet/model/dynamics.py
- CHGNet model API: https://chgnet.lbl.gov/api

Earlier validation reports in this package are historical unless prefixed `mlmd-`. The original MD and simulator regression tests are rerun, but not the complete legacy curriculum or all engines. See `release-status.json`.
