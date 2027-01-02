"""Check FGT-1.2 or FGT-1.1 structure and a separately extracted ID inventory. Python 3.10+."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
from hierarchy import hierarchy, valid_path
from functional_contract import contract


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key {key}")
        result[key] = value
    return result


def load(path):
    data = path.read_bytes()
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_fields), hashlib.sha256(data).hexdigest()


def present(value):
    return isinstance(value, str) and bool(value.strip())


def valid_id(key):
    return present(key) and re.fullmatch(r"[A-Z]+[1-9][0-9]*(?:\.[1-9][0-9]*)*", key)


# Fit metadata extends FGT-1.3 without changing its structural schema.
FIT_EXTENTS = ("point", "edge", "surface", "axis", "volume")
FIT_METRICS = ("gap", "penetration", "protrusion")


def nonnegative_number(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def fit_limits(link):
    fit = link.get("fit")
    require(isinstance(fit, dict) and fit.get("extent") in FIT_EXTENTS
            and present(fit.get("region")), "fit requires extent and planned region/reference")
    tolerance = fit.get("tolerance", link.get("tolerance"))
    limits = fit.get("limits", {})
    require(isinstance(limits, dict) and not (limits.keys() - set(FIT_METRICS)),
            "invalid fit limits")
    result = {k: limits.get(k, tolerance) for k in FIT_METRICS}
    require(all(nonnegative_number(v) for v in result.values()),
            "fit requires finite nonnegative tolerances for all three deviations")
    return result


def fit_edges(rows):
    """Unique, keyed, non-world physical interfaces. Ownership is not a fit."""
    return {(a, l["to"], l["type"], l.get("key", "")): l
            for a, r in rows.items() for l in r["links"]
            if l["to"] != "@world" and a < l["to"]}


def fit_plan(rows):
    missing = [list(e) for e, l in fit_edges(rows).items() if "fit" not in l]
    return {"status": "NOT RUN" if missing else "PASS",
            "missing": missing, "limits": "Explicit planned extent/limits only; review intended fit independently."}


def validate(doc, scene=False):
    require(isinstance(doc, dict) and doc.get("schema") in ("FGT-1.1", "FGT-1.2", "FGT-1.3"),
            "expected FGT-1.3, FGT-1.2 or FGT-1.1")
    require(doc.get("inventory_kind", "parts") in ("parts", "nodes"), "invalid inventory_kind")
    groups = doc.get("groups", {})
    require(isinstance(groups, dict) and all(re.fullmatch("[A-Z]+", k) and present(v)
                                            for k, v in groups.items()), "invalid group labels")
    require(type(doc.get("revision")) is int and doc["revision"] > 0, "positive integer revision required")
    for field in ("source", "scope", "units", "axes"):
        require(present(doc.get(field)), f"missing {field}")
    json.dumps(doc, allow_nan=False)
    parts, retired, shots = doc.get("parts"), doc.get("retired", []), doc.get("shots", [])
    require(isinstance(parts, list) and isinstance(shots, list) and (parts or shots), "expected parts or shots")
    modern=doc["schema"]=="FGT-1.3"
    id_ok=valid_path if modern else valid_id
    require(isinstance(retired, list) and all(id_ok(i) for i in retired)
            and len(set(retired)) == len(retired), "invalid retired IDs")
    retired = set(retired)
    if modern:
        all_rows,physical,_=hierarchy(doc)
        require(not (retired & all_rows.keys()),"active hierarchy ID is retired")
        for key,row in all_rows.items():
            for field in ("name","function","check"):
                require(present(row.get(field)), f"{key} missing {field}")
        parts=list(physical.values())
    rows = {}
    for row in parts:
        require(isinstance(row, dict) and id_ok(row.get("id")), "invalid row or ID")
        key = row["id"]
        require(key not in rows and key not in retired, f"duplicate or retired ID {key}")
        for field in ("name", "function", "check"):
            require(present(row.get(field)), f"{key} missing {field}")
        require(isinstance(row.get("geometry"), dict) and row["geometry"], f"{key} missing geometry")
        require(row["geometry"].get("fgt_mesh_topology", "closed") in ("closed", "surface"), f"{key} invalid geometry.fgt_mesh_topology")
        require(isinstance(row.get("links"), list) and row["links"], f"{key} missing links")
        rows[key] = row
    edges, neighbors, datums = {}, {i: set() for i in rows}, set()
    for key, row in rows.items():
        for link in row["links"]:
            require(isinstance(link, dict), f"{key} invalid link")
            target, kind, port = link.get("to"), link.get("type"), link.get("key", "")
            require(present(target) and target != key and (target in rows or target == "@world"),
                    f"{key} bad target {target}")
            require(present(kind) and isinstance(port, str), f"{key} invalid type/key")
            if "anchor" in link:
                xyz = link["anchor"]
                require(isinstance(xyz, list) and len(xyz) == 3 and
                        all(type(x) in (int, float) and math.isfinite(x) for x in xyz), f"{key} bad anchor")
            else:
                require(present(link.get("datum")) or present(link.get("rule")) or
                        (isinstance(link.get("frames"), dict) and link["frames"]),
                        f"{key} missing interface reference")
            if "direction" in link:
                require(target != "@world" and link["direction"] in ([key, target], [target, key]),
                        f"{key} invalid direction to {target}")
            if "highlight" in link:
                require(type(link["highlight"]) is bool, f"{key} invalid highlight")
            if "tolerance" in link:
                t = link["tolerance"]
                require(type(t) in (int, float) and math.isfinite(t) and t >= 0, f"{key} bad tolerance")
            if "fit" in link:
                require(target != "@world", "fit describes two physical parts, not a world datum")
                fit_limits(link)
            edge = (key, target, kind, port)
            require(edge not in edges, f"duplicate interface {edge}")
            edges[edge] = {k: v for k, v in link.items() if k != "to"}
            if target == "@world":
                datums.add(key)
            else:
                neighbors[key].add(target)
    for (a, b, kind, port), data in edges.items():
        if b != "@world":
            require(edges.get((b, a, kind, port)) == data, f"unmatched reverse {a} / {b}")
    if rows:
        pending = list(datums) if scene else [next(iter(rows))]
        reached = set()
        while pending:
            node = pending.pop()
            if node not in reached:
                reached.add(node)
                pending.extend(neighbors[node] - reached)
        require(reached == rows.keys(), f"disconnected or unanchored IDs {sorted(rows.keys() - reached)}")
    seen_shots = set()
    for shot in shots:
        require(isinstance(shot, dict) and present(shot.get("id")) and shot["id"] not in seen_shots,
                "invalid or duplicate shot")
        seen_shots.add(shot["id"])
        frames, subjects = shot.get("frames"), shot.get("parts")
        require(isinstance(frames, list) and len(frames) == 2 and all(type(i) is int for i in frames)
                and frames[0] <= frames[1], "invalid shot frame interval")
        require(isinstance(subjects, list) and all(present(i) and i in rows for i in subjects)
                and len(subjects) == len(set(subjects)), "invalid shot participants")
        require(all(present(shot.get(f)) for f in ("action", "camera", "check")), "incomplete shot")
    return rows


def compare(doc, previous=None, inventory=None, scene=False):
    rows = validate(doc, scene)
    result = {"parts": len(rows), "revision": doc["revision"], "structure": "PASS",
              "identity": "NOT RUN", "decomposition": "NOT RUN", "functional_completeness": "NOT RUN",
              "kinematics": "NOT RUN", "assembly_fit": "NOT RUN",
              "visual_acceptance": "NOT RUN", "overall_asset": "NOT RUN"}
    result["fit_plan"] = fit_plan(rows)
    result["functional_plan"]=contract(doc,rows)
    if doc["schema"]=="FGT-1.3": result["hierarchy_nodes"]=len(doc["parts"])
    if previous is not None:
        old = validate(previous, scene)
        old_all={r["id"]:r for r in previous["parts"]}
        new_all={r["id"]:r for r in doc["parts"]}
        removed = old_all.keys() - new_all.keys()
        if doc["schema"]==previous["schema"]=="FGT-1.3":
            result["expanded"]={k:sorted(i for i in rows if i.startswith(k+".")) for k in old.keys() & new_all.keys() if new_all[k]["kind"]=="assembly"}
            result["collapsed"]=sorted(k for k in rows if k in old_all and old_all[k]["kind"]=="assembly")
            result["added_leaves"]=sorted(rows.keys()-old.keys())
            result["removed_leaves"]=sorted(old.keys()-rows.keys())
            # Expand old endpoint IDs to the actual leaves at the new LOD.
            # Preserve exact boundary interface keys/types or explicitly map changed interfaces.
            def endpoints(k):
                if k=="@world":return {"@world"}
                if k in rows:return {k}
                if k in result["expanded"]:return set(result["expanded"][k])
                return set()
            actual={(a,l["to"],l["type"],l.get("key","")) for a,r in rows.items() for l in r["links"]}
            remaps=doc.get("boundary_remaps",[])
            require(isinstance(remaps,list),"boundary_remaps must be an array")
            explicit={}
            for rec in remaps:
                require(isinstance(rec,dict) and present(rec.get("reason")),"boundary remap requires reason")
                def edge(obj):
                    require(isinstance(obj,dict) and all(isinstance(obj.get(k),str) for k in ("a","b","type","key")),"invalid boundary remap edge")
                    return tuple(obj[k] for k in ("a","b","type","key"))
                prior,new=edge(rec.get("from")),edge(rec.get("to"))
                require(prior not in explicit,"duplicate boundary remap")
                explicit[prior]=new
            boundary=[]
            for a in result["expanded"]:
                for l in old[a]["links"]:
                    b,kind,key=l["to"],l["type"],l.get("key","")
                    aa,bb=endpoints(a),endpoints(b)
                    if not bb: continue  # actual retired counterpart; retirement checked below
                    prior=(a,b,kind,key)
                    targets=[e for e in actual if e[0] in aa and e[1] in bb and e[2:]==(kind,key)]
                    if not targets and prior in explicit:
                        e=explicit[prior]
                        require(e in actual and e[0] in aa and e[1] in bb,f"invalid explicit boundary remap {prior}")
                        targets=[e]
                    require(bool(targets),f"unmapped boundary after refinement: {prior}")
                    boundary.append(dict(previous=prior,current=sorted(targets)))
            result["refined_boundaries"]=boundary
        require(doc["revision"] > previous["revision"], "revision did not advance")
        require((set(previous.get("retired", [])) | removed) <= set(doc.get("retired", [])),
                "lost retirement history or unrecorded removal")
        result.update(added=sorted(new_all.keys() - old_all.keys()), removed=sorted(removed),
                      changed=sorted(i for i in new_all.keys() & old_all.keys() if new_all[i] != old_all[i]))
    if inventory is not None:
        require(isinstance(inventory, list) and all(present(i) for i in inventory), "invalid inventory")
        actual = Counter(inventory)
        missing, extra = sorted(rows.keys() - actual.keys()), sorted(actual.keys() - rows.keys())
        duplicates = sorted(i for i, count in actual.items() if count > 1)
        require(not (missing or extra or duplicates), f"{missing=} {extra=} {duplicates=}")
        result["inventory_match"] = True
        result["identity"] = "PASS"
    return result


def main(*, summary=False):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path)
    parser.add_argument("--expect-sha256", help="digest frozen before authoring")
    parser.add_argument("--scene", action="store_true", help="require a world datum per independent island")
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--inventory", type=Path)
    parser.add_argument("--require-functional", action="store_true", help="fail unless declared functional plan is complete (not actual proof)")
    args = parser.parse_args()
    try:
        doc, digest = load(args.table)
        if args.expect_sha256 is not None:
            require(digest == args.expect_sha256.lower(), "frozen SHA-256 mismatch")
        data = {}
        for key in ("previous", "inventory"):
            path = getattr(args, key)
            if path:
                data[key] = load(path)[0]
                require(data[key] is not None, f"null {key}")
        result = compare(doc, scene=args.scene, **data)
        if summary:
            print(f"Structure PASS | revision {doc['revision']} | {result['parts']} parts | SHA-256 {digest}")
            print("IDs", "PASS" if args.inventory else "NOT RUN", "| geometry and visual checks NOT RUN")
            print("Functional plan", result["functional_plan"]["status"], "| functional completeness NOT RUN")
        else:
            print(json.dumps(dict(result, sha256=digest), ensure_ascii=False))
        if result["functional_plan"]["status"]=="FAIL" or ((args.require_functional or doc["schema"]=="FGT-1.3") and result["functional_plan"]["status"]=="NOT RUN"):
            parser.exit(1,"FAIL functional plan: "+"; ".join(result["functional_plan"]["errors"])+"\n")
    except (ValueError, OSError, OverflowError, RecursionError) as exc:
        parser.exit(1, f"FAIL {exc}\n")


if __name__ == "__main__":
    main()
