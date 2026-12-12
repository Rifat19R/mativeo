> Historical base-release content. For the current MD extension and engine availability, see [../molecular-dynamics.md](../molecular-dynamics.md) and [md-audit.md](md-audit.md).

# MATIVEO Final — current coverage

See final-audit.md for current corrections, test evidence and limitations. The following sections are historical scope notes, not a fresh acceptance claim.

# MATIVEO 11 — approved scope / evidence

| Module | Implemented | Validation status |
|---|---|---|
| Material Explorer | Integrated periodic multi-select, formula and ID query, MP/COD adapters, ordered structure normalization, source property display | Mocked adapter and frontend fixture tests; live connectivity NOT qualified |
| Material Designer | Ideal prototypes, local MATIVEO JSON import, arbitrary independent repeats, vacancy/substitution/coordinate edit, undo/reset, geometry exports | Pure model and targeted browser tests |
| Optional geometry gateway | Ordered CIF/POSCAR import, primitive/conventional conversion, general slab terminations via pymatgen | Implemented, not runtime-tested; dependency unavailable |
| Workflow Architect | DFT/MLIP/ML/active-learning templates, editable ordered dependency graph, configuration presence and artifact checks, JSON/MD/SVG export and JSON import | Template/model tests and targeted browser flow |
| Scientific execution | No DFT/MLIP/ML/AL execution | Explicitly deferred |
| Database expansion | OQMD, NOMAD, JARVIS, others | Explicitly deferred |
| Advanced property retrieval | Full DOS/bands/elastic tensors, provider-specific details | Not implemented by new search adapter; inherited models remain |
| Developer profile | Exact four public links and supplied portrait | Browser link count and LinkedIn URL check |
| Existing platform | Offline UI, workbench, calculation, light/dark, previous educational content | Targeted regression only; full legacy challenges not rerun |

A plan can pass structural validation while still being scientifically wrong. All generated candidate geometries and workflow plans require independent expert review. No fabricated database results are presented to users.


## v12 additions

- Reversible domain selector and exclusive workspace visibility. Shared profile and themes.
- Computational Chemistry: five nonperiodic teaching geometries, single-frame XYZ import/export, distance and angle measurement, live analytical energy curve and molecular workflow planning.
- No molecular database, quantum chemistry solver, computed orbitals, new graded chemistry campaign, or chemistry workflow execution.
- No change to v11 provider gateway capabilities; live provider and pymatgen runtime qualification remain pending.


## v13 execution gateway
See ../engine-setup.md for per-engine scope and release-status.json for evidence. RDKit real computation tested; other 11 adapters implementation only. No full workflow execution, arbitrary inputs, GPU/HPC, general MD force fields, or scientific certification.

## Final correction
Separate geometry measurement and editing; explicit-topology RDKit optimization and rigid distance scans; guided planning and single-job handoff; backend and UI reliability corrections. No new engines or live database capabilities.
