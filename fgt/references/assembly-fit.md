# Assembly fit and visual acceptance (mandatory physical gate)

## Plan before build

A shared anchor establishes location, not the shape or extent of contact. A roof and gable can touch at the ridge and diverge along the entire slope. Derive the gable profile, wall bevel and roof underside from the **same** plane/profile and thickness, instead of independently choosing heights/angles. Apply the same rule to flanges, seams, panel edges, shafts/bores and other continuous fits.

For every actual reciprocal local edge except @world, specify identical shared `fit` data before freezing. FGT-1.3 remains the schema; this metadata is optional for structural/old-table diagnostics, required for verified physical work. Choose the real geometric extent, never classify a long seam as a point because it has one anchor. Define the intended region using face IDs, profile, interval, frames, or other unambiguous references; state nominal gap/clearance, permitted intentional penetration/overlap and allowed envelope. All length values use the table units.

```json
{
  "to":"A.4.1","type":"seated","key":"gable_roof_left",
  "anchor":[0,4.15,-7.19],"tolerance":0.01,
  "fit":{
    "extent":"surface",
    "region":"Full rear-gable top mating strip against the left roof UNDERSIDE, from ridge to eave, across full wall thickness; nominal zero gap; no penetration; no protrusion beyond roof exterior.",
    "tolerance":0.01
  }
}
```

`extent`: point (only genuinely point-local), edge, surface, axis, volume. `fit.tolerance` defaults to link tolerance; optional `fit.limits` overrides individual limits `gap`, `penetration`, `protrusion`. Each effective limit must be a finite nonnegative length. For a noncontacting interface, define required clearances and offsets, intended overlap and reference envelope; measure **excess deviations relative to those planned quantities**, not raw intentional spacing/interlock. Do not use contact snap or a global arbitrary tolerance. Review the fit contract against actual design intent before preflight; `prepare_3d.py --require-fit` refuses undefined fit regions/limits. The ordinary structural validator intentionally remains compatible with previous tables; its PASS is not fit authorisation.

## Measure the reopened geometry, not the table

For each source and delivered/reimported artifact, use the geometry engine or section/mesh measurements in the same units/coordinates as the frozen plan. Schedule every unique physical interface, including multiple keys for the same pair. Check all geometry across the **expected** mating region (not merely the observed touching subset, and not a closest-neighbour distance to an unrelated face).

- Check endpoints/ends, extrema, interior and corners across every expected edge, mating strip or surface; test both sides and full thickness where relevant. Use signed separation along the intended interface normal/reference direction or kernel clearance/volume/section tests. Report separately maximum excess gap, maximum excess unintended penetration and maximum protrusion beyond the intended boundary. No unsigned anchor distance can demonstrate their absence. Missing coverage is not zero.
- Prefer exact kernel surface deviation, intersection/clearance or mesh section analysis over the entire region. For samples, include all intended boundaries, changes in slope and topology, interior/critical extrema; record step/coverage and a justified conservative upper bound on unobserved error (adaptive subdivision, piecewise linear extrema, certified distance bound, etc.). If only sampling with no defensible bound, report NOT RUN for full fit even if every sample passes. An observed out-of-tolerance value or visible defect is FAIL regardless of coverage.
- Independently search the entire assembly for unintended intersections and penetrations, including parts **without** links. AABB/bounds may prune impossible intersections, not prove actual contact. Use appropriate narrow-phase BREP/mesh intersection or cross-sections, including containment (not just crossing surface triangles). Allow only specific planned localized overlap/interlock; document all candidates and methods. Unexamined candidates mean NOT RUN. World/context exclusions must be explicitly justified.
- Open actual assembled source and every reimported export: overall, orthogonal views and close-up/section views of critical seams, occluded regions and boundary alignment. Separate visual PASS/FAIL/NOT RUN; visible unacceptable gap, clipping or protrusion is FAIL even if automated tests pass. Record image/view locations and observations, not simply "looks OK".

## Evidence and checker

After the mandatory physical decomposition audit, record a fresh JSON evidence file referencing the exact plan and geometry audit bytes. Use actual measurements (never generate PASS from planned values; the checker is independent of the tool that generated geometry).

```json
{
  "schema":"FGT-fit-evidence-1",
  "plan_sha256":"<actual SHA-256>",
  "geometry_audit_sha256":"<actual SHA-256>",
  "units":"m",
  "plan_review":{"status":"PASS","method":"brief and drawing comparison","observation":"Specific verified extent and fit intent"},
  "interfaces":[
    {"a":"A.2.3","b":"A.4.1","type":"seated","key":"gable_roof_left",
     "status":"PASS","method":"Sections from actual reopened mesh",
     "observation":"Measured signed deviations over intended strip",
     "coverage":"full_extent","coverage_detail":"Both ends, full width and all piecewise-linear extrema",
     "max_deviations":{"gap":0.002,"penetration":0.001,"protrusion":0.0},
     "uncertainty":0.0001,"bound_basis":"Exact linear pieces plus numerical error bound"}
  ],
  "interference":{"status":"PASS","coverage":"whole_assembly","method":"Broad phase then narrow phase and containment","observation":"Specific pairs/allowed overlaps and results"},
  "visual_inspection":{"status":"PASS","coverage":"whole_assembly_and_critical_joints","method":"Reopened views and sections","observation":"Specific image paths and observed result"}
}
```

Interface `status` reports the observed result, not authority to pass. Supply actual `max_deviations` (nonnegative excess lengths), `coverage` (point/full_extent/sampled_extent), detailed coverage, uncertainty (conservative nonnegative upper error in table units, including unobserved regions), and its basis. The checker compares maxima to frozen limits; any observed over-limit value FAILs. An upper error bound crossing a limit means NOT RUN until resolved, not PASS. Only a genuine frozen point extent accepts point evidence. Omitted edges, missing metrics or missing bounds cannot PASS. For unsupported tools/format report NOT RUN. A supplied evidence record does not independently prove observations true.

```sh
python /path/to/fgt/scripts/audit_fit.py /project/source/parts.json --expect-sha256 HASH --geometry-audit /project/docs/r01/native-audit.json --evidence /project/docs/r01/native-fit-evidence.json --report /project/docs/r01/native-fit-audit.json
```

Use `--scene` consistently; use `--artifact` or `--stl-dir` if moved. Repeat for each real export. Exit 0 only when both assembly fit and visual acceptance PASS, with exact hashes and complete evidence. Nonzero blocks verified acceptance. The checker validates coverage, numeric inequalities and binding; it does not perform universal physical collision solving. Independent actual measurements and visual checks remain mandatory. Record assembly fit, visual acceptance, decomposition, functional completeness and kinematics separately. Revise the responsible geometry reference/plan and rebuild before retesting; never widen tolerance just to make FAIL pass.
