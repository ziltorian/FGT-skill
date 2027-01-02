# FGT v1.3.2 — local regression report

Scope: candidate skill update only. No remote repository edits. No Cessna regeneration. The boat fixture is a synthetic reconstruction of the reported missing steering mechanism, not an audit of the user's real boat files.

## Results

- 75 automated tests passed: `python3 -B -m unittest discover -s tests`.
- The earlier v1.3.1 disconnected-shell/C2 regressions still pass.
- Connected hull/dashboard/engine with an incomplete declared steering chain: structural connectivity PASS; functional plan FAIL (endpoint, required stage coverage, absent distinct steering-axis pivot); authoring preflight exits nonzero.
- Complete declared steering path: functional plan PASS; actual functional completeness and kinematics NOT RUN (preflight is not physical proof).
- Support-only paths, wrong direction, wrong axis, missing stages, unauthorized exclusions, missing/stale/failed audit evidence: rejected or explicitly unverified as applicable.
- Mixed root and branch detail, 150-level iterative hierarchy, missing ancestors, parent/descendant double-count protection, interface remapping during refinement, mapped STL filename for a long physical leaf ID: tested.
- Functional evidence separates static completeness from full-range kinematic testing and checks plan/artifact hash binding. Evidence tests are synthetic; they do not certify any model's mechanics.
- Generated full graph, hierarchy, functional route view and focused ownership/physical boundary branch views from sample plans.

## Run

```sh
python3 -B -m unittest discover -s tests
python3 fgt/scripts/prepare_3d.py tests/fixtures/steering-incomplete.json invalid-views
# expected exit 1 (no authoring preflight)
python3 fgt/scripts/prepare_3d.py tests/fixtures/steering-complete.json valid-views
# expected functional_plan PASS; actual completeness and kinematics NOT RUN
python3 fgt/scripts/render_branch.py fgt/references/hierarchy-example.json wheel-branch --branch A.2.1 --levels 2
```

Use unused output directories. Review the brief and actual geometry independently. No graph algorithm alone can establish that undisclosed requirements or mechanically incorrect evidence are complete.
