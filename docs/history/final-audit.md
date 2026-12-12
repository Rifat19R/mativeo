> Historical base-release content. For the current MD extension and engine availability, see [../molecular-dynamics.md](../molecular-dynamics.md) and [md-audit.md](md-audit.md).

# MATIVEO Final — correction release and scope freeze

## Source and disposition
Audited the exact MATIVEO13.zip release, not a newly written replacement. The dual-workspace interface, educational modules, database adapters, existing geometry models, developer profile and twelve engine adapters are retained. This is the requested final feature revision, not an unconditional scientific or production certification. No additional simulation engines were introduced.

## Confirmed issues / corrections
| Area | Finding | Correction and evidence |
|---|---|---|
| Molecular measurement | Selecting atoms only changed numeric readouts, no visual selection feedback | Highlighted atoms, labeled A–B distance and B–C line, angle arc for nondegenerate nonlinear geometry; unchanged coordinates verified |
| Molecular editing | No way to change measured geometry | Separate Measure/Edit controls, single-atom distance, angle, dihedral and Cartesian changes, add/remove/replace, schematic connection toggle, undo and loaded-geometry restore. Edits are unvalidated, not optimized. |
| Formula and provenance | Cached formula could become stale; computed molecules lost source/optimization labels on handoff | Recompute composition; retain topology and job/method provenance on handoff; mark subsequent changes unvalidated |
| Molecular workflows | Blank manual text fields difficult for beginners | Optional suggested notes; existing entries preserved. Supported single-task configuration handoff to PySCF/ORCA; no claim of automated whole-workflow execution |
| Force-field calculation | RDKit regenerated conformer from SMILES instead of optimizing a manually edited geometry | Explicit-topology current geometry optimization and bounded rigid single-atom distance scan; no inferred XYZ bond order; verified actual MMFF94 calculation and five independently rebuilt scan samples |
| Visualization | Geometry editor could scroll model out of sight; hover text poor contrast in light mode | Sticky model in suitable desktop viewports, clear probe contrast, initial/computed result toggle |
| Numeric fields | Empty numeric input could be interpreted as zero | Explicit finite nonempty checks before submission |
| Job lifecycle | Stale completed label on new submission; duplicate submission and stale job handling risks | Immediate submission status, submission lock, session job refresh and missing-job recovery |
| Artifact links | Potentially advertised nonexistent files | Terminal job response lists actual allowlisted files only |
| Periodic geometry | Minimum-image overlap check only searched nearest 27 images and did not test self images | Reciprocal-coordinate bounded integer search includes self images, rejects extremely thin cells outside supported bounds |
| Engine config | Relative paths changed meaning in worker directory; missing config could cause 500 | Resolve operator file paths relative to configuration file; controlled configuration failure status |
| Request and disk bounds | Unbounded buffering before size check; disk monitor could fail on disappearing files | Stream limit, nonfinite JSON rejection, tolerate disappearing files, enforce final disk-size check |
| Documentation | Legacy descriptions contradicted current capabilities | Current release status and instructions separated from historical evidence |

## Scientific boundaries
- Editing moves only the chosen atom. It is not rigid fragment transformation, bond-order determination or electronic relaxation. Adding/removing/replacing atoms or toggling schematic connections invalidates chemical topology. XYZ alone is insufficient for RDKit current-geometry force-field calculation. Generate a chemically valid conformer from SMILES or start with a known preset. Explicit-topology reconstruction is bounded to supported bond types, formal charges and nonradical connected molecules; this is not a general stereochemistry/reaction editor. Force-field minimization is a local minimum search, not a proof of global minimum or physical accuracy.
- RDKit scan is a rigid single-atom displacement with other coordinates fixed, reported in kcal/mol. It is not DFT, a relaxed PES, a transition-state search or a prediction of reaction pathways.
- The earlier eleven non-RDKit adapters are still runtime-unqualified. Their source-level changes do not establish numerical validity. Installation detection is not qualification. VASP/ORCA require licensed operator installation where applicable. No binaries, proprietary pseudopotentials, credentials or checkpoints are bundled.
- Live MP/COD, pymatgen transformations, native browser navigation/storage, cross-browser and physical-device behavior, every legacy graded challenge, and independent scientific validation remain unqualified. Local gateway only; not a public multiuser security sandbox. No whole-workflow execution, general molecular MD, live band/DOS/frequency calculations or GPU/HPC execution.

## Fresh tests
- `final-numerical-validation.txt`: all seven JS numerical/model test suites completed, including 42 new geometry assertions, 30 inherited molecular checks, 60 supercells, 45 plane cases, 45 high-index slabs, 81 standard slabs, 118 element checks, calculator, statistics and workflow tests.
- `simulation-validation.txt`: 11 unittest cases, no failures or skips in this environment; includes real RDKit MMFF94/UFF and invalid SMILES, explicit geometry optimization, five scan points compared to freshly reconstructed RDKit force fields, invalid topology, self image, configuration failure and local guard.
- `gateway-regression.txt`: 6 passed; provider responses mocked.
- `final-browser-validation.json`: 9 new flows plus no observed JS errors. `simulation-browser-validation.json`, `domain-validation.json`, `browser-validation.json` and `provider-regression.txt`: inherited targeted browser flows passed. Native browser navigation blocked; injected HTML/mock storage and test-only transport to real FastAPI/RDKit used.
- `qualification-local.json`: rerun shows 1/12 engines actually available/executed; 11 unavailable. Exit code 2 intentionally indicates full scientific acceptance not qualified.

## Release decision
Feature freeze: YES. Targeted correction suite: PASS. Full production acceptance: NOT QUALIFIED. Full independent scientific acceptance: NOT QUALIFIED. No claim that all possible bugs are absent. The operator can use this as the final development snapshot without expanding scope; do not treat untested engine adapters as qualified scientific instruments.
