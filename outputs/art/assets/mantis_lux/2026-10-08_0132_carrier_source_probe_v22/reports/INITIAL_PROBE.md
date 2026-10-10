# P03 initial read-only source probe

Actual Blender5.2.1 LTS execution completed without model mutation. Input a4 SHA44cdea121e1513a8f996003796221b91357bc4a8217681fe622a25edf7307dfb is unchanged. All1943 scene-object fingerprints, material/world records and datablock counts match before/after. The process returned0 because read-only invariants held; **source_feasible is false**, with12/13 numerical criteria passing. These are different statuses.

The actual base.05 evaluated mesh has416 triangles:169 upper,169 lower,78 vertical; zero nonmanifold edges/degenerate triangles. Its61 upper triangles intersecting the nominal carrier domain cover all359.024876320631m². All8 cells have zero positive-area pair overlap and no uncovered interval; area residuals are below7.2e-14m². The69 relevant shared upper edges differ in plane height by at most5.69e-14m. Slopes in the inspected source region are10.3904–10.5992 degrees. These are actual evaluated-face data, not regenerated construction parameters.

All648 algebraic source queries,648 base rays and648 backing rays hit. Source heights over the full domain spanZ236.960681385..238.817631510. The proposed topZ239 minus source+0.005 leaves minimum0.177368490m thickness. The actual backing underside covers the whole domain and all sampled gaps toZ239 are0.005004883m.

**Unresolved query discrepancy:**25 source long rays differ from the algebraic source plane by more than the unchanged0.0001m numerical cross-check limit. Largest absolute difference0.000156959003m occurs atXY(18.845363721,93.383467903), cell4/grid(8,4), actual source triangle234. Plane height236.965427955 vs ray height236.965270996. All original raw points remain in data/samples.json; original raw result remains data/probe_result.json and initial_probe_fixed.json. The0.02m bearing threshold is not changed. Numerical ray precision is a hypothesis requiring the separately registered short-ray/source-ID diagnosis; no source-feasibility approval follows from this initial report.

## Actual versus nominal footprint, kept separate

Actual failed carrier projection union359.026669212446m², nominal intersection359.017273464903m². Actual outside nominal0.009395747543m²; nominal missing from actual0.007602855728m². These discrepancies are not included in source_feasible and must be reviewed explicitly.

Among206 unique actualXY vertices,57 lie outside the nominal footprint. The greatest actual-vertex outward distance is0.000518809406m at(26.482999802,82.158996582). Across18 nominal boundary edges with65 samples each (1170 total), the greatest distance to the actual projected triangles is0.000522423492m at(38.700135237,89.801327202), edge1/sample9. This is a reported vertex/lattice extreme, not an exact Hausdorff bound. Raw positions and distances are data/footprint_difference.json. No footprint was moved or repaired.

Original failed carrier topology, carrier.06, base streaks, optics and emission remain open. No new model candidate, model attempt, render, save or export was performed. P/C must review any eventual combined prerequisite result before a separate one-carrier model task.
