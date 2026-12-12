# Scientific and design sources

## MatterViz — design reference
- Janosh Riebesell and contributors, MatterViz: https://github.com/janosh/matterviz (README and module directory reviewed; MIT license, copyright Janosh Riebesell 2021).
- https://matterviz.janosh.dev — public examples of structure inspection, site tables, slabs, band/DOS, phonons and convex hulls.
- Crystal Forge independently implements selected concepts using the existing Canvas and HTML/SVG architecture. No MatterViz code, assets, datasets or entire website layout copied. No affiliation or endorsement implied.

## Quantum ESPRESSO — archived numeric examples
- https://github.com/QEF/q-e/blob/develop/PW/examples/example01/reference/si.scf.david.out — Git blob SHA `90c7ee1e8d388dca2786d82f878032014c8ae82d`. PWSCF 6.0, 6 Dec 2016, two Si atoms, wavefunction cutoff 18 Ry, density cutoff 72 Ry, 10 k-points, LDA/PZ. The six electronic-iteration energies and six reported estimated SCF accuracies are numerical extracts, as is the final reported energy. Not rerun; no claim of research-quality convergence.
- https://github.com/QEF/q-e/blob/develop/PW/examples/example01/reference/si.band.david.out — Git blob SHA `abaf96fd14dbcfe1ae866e97c9dfa435e699873e`. First path segment only, 11 q values and 8 eigenvalues per q, raw QE energy reference, no Fermi shift. Not a full band path, no physical DOS from this path.
- QE input documentation: https://www.quantum-espresso.org/Doc/INPUT_PW.html — geometry card conventions.
- Quantum ESPRESSO attribution: P. Giannozzi et al., J. Phys.: Condens. Matter 21, 395502 (2009), DOI https://doi.org/10.1088/0953-8984/21/39/395502. No QE executable or source code is distributed.

All other new models are original educational analytical calculations. Formula/geometry validation is limited to the tested scope; it does not validate real materials properties.

## Atlas (v9)
- MatterViz (Janosh Riebesell et al.), public feature reference and independent design inspiration: https://github.com/janosh/matterviz ; README and element/structure/slab/spectral module layout reviewed in previous turn; repository and README rechecked for Atlas. MIT license applies to upstream code; no upstream code copied in this release.
- Bowserinator/Periodic-Table-JSON: https://github.com/Bowserinator/Periodic-Table-JSON ; selected numeric fields and electron configurations; CC BY-SA 3.0. Source blob `f3ff22f80731a29e13de119db1c6576941bf8a2e`; see element-data-license.md for the modifications and licensing. All 118 element identities checked for sequential Z and shell sums, not full independent property recertification. Ionization conversion uses 96.48533212 kJ/mol per eV.
- Ternary hull: independently authored exact finite-mixture enumeration at fixed composition, lower supporting plane detection and coplanar face merging. Chemical potential: independent half-plane polygon clipping after substituting the target ABC formation-free-energy equality. Both examples are synthetic (not Li-O, Li-Co-O or Y-Ti-O-S data).
- EOS: third-order Birch–Murnaghan energy expression, B in GPa converted to eV/Å³ using 160.21766208 GPa per eV/Å³. No parameter fitting or new DFT.

## v10.1 developer credit
User-supplied `Rifat_Science_V7(1).html`: exact embedded portrait, displayed name and three public profile URLs only. `source/developer-data.js` stores these selected fields. No external contact information was inferred or added.

## v11 materials gateway and workflow planning
- Materials Project summary API: https://docs.materialsproject.org/downloading-data/using-the-api/getting-started ; https://docs.materialsproject.org/downloading-data/using-the-api/querying-data ; https://api.materialsproject.org/ (account-specific API key, local environment only).
- COD OPTIMADE endpoint: https://www.crystallography.net/cod/optimade/v1/structures ; https://www.optimade.org/providers-dashboard/providers/cod.html ; https://www.optimade.org/specification/latest/ . Standard geometry retrieval; no new COD or MP datasets are distributed. Live access not qualified.
- Optional CIF/POSCAR and surface routines: pymatgen (https://pymatgen.org/), Structure, SpacegroupAnalyzer, SlabGenerator. Third-party dependency is not bundled; install separately. General geometry tests could not be run in this build environment.
- Workflow ideas: https://aiida.net/ ; https://github.com/materialsproject/atomate2 ; https://github.com/materialsproject/jobflow ; https://github.com/deepmodeling/dpgen . The plan editor is original and is not an execution integration with these packages.
- Developer portrait and all four profile URLs: user-supplied `Rifat_Science_V12(1).html`, `.portrait-card img` and `.hero-social a`. No unrelated personal information imported.


## v12 chemistry teaching models

Molecular preset geometries are explicitly illustrative (water angle 104.52°, illustrative bond distance 0.9572 Å; methane tetrahedral geometry constructed algebraically; other examples are rounded teaching geometries). Reaction energy uses piecewise cubic smoothstep interpolation through reactant, barrier, product energies, not ab initio results. Electron-count/multiplicity check is an elementary parity constraint, not an electronic-state assignment. No new external dataset or third-party software code was added.


## v13 engine references
See engine-setup.md, Upstream reference documentation. No third-party engine binaries, models or licensed potentials are redistributed.


## MD update references
- LAMMPS NVE: https://docs.lammps.org/fix_nve.html
- LAMMPS Langevin: https://docs.lammps.org/fix_langevin.html
- LAMMPS dump: https://docs.lammps.org/dump.html
- LAMMPS MSD: https://docs.lammps.org/compute_msd.html
- OpenMM integrators: https://docs.openmm.org/latest/userguide/theory/04_integrators.html
