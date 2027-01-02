# Revisions, LOD and scale

## Refine only the requested branch

FGT-1.3 has independent ownership and actual physical interface graphs. Root A is a valid physical silhouette proxy; when detailing it, convert A to `kind: assembly` (stable conceptual ID, no exported body), replace the proxy with explicit children A.1/A.2/... . Refine A.2 to assembly and A.2.1 to wheel assembly; A.2.1.1 tyre, A.2.1.2 rim, A.2.1.3 bearing, etc. Repeat to arbitrary practical depth. Real existing shell retained as a child needs a fresh child ID and explicit mapping; never count an old physical proxy and descendants together. Distinct roots B, C can remain silhouette physical leaves. Preserve unaffected branches and link anchors/functional requirements; remap external physical edges, roles and endpoints to exact new leaves. Do not connect to a nonphysical ancestor. Recalculate relevant movement, geometry and route evidence. Raise `lod.max_depth` only for intended scope; uneven depth is allowed.

Before rebuilding: run checker with `--previous` (same schema). It reports expanded/collapsed branches and leaf deltas and rejects unmapped prior boundary links when a proxy is refined. Keep old interface type/key or explicitly specify `boundary_remaps: [{"from":{"a":"A","b":"B","type":"fixed","key":"mount"},"to":{"a":"A.1","b":"B","type":"seated","key":"new_mount"},"reason":"Refined actual mating interface"}]`; target must be a real link between the corresponding leaves. Compare actual anchors and locks independently. Then compare old/new rows and physical leaf sets; explain expanded/collapsed branches, removed/added leaves, boundary link mappings, changed roles and exclusions. Keep old frozen plan and reports. Retain conceptual group key when refining, retire genuinely deleted IDs (including all removed descendants when collapsing). Never reuse retired paths. Validate global assembly/functional completeness even for one changed branch. A request for finer CAD is not permission to invent undocumented internals; obtain measurements/references, label assumptions.

For large assemblies partition flat rows externally if needed under a versioned index, resolve exact global view before validation, preserve hashes and unique paths. Use branch views to inspect selected subtrees and actual cross-boundary physical interfaces; ownership edges are not functional edges. No fixed algorithmic depth cap; memory, tool and rendered graph size remain practical limits.

```sh
python /path/to/fgt/scripts/render_branch.py /project/source/parts.json /project/docs/r02-wheel --branch A.2.1 --levels 3 --expect-sha256 HASH
```

Outputs `hierarchy_branch.png` (ownership only, windowed), `physical_branch.png` (actual leaf edges touching branch, with external endpoints), and `branch.md`. It never invents local edges by collapsing ancestry. Use narrower branches when dense; global validation remains mandatory.

## Legacy and examples

Earlier FGT-1.1/1.2 files can be audited read-only using the original structural checker semantics. For new work, create a reviewed FGT-1.3 plan with explicit ID mapping, hierarchy, physical leaves and independent functional register; do not silently change old frozen bytes. Legacy `prepare_3d.py --legacy-structure-only` is a diagnostic only, not authoring approval.

In the retained old spool example, extending the 40 mm drum to 46 mm moves the end planes from ±20 to ±23 mm; 2 mm flanges move from ±21 to ±24 mm, net width 50 mm. Preserve IDs for unchanged physical occurrences. In new schema a spool may start as A then expand to A.1 drum and A.2/A.3 flanges, with explicit local interfaces; the A assembly is not a fourth solid.
