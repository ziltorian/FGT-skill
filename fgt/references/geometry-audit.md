# Physical decomposition gate (mandatory)

## Invariant before build and at every handoff

One physical occurrence = one physical leaf row/ID = one connected body or shell; logical assembly rows are not geometry, not one object, node, layer, collection, material, filename or exported record. Repeated parts each have a separate ID. Mesh concatenation, parenting, joining objects, touching at one point, overlapping geometry, material groups or watertightness alone do not establish a single body. Count connected **face-edge** components per occurrence; independently enumerate native BREP solids with a CAD kernel where applicable.

If a planned skin generates separate trim, fasteners, panels, pads or decorations, either:
- make them explicitly separate IDs and reciprocal local interfaces before rebuilding; retain the original ID for its original body, use stable child IDs for additional parts, advance revision and regenerate graph/preflight;
- if they were genuinely intended as paint/texture, use material regions on the existing mesh; or create a real integral solid by Boolean union if the design specifies one integral body. Reinspect topology/geometry. Do not fuse intentionally separate functional parts to evade the check.

An accidental floating triangle is a defect to remove, not a new physical part. Never discard unexpected geometry silently or modify the audit mesh to make the count match.

## Required commands

The structural checker can establish identity only; it explicitly leaves decomposition NOT RUN. Use the frozen plan digest. Run on reopened native source **and every actual delivered export**; each must independently establish both identity and decomposition. A failed check exits nonzero. Fresh report paths prevent stale PASS.

STL (one actual file per ID, named by exact physical leaf ID, e.g. `A.2.1.stl`. Legacy C2 filenames remain valid for read-only legacy audits; exclusive directory, recursive; both binary/ASCII supported, Python standard library only). For very long IDs or other filenames, pass `--id-map /project/export/stl/id-map.json`, a lossless actual relative-file-path → complete physical ID object; covers every STL, retained/hash-bound, not inferred from the plan. This avoids filesystem filename length limits:

```sh
python /path/to/fgt/scripts/audit_geometry.py /project/source/parts.json --expect-sha256 HASH --stl-dir /project/export/stl --report /project/docs/r01/stl-audit.json
```

Blender native BLEND, imported GLB, OBJ or FBX (Blender >= 4.2, use actual path). Use explicit `fgt_id` occurrence property or exact object name; unknown/duplicate IDs fail. Native source and reimport are separate commands/reports; script reads existing artifact without saving it.

```sh
blender -b --python-exit-code 1 --python /path/to/fgt/scripts/audit_blender.py -- /project/source/parts.json --expect-sha256 HASH --artifact /project/model.blend --report /project/docs/r01/native-audit.json
blender -b --python-exit-code 1 --python /path/to/fgt/scripts/audit_blender.py -- /project/source/parts.json --expect-sha256 HASH --artifact /project/model.glb --report /project/docs/r01/glb-audit.json
```

Add `--scene` consistently for a scene plan. Audit selects a fresh evidence path; it includes frozen plan and artifact SHA-256, all observed IDs (including duplicates), shell count, per-shell vertices/triangles, bounds, boundaries and manifold status. Default topology is closed; set `geometry.fgt_mesh_topology: "surface"` **in the frozen plan** for an intentional open surface. It still must have exactly one edge-connected manifold component. Neither open surfaces nor scene mode allows multiple hidden shells per ID.

## Other tools and formats

For CAD/BREP, independently enumerate solid bodies per FGT occurrence with the native kernel after reopening, not tessellated faces or feature names. A legitimate single CAD solid can have multiple boundary shells (e.g. a cavity); establish this in the kernel and retain audited body-to-shell mapping. Do not use the simple closed-mesh gate as a CAD solid classifier. Flattened STL/merged exports without a per-ID mapping cannot prove identity; make separately identified exports or verify a lossless mapping from the actual artifact. Preserve documented helpers separately; the bundled adapters deliberately reject unknown mesh geometry. For supported geometry with helper meshes, linked libraries, hidden/excluded geometry, unsupported types, external glTF buffers, parts in multiple Blender scenes or intentional CAD cavities, use a verified read-only equivalent with explicit coverage and provenance. No silently skipping unsupported parts. Record all body counts and mapping, tool/version, actual file hashes and plan hash. If impossible: NOT RUN, not PASS; do not call the handoff verified. Never infer from the builder, screenshot, generated metadata, filenames or source table.

## Interpretation and limits

Native Blender checks actual vertex-index connectivity; disconnected native mesh islands cannot hide behind coincident edge coordinates. For STL and imported exchange meshes, exact-coordinate indexing reconstructs triangle soup/material seams without a distance weld; components connect only via full face edges, not a single vertex or arbitrary contact. Duplicate/degenerate triangles, loose geometry, nonmanifold edges/vertex fans, extra/missing IDs and duplicate IDs fail. Tiny seam gaps remain a failure for manual inspection and correction; no automatic tolerance or welding. Topological watertightness does not prove volume, lack of self-intersection, physical solidity or orientation. Exact shared edges of intended single continuous surfaces are acceptable; semantic seams or a real union still require planned role/geometry checks. Two shells may intersect geometrically and still be independent. Closed-shell success is necessary for the default mesh policy but not full asset PASS: run the separate [assembly fit and visual acceptance gate](assembly-fit.md) for full mating extents, unintended gaps/penetration/protrusion and nonlinked interference; verify other measurements and orientation separately.

## Regression

`python -B -m unittest discover -s tests` includes C2 reconstructed from the reported loft and three trim boxes (66 unique vertices, 116 triangles, 4 watertight shells). One ID passes structural inventory but must fail decomposition. Four intended IDs with reciprocal links pass.
