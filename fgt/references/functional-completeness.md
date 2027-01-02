# Functional completeness gate

## Design from function, not a graph already drawn

Before choosing parts, compare the brief, reference, actual system and intended LOD. Make a register of **every** in-scope function and mechanism, its input and output, stages needed to realise it, support/constraints, acceptance, and explicitly excluded functions. Use the mechanism appropriate to the object (mechanical, hydraulic, electrical, structural, signal, thermal, etc.), not a universal steering recipe. Independently review the register against the brief before freezing. A user requesting steering cannot be satisfied by a wheel-shaped ornament. A distant visual proxy can legitimately omit internals if the brief permits it; label the omitted mechanism, do not claim operation. A simple object may require only local functions. Do not turn a required chain into a local or excluded entry to get PASS.

For each function, trace actual local physical interfaces from input to output. Generic connectivity, touching, support, alignment, part names, or a pivot alone do not prove transmission. For steering: rim → spokes → hub → shaft → steering gearbox → cable → rod → link → lever → steerable output, plus distinct steering pivot/axis and mounting supports. Tilt/trim and propeller drive are different functions. A cable has both ports, path, envelope, obstacles and bend radius. Derive axes/placements from interfaces, and check actual geometry. Alternative mechanisms (e.g. hydraulic steering) use their own reviewed stages. Repeat separate required routes for branches, redundant channels or outputs; closed circuits explicitly return to the input.

## Plan schema (FGT-1.3)

`functional_contract: {"coverage_basis":"brief/reference and scope", "requirements":[...]}` is mandatory for physical plans. Each requirement: unique token `id` (letters/digits/underscore/hyphen, begins with letter), `intent`, `source` (brief/reference), `mode`.

- `mode: "local"`: local purpose, `parts` physical IDs, `acceptance`. Not a shortcut for a transfer.
- `mode: "excluded"`: `scope_reason`, `scope_authority` (explicit source/approval); no represented route, no functionality claim.
- `mode: "chain"`: `domain` control/drive/load/fluid/electrical/signal/thermal/other; physical `input`, `output`; ordered unique `required_stages` role tokens chosen independently of candidate path; `route` ordered `{"part":"A.2.1","stages":["shaft"]}`; `hops` array of `{"type":"drive","key":"shaft_gear"}` exactly one per consecutive pair; optional `constraints` array of `{"a":"A.2.1","b":"A.2.3","type":"pivot","key":"steering_axis","check":"Verify actual separate axes and travel"}`; `acceptance`; `kinematics` required/not_modeled/not_applicable (control/drive must explicitly require or exclude motion proof).
- Every stage covered exactly once and in order. Multiple adjacent stages may be embodied by one actual integral body only with `integral_reason` on its route step; inspect evidence per stage, do not hide separate components. Every route node is a physical leaf, not an ownership group. Never substitute a path via the hull, bracket, ground or hierarchy.
- Every hop must reference an actual reciprocal named local edge and contain identical shared `functional_transfers:[{"requirement":"steering","direction":["A.2.1","A.2.2"],"mode":"transmit","action":"Shaft drives gearbox input"}]` on both endpoints. `transmit` or `convert` carries the required function; `support` is allowed only for a declared load route. A support bearing can be a required constraint without transmitting steering torque. Parallel paths and axes must use distinct keys.

See [steering fixture](functional-example.json) and [hierarchy/load example](hierarchy-example.json). The checker catches missing stages/endpoints/edges, mismatched direction/role, unknown/duplicate route evidence and missing keyed constraints. Independently inspect whether all requirements and roles really come from the brief; a machine cannot infer omitted real-world mechanisms or detect invented semantics from free text. Preflight refuses missing/incomplete register; review views before build.

## Actual acceptance, separate from planned route

For each reopened native and actual delivered export run physical geometry audit, then inspect every listed stage, hop and constraint against measured geometry/appropriate tool. A nearby anchor, shell count or declaration is not a physical transmission observation. Check necessary supporting mounts, actual distinct moving axes, route/port alignment, clearance, physical contact/interface feasibility and end-to-end completeness. Never copy planned values or check status as measured data. Functional PASS cannot substitute for the independent [assembly fit gate](assembly-fit.md), which must cover full mating regions and actual interference.

Write one fresh JSON evidence file bound to exact plan digest and exact geometry audit bytes. The checker produces `functional_plan.requirements[].checks` keys (run check_3d_table.py); use that list to **schedule tests**, not populate PASS. Fields:

```json
{
  "schema":"FGT-functional-evidence-1",
  "plan_sha256":"<actual plan SHA-256>",
  "geometry_audit_sha256":"<actual geometry audit SHA-256>",
  "brief_coverage":{"status":"PASS|FAIL|NOT RUN","method":"independent brief review","observation":"specific result"},
  "requirements":[
    {"id":"steering","checks":[
      {"id":"stage:shaft:A.2.1","status":"PASS|FAIL|NOT RUN","method":"actual mesh/CAD inspection","observation":"specific measured/observed result"}
    ],"kinematics":{"status":"PASS|FAIL|NOT RUN","method":"actual motion test","observation":"specific result","range_coverage":"full_range"}}
  ]
}
```

Evidence IDs: `stage:<role>:<part>`, `hop:<from>><to>:<type>:<key>`, `constraint:<a>><b>:<type>:<key>`, `local:<part>`, `acceptance`, `scope` for reviewed exclusions. For every expected check record actual result/method/observation. Missing/unobserved is NOT RUN. A static model may PASS constructive completeness but movement stays NOT RUN, recorded as outside declared scope by kinematics_mode/kinematics_required; required dynamic proof needs actual full-range test (sampled poses are not full range). Report exclusions, distinct statuses and limits.

```sh
python /path/to/fgt/scripts/audit_functional.py /project/source/parts.json --expect-sha256 HASH --geometry-audit /project/docs/r01/native-audit.json --evidence /project/docs/r01/native-functional-evidence.json --report /project/docs/r01/native-functional-audit.json
```

For moved artifact, supply `--artifact` or `--stl-dir`; use `--scene` consistently. Source/export hashes and leaf inventory must still match the geometry audit. For CAD use a read-only kernel adapter with the same report structure, distinguishing solid bodies from boundary shells, complete artifact hashes and actual observations. If cannot inspect a format, mark NOT RUN. Do not mark full delivery verified. Evidence checker validates coverage and binding, not whether textual observations were truthful or whether a mechanism truly works; independent review and real measurements remain mandatory.
