# MD update — technical review and disposition

Base: exact MATIVEO-Final.zip. New MD implementation is scoped; no claim of a complete bug-free or research-qualified system.

| Finding in inherited release / during review | Correction or disposition |
|---|---|
| LAMMPS adapter provided isolated Ar single point only | Added `dynamics` task, generated bounded LAMMPS input, NVE/Langevin, parsed real trajectory and PE (runtime unavailable here). |
| OpenMM MD returned only sparse potential energy and positions without common diagnostics | Dedicated MD task with shared observables, periodic/nonperiodic LJ models, and reference energy check (runtime unavailable here). Legacy API preserved; old MD task hidden from generic UI to avoid misleading duplicate experience. |
| Molecular chemistry had no actual time integration | Implemented explicit-topology MMFF94/UFF forces + NumPy integration, tested with water. No topology inference from XYZ. |
| A slab alone does not define a force field | Separate frozen-Ar tracer model, clearly labeled and not silently applied to arbitrary slab. |
| Wrapped coordinates can produce false MSD jumps | Analyze unwrapped coordinates; only mobile atoms in MSD and temperature; initial lab-frame reference explicitly stated. |
| Thermostat and NVE diagnostics were conflated | NVE energy-change diagnostic separate from Langevin bath behavior. |
| External solver output could be incomplete or mismatched | Validate step/count/IDs/box and PE against analytical LJ; fail closed when unavailable or inconsistent. |
| Cancellation race at terminal completion | Check cancellation under lock before marking completed; hide completed-result artifact routes for failed/cancelled jobs. Raw solver logs can be partial and are not validated results. |
| Generic simulation history could pick up a new MD task | Filter MD tasks to dedicated laboratory, preserve server-wide one-job limit. |
| Large vacuum cell obscured surface atoms in initial UI | Cell toggle, surface tracer contrast, compact metrics. |
| Malformed XYZ with trailing blank row was rejected with nonspecific message | Explicit incomplete atom-list check; reject unsupported extended-XYZ column layouts. |

## Remaining limitations
- LAMMPS and OpenMM not installed; pip returned no matching distribution in this runtime. Input generation and parser fixture are tested but do not constitute execution validation. All inherited unavailable engines remain unqualified. No proprietary binaries bundled.
- NumPy and RDKit results are bounded genuine classical calculations; not general force-field or research-grade validation. No reactive MD, AIMD, NPT, arbitrary LAMMPS script execution, automated force-field parameterization, RDF/diffusion fit, or general slab MD.
- A short reference test and energy diagnostic cannot prove correctness for arbitrary settings. The cutoff force is discontinuous; surface boundary checks for external engines only at sampled frames. No convergence/ensemble qualification is claimed. Fixed topology cannot describe dissociation.
- Browser integration tested using injected HTML, mock storage and real in-process FastAPI transport. Native HTTP/browser persistence, cross-browser and physical device coverage not qualified. Existing full curriculum and live database/optional geometry checks remain incomplete. Local gateway only, not a public server security certification.

## Release decision
Targeted tests: PASS. Full scientific and production qualification: NOT QUALIFIED. No further feature expansion is required for this bounded MD revision. Operator must qualify LAMMPS/OpenMM before using their numerical outputs in research.
