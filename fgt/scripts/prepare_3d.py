"""Validate and freeze a revision, generating its views and a machine-readable receipt."""
import argparse
import json
from pathlib import Path
import subprocess
from check_3d_table import load, validate, require, fit_plan
from render_3d_fgt import render
from functional_contract import contract

def prepare(table, dest, scene=False, legacy_structure_only=False, require_fit=False):
    table, dest = Path(table), Path(dest)
    require(not dest.exists(), "revision directory already exists; choose a new one")
    doc, digest = load(table)
    rows=validate(doc, scene)
    plan=contract(doc,rows)
    require(plan["status"]!="FAIL", "functional plan FAIL: "+"; ".join(plan["errors"]))
    require(plan["status"]!="NOT RUN" or (legacy_structure_only and doc["schema"]!="FGT-1.3"), "functional contract required for preflight; legacy structure-only is not authorization to build")
    if require_fit:
        missing = fit_plan(rows)["missing"]
        require(not missing, "fit plan NOT RUN; add shared fit extent/region/limits: "+str(missing))
    version = subprocess.run(["dot", "-V"], capture_output=True, text=True, check=True, timeout=10)
    report = render(table, dest, expected=digest, scene=scene)
    require(load(table)[1] == digest, "table changed during preparation; discard generated views")
    receipt = dict(report, schema=doc["schema"], table=table.name,
                   scene=scene, dot_version=(version.stderr or version.stdout).strip(),
                   views=["FGT.md", "functional_graph.png"] + (["hierarchy.md","functional_routes.md"] if doc["schema"]=="FGT-1.3" else []),
                   functional_plan=plan["status"], functional_brief_review="NOT RUN", functional_completeness="NOT RUN", kinematics="NOT RUN",
                   fit_plan=fit_plan(rows)["status"], assembly_fit="NOT RUN", visual_acceptance="NOT RUN",
                   legacy_structure_only=legacy_structure_only, inspection="NOT RUN")
    (dest / "freeze.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return receipt

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--scene", action="store_true")
    parser.add_argument("--legacy-structure-only", action="store_true", help="read-only legacy diagnostic; not a validated build preflight")
    parser.add_argument("--require-fit", action="store_true", help="require frozen fit scope and tolerances for physical interfaces")
    args = parser.parse_args()
    try:
        print(json.dumps(prepare(args.table, args.dest, args.scene, args.legacy_structure_only, args.require_fit), ensure_ascii=False))
    except (ValueError, OSError, OverflowError, RecursionError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"FAIL {exc}\n")
