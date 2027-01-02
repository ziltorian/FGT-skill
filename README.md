# FGT · Functional Geometry Table v1.3.3

[Русский](#по-русски) · [Skill](fgt/SKILL.md) · [Hierarchy example](fgt/references/hierarchy-example.json) · [Functional chain example](fgt/references/functional-example.json)

FGT describes the intended artifact before authoring and independently verifies the result. A physical assembly's connectivity does not establish complete function. v1.3.2 introduced the FGT-1.3 data contract: explicit arbitrarily deep ownership paths, physical leaf inventory, an independent functional requirement/stage/route register, and hash-bound actual evidence. Kinematics is separately verified. v1.3.3 adds a separate mandatory assembly-fit gate (full region, signed gap/penetration/protrusion, interference and visual acceptance). FGT-1.3 schema, hierarchy and previous audits are retained.

## Contract

- `A` may be one silhouette proxy. Refine it into an uncounted assembly with `A.1`, `A.2`, …; refine individual branches as deeply as necessary. `B`, `C` may stay shallow. User-directed `lod.max_depth` is a budget, not a fixed skill limitation. Only physical leaves count as actual bodies. Assembly ancestry never creates physical links.
- For every in-scope function: declare input/output, indispensable intermediate roles and specific local transfers/constraints independently from the candidate model. Check planned coverage before building; audit actual leaves, contacts and routes after save and reimport. Static completeness is not movement proof.
- For verified physical work, freeze a shared `fit` specification per local interface and use `prepare_3d.py --require-fit`. Then use `audit_fit.py` against actual reopened geometry. Old tables remain structurally readable; missing fit evidence cannot pass the new gate.
- New physical authoring uses FGT-1.3. Legacy tables remain readable for structure-only diagnostics; no implicit conversion and no claim of functional verification for missing contracts.

## Use the skill

Copy the whole [fgt](fgt) directory into the agent skill directory; keep its name. Use a suitable geometry tool. Python 3.10+ and Graphviz dot suffice for plan/graph and STL audit. Blender adapter is optional for native/GLB audits. Native CAD solids require a kernel adapter.

```sh
# Structural/functional planning illustration only (not ready-to-build fit spec).
# For physical authoring add reviewed fit metadata and --require-fit.
python3 fgt/scripts/prepare_3d.py fgt/references/hierarchy-example.json views
# Choose an unused directory. Open FGT.md, functional_graph.png, hierarchy.md,
# functional_routes.md; independently compare requirements with brief.
python3 fgt/scripts/render_branch.py fgt/references/hierarchy-example.json branch-wheel --branch A.2.1 --levels 2
python3 -B -m unittest discover -s tests
```

See [assembly fit](fgt/references/assembly-fit.md), [physical contract](fgt/references/physical.md), [functional completeness](fgt/references/functional-completeness.md), [geometry audit](fgt/references/geometry-audit.md), [revisions/LOD](fgt/references/revisions.md), [graph and verification](fgt/references/graph-and-verification.md). A pure graph/legacy diagnostic may use `--legacy-structure-only`; it is not a validated physical preflight. The old spool sample [parts.json](fgt/references/parts.json) remains as a legacy regression fixture.

## По-русски

Формат FGT-1.3 сохранён: плоские устойчивые ID-пути произвольной практической глубины, логические узлы сборки и физические листья. Например, A — мотоцикл, A.2 — ходовая, A.2.1 — колесо, A.2.1.1 — покрышка. Сборка не учитывается второй физической деталью. В одной сцене допустимы A с глубокой детализацией и B, C — простые объекты.

Функциональный контракт обязателен для физических планов: сформулировать функции до моделирования, определить вход/выход и независимый перечень обязательных стадий, сопоставить реальные локальные интерфейсы. Связность через корпус или опору не означает передачу управления. Проверить фактические тела, каждую стадию и интерфейс после сохранения и импорта. Конструктивная полнота и кинематика имеют разные статусы. Старые таблицы не переделываются незаметно.

В v1.3.3 добавлена независимая проверка всего сопряжения деталей: максимальных зазоров, недопустимого проникновения, выступов и пересечений, в том числе между несвязанными деталями. Контрольная точка не доказывает корректность сопряжения.

## License

[MIT](LICENSE) · Aleksandr Ziltorian
