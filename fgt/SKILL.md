---
name: fgt
description: "Plans, builds and verifies functional geometry with stable IDs, shared anchors, dependency graphs and acceptance checks (FGT, Functional Geometry Table, функционально-геометрическая таблица). Use for creating, revising or auditing 3D models, CAD assemblies, game assets, maps, scenes, animation and functional graphs, and complex 2D layouts, illustrations, diagrams, slides or visual edits with dependent placement or continuity. Skip simple copy edits, conversions and general questions unless FGT is requested."
license: MIT
metadata:
  version: "1.3.3"
---

# FGT: Functional Geometry Table

Create a simple, testable description **before** authoring; use that same description to build and independently verify. Honor plan-only, graph-only, review-only and output restrictions. The skill is tool-independent; use available editors, CAD, code or other production tools.

## 1. Route and establish the plan

Inspect the brief, references and existing artifact. Define recognizable silhouette, function, units/axes/origin/scale, constraints, detail level, exclusions and locks. Mark assumptions. Reuse the project's existing authority or document a read-only adapter; never replace a valid master with a second editable plan. For edits, inventory/measure the baseline and identify the planned delta first.

Write one row per independently placed/tested element:

| ID | Name | Function | Links | Geometry | Check |
|---|---|---|---|---|---|
| Stable occurrence key | Source object/layer | Role | Real dependency, anchor, direction, limits | Shape, dimensions, placement, orientation/state | Observable acceptance criterion |

Use shared anchors and derived geometry; derive mating profiles/surfaces from a common reference, not independent shapes. Distinguish ownership from real dependencies; resolve conflicting constraints and inspect the largest shapes and empty spaces before detail.

- **3D / physical / scene / functional graph:** read [physical contract and JSON](references/physical.md) before planning. Use `FGT-1.3` JSON; see [hierarchy example](references/hierarchy-example.json). Save at `source/parts.json` by default, or the project's established path. Use arbitrary-depth paths `A`, `A.2`, `A.2.1.1`; set branch LOD before build. Each row is an uncounted assembly or a physical leaf, never both. Each physical occurrence has one connected body/shell at source and delivery (not merely one named object). Plan independent decorative geometry as separate physical IDs. Helpers and logical groups are separate. Local links are reciprocal with identical shared data, except world datums. For each local interface freeze its [fit extent, region and limits](references/assembly-fit.md); an anchor is not the whole seam. Scene islands need their own datum; never invent connections.
- **Functional completeness — mandatory for physical work:** read [functional contract](references/functional-completeness.md) and [example](references/functional-example.json). Before decomposing, enumerate all functions from the brief/reference, input/output, required intermediate stages, actual local transmission route, support/constraint interfaces and exclusions. A connected hull/support graph is not a control/drive chain. Do not downgrade a requested mechanism to decoration. Static LOD may explicitly exclude motion proof, not silently omit requested components.
- **2D / layout / visual edit:** read [visual patterns](references/visual.md). Use a short six-field text table or existing manifest. No mandatory physical inventory or PNG graph for ordinary 2D.
- **CAD/print/scans, games/procedural scenes, animation:** also read the relevant subsection of [specialized 3D workflows](references/media.md).
- **Revision, branch expansion, replacement, legacy or large tables:** read [revision and scale rules](references/revisions.md); preserve unaffected IDs, retire removed ones, recalculate dependencies and record reason.

## 2. 3D preflight — mandatory before authoring

Read [graph, checks and delivery](references/graph-and-verification.md). Resolve the skill path; check Python 3.10+ and Graphviz `dot`. Keep outputs outside the skill. Run (substitute absolute paths, choose unused revision directory):

```sh
python /path/to/fgt/scripts/prepare_3d.py /project/source/parts.json /project/docs/r01 --require-fit
```

Use `--scene` only for independently anchored components. This validates and pins the JSON SHA-256 and writes `freeze.json`, `FGT.md`, `functional_graph.png`, `hierarchy.md` and `functional_routes.md` from the same frozen bytes. **Open the views**: trace every required input → output through real transmitting interfaces, independent of ownership and physical connectivity. Independently compare requirement coverage and exclusions to the brief; record review before authoring. Check hierarchy, IDs, counts, legibility. Review the entire intended mating regions and allowances, not just shared points. A plan PASS is not actual functional proof. Correct the table and regenerate before modeling. Record inspection; a successful script is not inspection. If required tools are missing, use a verified equivalent or report blocker before authoring.

For plan-only stop after the reviewed plan/views where applicable; for graph-only stop after views.

## 3. Build and revise

Pass the frozen plan, IDs and checks to the production tool. Establish root shape, hardest interface, then dependents. Inspect rough views before polish. Derive placements from the plan; keep names/occurrence properties or an explicit mapping.

If a requirement fails, revise the responsible rule first, preserve unaffected IDs, deepen only relevant branches and remap boundary interfaces/functional stages to actual leaves, advance revision and repeat preflight **before** rebuilding. Never add rows merely to excuse accidental or duplicate geometry. After context loss or host switch reopen plan, receipt, views and last verification; confirm revision and hash.

## 4. Verify and hand off

Reopen native source; reimport each export where possible. Independently extract actual instance IDs (including duplicates/unknowns; exclude only documented helpers). For each inventory:

```sh
python /path/to/fgt/scripts/check_3d_table.py /project/source/parts.json --expect-sha256 HASH --inventory /project/reopened.json
```

Read HASH from the receipt; add `--scene` consistently. For revisions use `--previous`. **Mandatory physical decomposition gate:** read and run [geometry audit](references/geometry-audit.md) on reopened source AND each delivered export. Independently count connected bodies/shells **inside every ID** (STL triangle-edge components or CAD kernel solids); do not count objects or files alone. One ID with four shells is FAIL even if all are watertight. Correct unintended geometry or revise planned separate parts/links and rebuild. If evidence cannot be obtained, mark NOT RUN and never claim verified handoff. **Assembly fit gate:** run [assembly fit and visual acceptance](references/assembly-fit.md) on each reopened artifact. Measure the full intended edge/surface/fit region, worst gap, unintended penetration and protrusion; inspect all unexpected intersections and critical joints. Anchor-only checks cannot pass an extended interface. FAIL or NOT RUN blocks verified acceptance. **Functional acceptance gate:** inspect reopened native and each delivery, measure presence and placement of every required stage, actual local transmission hop and distinct constraint. Use [functional audit](references/functional-completeness.md); report functional completeness PASS/FAIL/NOT RUN separately from kinematic proof. For required motion test the full range, not a single pose. Never certify functionality from IDs, layout or the plan alone. Identity equality is not geometry verification: inspect contacts/clearance against the declared interfaces, dimensions, orientation, materials, silhouette, alternate views and motion if required. Use engine-specific measurements; report each relevant check PASS, FAIL or NOT RUN with evidence.

Deliver requested model/export, canonical JSON with editable source, current views (including hierarchy and functional routes) and per-artifact geometry/fit/functional evidence and audit reports together; respect explicit format/scope restrictions. Reopen the actual package; match revision/digest across source and views, remove stale views from delivery, disclose assumptions, missing items and unverified tests. For 2D deliver the artifact and plan where useful.
