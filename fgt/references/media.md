# Specialized 3D workflows

## Apply the same rule by medium

- **CAD, print, recovery and scans** — count placed physical occurrences, including hidden and purchased components in scope. Separate unplaced definitions, references and uncertain scan regions. Keep measured datums, local mating surfaces, fit and clearance budgets, degrees of freedom, retention and assembly path. For photo selection, masks and calibration use the [visual plan](visual.md). Before producing a 3D model from a scan, record the supported geometry at the observed level of detail. Do not infer invisible components. If inspection reveals extra parts, revise before further modeling. Keep the native editable master.
- **Creative scenes, games and procedural work** — specify shape, scale, placement, support, pivots, materials and visibility. A continuous sculpt may be one physical object. Model separate garments and props as separate rows. Count instances after evaluation. If a runtime export merges or splits nodes, keep a lossless mapping and verify the one-to-one source. Report loss of export identity explicitly.
- **Blender cartoons and other 3D animation** — link persistent actor, set and prop IDs to shot and action IDs, frame ranges, poses, contacts, camera and visibility in `shots`. For a prop transfer, record the previous support, grasp and release frames and next support. Reuse the same ID between shots. Check visibility, contact and drift before, during and after the action in rendered frames and playback. A hidden actor stays in the asset inventory. For an empty camera-only scene use zero parts and an explicit shot record. Example with an existing prop and actor:

```json
{"id":"S2","frames":[25,72],"parts":["C1","P1"],"action":"C1 picks up P1 at frame 40","camera":"side close-up","check":"P1 stays visible and follows the hand through frame 72"}
```
