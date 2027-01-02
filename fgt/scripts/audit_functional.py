"""Validate functional completeness evidence against frozen plan and actual artifact hashes.

The tool checks coverage, identities and provenance, not semantic truth or kinematics.
A human/agent must independently inspect real geometry and record observations.
"""
import argparse
import json
from pathlib import Path
from collections import Counter
from check_3d_table import load, validate, require
from functional_contract import contract, text
from audit_geometry import sha256

STATES=("PASS","FAIL","NOT RUN")

def verify_geometry(g,doc,rows,digest,artifact=None,stl_dir=None):
    require(g.get("schema")=="FGT-geometry-audit-1" and g.get("plan_sha256")==digest and g.get("revision")==doc["revision"],"stale or invalid geometry audit")
    require(g.get("identity")=="PASS" and g.get("decomposition")=="PASS","actual identity/decomposition must PASS first")
    obs=g.get("occurrences")
    require(isinstance(obs,list) and all(isinstance(o,dict) and text(o.get("id")) and not o.get("errors")
                 and isinstance(o.get("topology"),dict) and o["topology"].get("component_count")==1 for o in obs),"incomplete geometry audit occurrences")
    require(Counter(o["id"] for o in obs)==Counter(rows.keys()),"geometry audit must cover exact physical leaves")
    src=g.get("source",{})
    kind=src.get("kind")
    if kind=="per-id-stl-directory":
        require(artifact is None,"use --stl-dir for STL")
        folder=Path(stl_dir or src["path"])
        files={p.relative_to(folder).as_posix():p for p in folder.rglob("*") if p.is_file() and p.suffix.lower()==".stl"}
        expected={o.get("artifact"):o.get("artifact_sha256") for o in obs}
        require(len(expected)==len(obs) and files.keys()==expected.keys(),"STL artifact set changed")
        require(all(sha256(p)==expected[k] for k,p in files.items()),"STL artifact hash changed")
        if "id_map" in src:
            mapping,md=load(folder/src["id_map"])
            require(md==src.get("id_map_sha256") and mapping=={o["artifact"]:o["id"] for o in obs},"STL ID map changed")
    elif kind in ("blender-evaluated-occurrences","native-cad-audited-occurrences"):
        require(stl_dir is None,"use --artifact for single file")
        file=Path(artifact or src["artifact"])
        dig=sha256(file)
        require(dig==src.get("artifact_sha256") and all(o.get("artifact_sha256")==dig for o in obs),"artifact digest changed")
    else:
        raise ValueError("unsupported geometry audit artifact binding")
    return True

def observation_state(item):
    if item is None:return "NOT RUN"
    require(isinstance(item,dict) and item.get("status") in STATES,"invalid evidence status")
    status=item["status"]
    if status!="NOT RUN":
        require(text(item.get("method")) and text(item.get("observation")),"PASS/FAIL requires method and observed evidence")
    return status

def combine(states):
    return "FAIL" if "FAIL" in states else ("NOT RUN" if "NOT RUN" in states else "PASS")

def evaluate(doc,rows,digest,geometry,geometry_digest,evidence,artifact=None,stl_dir=None):
    plan=contract(doc,rows)
    if plan["status"]!="PASS":
        return dict(functional_plan=plan["status"],functional_completeness="FAIL" if plan["status"]=="FAIL" else "NOT RUN",
                    kinematics="NOT RUN",errors=plan["errors"],assembly_fit="NOT RUN",visual_acceptance="NOT RUN",overall_asset="NOT RUN",requirements=[])
    verify_geometry(geometry,doc,rows,digest,artifact,stl_dir)
    require(isinstance(evidence,dict) and evidence.get("schema")=="FGT-functional-evidence-1"
            and evidence.get("plan_sha256")==digest and evidence.get("geometry_audit_sha256")==geometry_digest,
            "stale or invalid functional evidence (bind to exact plan and geometry audit bytes)")
    coverage=observation_state(evidence.get("brief_coverage"))
    records=evidence.get("requirements")
    require(isinstance(records,list),"evidence requirements must be a list")
    by_id={}
    expected_ids={r["id"] for r in plan["requirements"]}
    for r in records:
        require(isinstance(r,dict) and isinstance(r.get("id"),str) and r["id"] in expected_ids and r["id"] not in by_id,
                "unknown or duplicate requirement evidence")
        by_id[r["id"]]=r
    results=[];functional=[coverage];motion=[]
    for req in plan["requirements"]:
        rid=req["id"]; e=by_id.get(rid,{})
        observations=e.get("checks",[])
        require(isinstance(observations,list),"requirement checks must be a list")
        mapping={}
        for o in observations:
            require(isinstance(o,dict) and isinstance(o.get("id"),str) and o["id"] in req["checks"] and o["id"] not in mapping,
                    f"{rid}: unknown or duplicate evidence check")
            mapping[o["id"]]=o
        checked=[dict(id=k,status=observation_state(mapping.get(k))) for k in req["checks"]]
        status=combine([c["status"] for c in checked])
        functional.append(status)
        kin="NOT APPLICABLE"
        if req["kinematics"]=="required":
            o=e.get("kinematics")
            kin=observation_state(o)
            if kin=="PASS" and o.get("range_coverage")!="full_range":kin="NOT RUN"
            motion.append(kin)
        elif req["kinematics"]=="not_modeled":
            kin="NOT RUN"
        results.append(dict(id=rid,mode=req["mode"],functional_completeness=("EXCLUDED" if req["mode"]=="excluded" and status=="PASS" else status),
                            checks=checked,kinematics=kin,kinematics_mode=req["kinematics"]))
    return dict(schema="FGT-functional-audit-1",plan_sha256=digest,geometry_audit_sha256=geometry_digest,
                revision=doc["revision"],functional_plan="PASS",brief_coverage=coverage,
                functional_completeness=combine(functional),
                kinematics=combine(motion) if motion else ("NOT RUN" if any(r["kinematics_mode"]=="not_modeled" for r in results) else "NOT APPLICABLE"),
                kinematics_required=bool(motion),
                requirements=results,assembly_fit="NOT RUN",visual_acceptance="NOT RUN",overall_asset="NOT RUN",
                limits="Checks declared routes and independently recorded observations; no automatic semantic, physical contact, transmission or simulation proof.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("table",type=Path);p.add_argument("--expect-sha256",required=True)
    p.add_argument("--geometry-audit",type=Path,required=True);p.add_argument("--evidence",type=Path,required=True)
    p.add_argument("--report",type=Path);p.add_argument("--scene",action="store_true")
    p.add_argument("--artifact",type=Path);p.add_argument("--stl-dir",type=Path)
    args=p.parse_args()
    try:
        require(args.report is None or not args.report.exists(),"choose fresh report path")
        doc,digest=load(args.table);require(digest==args.expect_sha256.lower(),"frozen SHA-256 mismatch")
        rows=validate(doc,args.scene)
        g,g_digest=load(args.geometry_audit);e,e_digest=load(args.evidence)
        result=evaluate(doc,rows,digest,g,g_digest,e,args.artifact,args.stl_dir)
        result["evidence_sha256"]=e_digest
        raw=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
        if args.report:
            with args.report.open("x",encoding="utf-8") as f:f.write(raw)
        print(raw,end="")
        return 0 if result["functional_completeness"]=="PASS" and (not result.get("kinematics_required") or result["kinematics"]=="PASS") else 1
    except (ValueError,OSError,KeyError,TypeError,OverflowError) as exc:
        p.exit(2,f"NOT RUN / invalid evidence: {exc}\n")

if __name__=="__main__":
    raise SystemExit(main())
