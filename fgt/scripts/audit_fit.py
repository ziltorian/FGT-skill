"""Check assembly fit evidence: whole mating extent, signed deviations and interference.

Adapters measure the reopened geometry. This tool checks coverage, numeric limits and
artifact binding; it is not a universal mesh collision or CAD contact solver.
"""
import argparse
import json
from pathlib import Path

from check_3d_table import (load, validate, require, present, nonnegative_number,
                            fit_edges, fit_limits, fit_plan, FIT_METRICS)
from audit_functional import verify_geometry, observation_state, combine


def state_for_contact(link, record):
    """Compare maxima of excess deviations to frozen limits, never anchor distance."""
    if record is None:
        return "NOT RUN", {}, "missing interface measurements"
    given = observation_state(record)
    if given == "NOT RUN":
        return given, {}, "measurement not run"
    if "fit" not in link:
        return ("FAIL" if given == "FAIL" else "NOT RUN"), {}, "no frozen extent/fit limits"
    limits = fit_limits(link)
    measured = record.get("max_deviations", {})
    require(isinstance(measured, dict) and not (measured.keys() - limits.keys())
            and all(nonnegative_number(v) for v in measured.values()),
            "invalid measured maximum deviations")
    excess = {k: {"measured": measured[k], "limit": limits[k]}
              for k in measured if measured[k] > limits[k]}
    # An observed defect fails even if the remainder of the region was not tested.
    if given == "FAIL" or excess:
        return "FAIL", excess, "observed fit defect or exceeded tolerance"
    coverage = record.get("coverage")
    extent = link["fit"]["extent"]
    if coverage not in ("point", "full_extent", "sampled_extent") or (
            coverage == "point" and extent != "point"):
        return "NOT RUN", {}, "point/incomplete coverage cannot prove extended fit"
    if not present(record.get("coverage_detail")) or set(measured) != set(limits):
        return "NOT RUN", {}, "missing region coverage or deviation measurements"
    # Bound the measurement and unsampled error, including extrema. Never assume
    # a sample count by itself establishes full extent or an error bound.
    uncertainty = record.get("uncertainty")
    if not nonnegative_number(uncertainty) or not present(record.get("bound_basis")):
        return "NOT RUN", {}, "missing justified numerical/coverage error bound"
    if any(measured[k] + uncertainty > limits[k] for k in limits):
        return "NOT RUN", {}, "upper bound crosses tolerance; refine or measure exactly"
    return "PASS", {}, "whole planned region within frozen limits"


def evaluate(doc, rows, digest, geometry, geometry_digest, evidence,
             artifact=None, stl_dir=None):
    verify_geometry(geometry, doc, rows, digest, artifact, stl_dir)
    require(isinstance(evidence, dict) and evidence.get("schema") == "FGT-fit-evidence-1"
            and evidence.get("plan_sha256") == digest
            and evidence.get("geometry_audit_sha256") == geometry_digest
            and evidence.get("units") == doc["units"], "stale/invalid fit evidence or units")
    expected = fit_edges(rows)
    records = evidence.get("interfaces")
    require(isinstance(records, list), "interfaces evidence must be an array")
    observed = {}
    for r in records:
        require(isinstance(r, dict) and all(isinstance(r.get(k), str)
                for k in ("a", "b", "type", "key")), "invalid interface evidence key")
        a, b = sorted((r["a"], r["b"]))
        e = (a, b, r["type"], r["key"])
        require(e in expected and e not in observed, f"unknown/duplicate fit interface {e}")
        observed[e] = r

    results = []
    for e, link in sorted(expected.items()):
        record = observed.get(e)
        status, excess, reason = state_for_contact(link, record)
        record = record or {}
        results.append(dict(a=e[0], b=e[1], type=e[2], key=e[3],
                            status=status, exceeded=excess, reason=reason,
                            planned_extent=link.get("fit", {}).get("extent"),
                            limits=fit_limits(link) if "fit" in link else None,
                            max_deviations=record.get("max_deviations"),
                            coverage=record.get("coverage"),
                            uncertainty=record.get("uncertainty")))

    coverage = observation_state(evidence.get("plan_review"))
    interference_e = evidence.get("interference")
    interference = observation_state(interference_e)
    if interference == "PASS" and interference_e.get("coverage") != "whole_assembly":
        interference = "NOT RUN"
    visual = observation_state(evidence.get("visual_inspection"))
    if visual == "PASS" and evidence["visual_inspection"].get("coverage") != "whole_assembly_and_critical_joints":
        visual = "NOT RUN"
    fit = combine([coverage, interference, fit_plan(rows)["status"],
                   *(r["status"] for r in results)])
    return dict(schema="FGT-fit-audit-1", plan_sha256=digest,
                geometry_audit_sha256=geometry_digest, revision=doc["revision"],
                units=doc["units"], fit_plan=fit_plan(rows)["status"], plan_review=coverage,
                interfaces=results, interference=interference, assembly_fit=fit,
                visual_acceptance=visual, fit_and_visual_acceptance=combine([fit, visual]),
                overall_asset="NOT RUN",
                limits="Checks independent measurements, coverage and hashes; no automatic proof of geometry or observation truth.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("table", type=Path)
    p.add_argument("--expect-sha256", required=True)
    p.add_argument("--geometry-audit", type=Path, required=True)
    p.add_argument("--evidence", type=Path, required=True)
    p.add_argument("--report", type=Path)
    p.add_argument("--scene", action="store_true")
    p.add_argument("--artifact", type=Path)
    p.add_argument("--stl-dir", type=Path)
    args = p.parse_args()
    try:
        require(args.report is None or not args.report.exists(), "choose fresh report path")
        doc, digest = load(args.table)
        require(digest == args.expect_sha256.lower(), "frozen SHA-256 mismatch")
        require(doc["schema"] == "FGT-1.3" and doc.get("inventory_kind", "parts") == "parts",
                "fit audit requires a physical FGT-1.3 plan")
        rows = validate(doc, args.scene)
        g, gd = load(args.geometry_audit)
        e, ed = load(args.evidence)
        result = evaluate(doc, rows, digest, g, gd, e, args.artifact, args.stl_dir)
        result["evidence_sha256"] = ed
        raw = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.report:
            with args.report.open("x", encoding="utf-8") as f:
                f.write(raw)
        print(raw, end="")
        return 0 if result["fit_and_visual_acceptance"] == "PASS" else 1
    except (ValueError, OSError, KeyError, TypeError, OverflowError) as exc:
        p.exit(2, f"NOT RUN / invalid fit evidence: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
