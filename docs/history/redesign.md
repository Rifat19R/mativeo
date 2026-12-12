# MATIVEO — Frontend redesign (design-system release)

Frontend-only release built on the MativeoMLMD snapshot. No scientific engine, model, calculation, database adapter or backend API was added, removed or changed. `server.py`, `simulation/` and every module in `source/` other than the two new files are byte-identical to the input release.

## Architecture decision

The shipped `index.html` is built by `build.py` from `source/base-v5.html` plus 12 CSS and 19 JS layers. Each layer monkey-patches the previous one, and light mode was about 400 selector-by-selector `!important` overrides on top of a dark base. Rewriting that frontend would have put every validated workflow at risk. Instead, this release adds **one final presentation layer** that owns the design system:

| File | Role |
|---|---|
| `source/system.css` | Semantic tokens for light and dark themes. Legacy variables (`--bg`, `--panel`, `--ink`, `--cyan`, `--mv-*`, `--inst-*`…) are remapped onto these tokens. Defines the components (button, field, tabs, card, dialog shell, metric, viewer frame, badge) and the responsive rules. |
| `source/system.js` | Moves existing controls into a new information architecture without recreating them, so every id, handler and test contract stays valid. Builds the landing page and the provenance labels. |
| `build.py` | Appends both files last. The build is deterministic. |

Rebuild with `python scripts/build.py`. Edit `source/`, never `index.html`.

## Changes

**Design system**
- One token set per theme: surface, text, border, accent, status, instrument and shadow, plus a field-border token for inputs. Dark mode is now a designed palette rather than the inherited mix of per-module colours.
- One type stack (system UI), one control height (36 px), one radius scale, one button and field style, and an underline tab style shared by the materials and chemistry tabs.
- Scientific viewers (3D, plots, periodic table, heatmaps) keep their dark "instrument field" in both themes, framed consistently. The colour encoding of data is untouched.

**Information architecture**
- Header: brand · workspace select · **Compute** group (Simulate | Molecular dynamics) · theme icon · **⋯ menu** (Developer, Audio, Settings). This replaces up to 8 equal-weight buttons, which took 5 rows on phones.
- Landing: a workspace chooser with a scientific illustration per workspace (crystal slab with unit cell and (111) plane; molecule with measured bond length and angle beside a reaction-energy profile), the included tools, and a provenance legend.
- Removed duplicate entry points from the materials hero: "Explore all 27 topics" duplicated the Institute tab, and "Materials atlas" duplicated the atlas cards. The elements remain in the DOM; both destinations stay one click away.
- Dialog headers: the redundant "⌂ Home" button is hidden (Close does the same job). The theme toggle is an icon. "Switch workspace" is de-emphasised.
- One footer: the materials reference line is folded under the developer card.
- Chemistry hero: the compute shortcuts sit in one row under the title.

**Provenance (educational vs database vs computed vs unverified)**
- One badge vocabulary, distinguished by shape as well as colour: ○ Educational model, ■ Database reference, ● Computed result, ▲ Unverified, dashed Plan · not executed.
- Applied to all 10 workbench tools, the 3 chemistry panels, lessons, the 3D studio, simulation results and MD results.
- The molecule label is live. It shows a preset as Educational, an edited or imported geometry as Unverified, and an engine-optimized geometry as Computed (with "independent qualification pending", as the existing provenance string states).
- Simulation results get "Computed locally" only when the job status reports completion. MACE/CHGNet MD output is labelled "MLIP prediction · not reference-validated", and an imported trajectory is labelled "Imported trajectory · not validated".

**Fixes**
- Light mode: the Settings dialog rendered dark with near-invisible labels.
- Dark mode: buttons inside the workbench were tinted by legacy ID-scoped rules, so primary and secondary actions looked alike.
- `tests/test_simulation_browser.py` was **already failing in the input release**: the MD button reused the `.mv-sim-header` class, so the locator matched two elements. The locator now targets `.mv-sim-header:not(#dynHeader)`, and the test also asserts the new computed-result label.

## Validation (executed in this environment)

| Check | Result |
|---|---|
| Full existing suite: 7 JS model suites + 11 Python suites | **18/18 pass**. Before the redesign it was 17/18, with the pre-existing failure above. |
| New `tests/test_redesign.py` (menu, provenance mapping, live molecule label, hidden-attribute guard, theme tokens, 390 px overflow, 4 developer links) | Pass → `redesign-validation.json` |
| Real RDKit MMFF94 job driven from the browser to a "Computed result" label (`test_simulation_browser.py`) | Pass |
| Visibility diff, original vs redesign: every element with an `id` in 50 UI states, at 1440 px and 390 px | Only the two intentional removals differ; 0 `[hidden]` leaks → `evidence/redesign/visibility-diff-*.txt` |
| Runtime text-contrast audit (WCAG AA) in 22 states × 2 themes | Original: 22 failures. Redesign: 0 real failures; 1 known false positive, where the probe cannot parse `color(srgb …)` on the brand → `evidence/redesign/contrast-audit.txt` |
| Token contrast | Body/muted/accent/badge text ≥ 4.9:1 in both themes; field borders ≥ 3:1 against the field |
| Page errors during all browser runs | 0 |

Each browser test regenerated its JSON report with the new `index.html` SHA-256 (`ef5643…4428`) and refreshed `previews/`.

## Not tested / limitations
- Chromium only, on Linux (headless Google Chrome). Firefox and Safari, real phones and tablets, touch gestures and screen readers were **not** tested. Keyboard focus outlines exist, but a full keyboard-only walkthrough was not done.
- The contrast audit covers text outside the scientific canvases. Labels drawn *inside* 3D or SVG plots keep their original colours and were not re-audited.
- Not every legacy lesson, Institute topic or Research-lab challenge was opened. Their visual consistency was spot-checked; the logic is unchanged and covered only by the existing tests.
- As before: MACE and CHGNet execution, live Materials Project/COD search, LAMMPS/OpenMM/PySCF/ORCA/VASP/QE runtime and pymatgen transformations remain **unqualified**. Their UI paths were exercised with fixtures only. The new labels make that status visible but do not validate any engine.
- The browser tests load the HTML via injected content with mocked `localStorage` (native `file://` navigation is blocked in this environment), the same harness as the original release.
- The offline standalone `index.html` keeps the original offline scope: lessons, builders, models, workflow planning and XYZ viewing work; real calculations still require `python server.py`.
