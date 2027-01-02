# Physical contract and schema FGT-1.3

## Authority and hierarchy

Use one editable authority. Link it with relative path, source, schema, revision, hash, scope, exclusions, assumptions and latest verification. Preserve original source/hash for read-only audits; use explicitly reviewed new schema for authoring.

One flat row array `parts` stores an explicit ownership tree. Root IDs `A`, `B`, … `AA`; any level uses positive dotted numbers: `A.2.1.1`. Every ancestor must exist. There is no hard-coded maximum nesting depth: `lod.max_depth` is the user's current budget, counting root as level 1; choose uneven depths by branch. Typical visual intent: 1–3 silhouette, ~4 game asset, much deeper engineering as needed (100+ supported). Depth is not a quality metric; quantity, physical necessity, references and tool capacity determine detail.

- `kind: "assembly"`: conceptual ownership group, has children, no physical geometry occurrence or local physical links. May carry an envelope only as planning data.
- `kind: "physical"`: actual leaf at this LOD, no children, one connected body/shell/source and delivery; separate repeat occurrences get separate IDs. `A` may be a leaf when unrefined. Only physical leaves count in BOM, geometry export, physical graph and audits. No fake intermediate physical parent.
- Refining a proxy changes its same ID to an assembly; remove proxy geometry and move physical interfaces to actual leaves. Unaffected IDs stable. See [revisions](revisions.md).
- Independent overlays, fasteners, shafts, grips, hinges and bearing balls in scope are physical leaves. A casting/continuous sculpt is one body. Paint, engraving, operations, guides, cameras/lights, rigs, collision proxies and alternate LODs are separate nonphysical specifications. Never concatenate independent bodies under one ID.

Ownership does not imply contact. Use the actual physical graph, including cross-group links. For disconnected scene islands require a world datum per island (`--scene`). Never invent edges to make connectivity pass. See [four-level example](hierarchy-example.json).

## Local interfaces

Each physical occurrence reaches the rest via actual local interfaces; one item needs a datum. Name pair/type (fixed, seated, coaxial, pivot, slide, joint, drive, fluid, guide); reverse records differ only in `to`. Distinguish parallel interfaces by shared key. A functional relationship is not automatically a physical neighbor: list intermediate parts and local transmission interfaces, never a shortcut between noncontacting endpoints. Required functional chains are in the [functional contract](functional-completeness.md). Distinguish transfer from support/constraint; e.g. trim and steering axes are separate.

- Static: derive common profiles, plane/surface/axis and extent from the same reference; an anchor locates but cannot prove a seam. Freeze shared `fit` extent, region and tolerance/limits, including expected clearance or intentional interlock. See [assembly fit](assembly-fit.md).
- CAD: actual mating surfaces, both local frames, transformed axes, contact, degrees of freedom, travel, retention, fit/clearance. A point inside a hole is not proof of contact or motion.
- Cable/tube: ports, path, outer envelope, obstacles, access and bend radius; full swept range for required motion, report sampled vs exhaustive.
- Derive dependent axes and positions from links: shaft axis from rim normal, hub center from rim center, rod coaxial to support bore. For loops solve constraints and check closure.

## Machine contract

Schema `FGT-1.3`: `revision` (positive integer), `source`, `scope`, `units`, `axes` strings, `lod: {"max_depth":4,"goal":"visual asset"}`, flat `parts` array, `functional_contract` (required for physical geometry). Optional `groups`, `language`, `assumptions`, `retired`, `helpers`, `shots`, `boundary_remaps` (for explicit refinement upgrades). Every row has `id`, `kind`, `name`, `function`, `check`; physical rows additionally nonempty `geometry` and `links`. Optional `geometry.fgt_mesh_topology: "surface"` permits one connected open manifold; default closed. Assembly rows may have envelope geometry, not export geometry or physical links.

Every link: `to`, `type`, `key` for named interface (required for functional hops), shared `anchor` 3 finite numbers, `frames` per endpoint, `rule` or `datum`; nonnegative finite `tolerance` for measurable links; optional `direction`, `highlight`, `functional_transfers`, `fit` (required for verified physical fit preflight/acceptance; old structural tables remain readable). Reciprocal data identical except `to`. `{"to":"@world","type":"placed","datum":"floor Z=0"}` is nonreciprocal and excluded from physical edge totals.

Legacy FGT-1.1/1.2 may still be read for diagnostics, with legacy IDs and no verified functional completeness; use FGT-1.3 for new authoring and explicitly restructure old plans rather than implicitly migrate them. Old frozen bytes remain immutable. Pure nonphysical graph work may use the legacy node schema with `inventory_kind: "nodes"` as a graph-only job.
