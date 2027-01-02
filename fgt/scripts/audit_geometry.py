"""Mandatory physical decomposition gate for actual per-ID STL files.
Also used by audit_blender.py for native and exchange meshes."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import sys

from check_3d_table import load, validate, require
from functional_contract import contract
from mesh_topology import analyze, problems


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stl_triangles(data):
    """Binary and ASCII STL; strict facet parsing, no silent skipping."""
    if len(data) >= 84:
        count = struct.unpack_from("<I", data, 80)[0]
        if len(data) == 84 + 50*count:
            for i in range(count):
                values = struct.unpack_from("<12fH", data, 84+50*i)
                yield (values[3:6], values[6:9], values[9:12])
            return
    try:
        lines = [s.strip() for s in data.decode("utf-8-sig").splitlines() if s.strip()]
    except UnicodeDecodeError as exc:
        raise ValueError("invalid STL length or encoding") from exc
    # STL may contain multiple named solids; names do not establish identities.
    i = 0
    while i < len(lines):
        require(lines[i].split()[0].lower() == "solid", "expected ASCII STL solid")
        i += 1
        while i < len(lines) and lines[i].split()[0].lower() != "endsolid":
            block = lines[i:i+7]
            require(len(block)==7 and block[0].lower().startswith("facet normal ")
                    and block[1].lower()=="outer loop" and block[5].lower()=="endloop"
                    and block[6].lower()=="endfacet", "malformed ASCII STL facet")
            tri = []
            for line in block[2:5]:
                words=line.split()
                require(len(words)==4 and words[0].lower()=="vertex", "malformed STL vertex")
                tri.append(tuple(float(x) for x in words[1:]))
            yield tri
            i += 7
        require(i < len(lines), "unterminated ASCII STL solid")
        i += 1


def mesh_from_stl(path):
    verts, faces = [], []
    for tri in stl_triangles(Path(path).read_bytes()):
        faces.append(tuple(range(len(verts),len(verts)+3)))
        verts.extend(tri)
    return verts,faces


def plan(table, digest, scene=False):
    doc, found = load(Path(table))
    require(found == digest.lower(), "frozen SHA-256 mismatch")
    require(doc.get("inventory_kind","parts")=="parts", "physical parts required, not graph nodes")
    rows=validate(doc,scene)
    # Geometry can diagnose even a functionally incomplete plan; never certify its function.
    return doc,rows,found


def report(doc, rows, digest, observed, source):
    """observed: list of independently measured actual occurrences, never a dict keyed by ID."""
    actual = Counter(r["id"] for r in observed)
    missing = sorted(set(rows)-set(actual))
    extra = sorted(set(actual)-set(rows))
    duplicates = {k:n for k,n in sorted(actual.items()) if n>1}
    identity_ok = not (missing or extra or duplicates)
    for item in observed:
        key=item["id"]
        row=rows.get(key)
        topology=row["geometry"].get("fgt_mesh_topology","closed") if row is not None else "closed"
        item["expected_topology"]=topology
        item["errors"]=problems(item["topology"],topology)
        if topology not in ("closed","surface"):
            item["errors"].append("invalid geometry.fgt_mesh_topology (closed or surface)")
        if row is None:
            item["errors"].append("unregistered occurrence ID")
        if actual[key] > 1:
            item["errors"].append("duplicate occurrence ID")
    component_ok=identity_ok and not any(i["errors"] for i in observed)
    return dict(schema="FGT-geometry-audit-1",plan_sha256=digest,revision=doc["revision"],
                source=source, identity="PASS" if identity_ok else "FAIL",
                decomposition="PASS" if component_ok else "FAIL",
                expected_occurrences=len(rows),actual_occurrences=len(observed),
                actual_connected_shells=sum(r["topology"]["component_count"] for r in observed),
                missing=missing,extra=extra,duplicates=duplicates,occurrences=observed,
                functional_plan=contract(doc,rows)["status"], functional_completeness="NOT RUN", kinematics="NOT RUN", assembly_fit="NOT RUN", visual_acceptance="NOT RUN", overall_asset="NOT RUN",
                limits="Face-edge-connected analysis (see occurrence index_method), not boolean union, CAD solid classification, semantic part recognition, contact, penetration, dimensions or visual inspection.")


def stl_audit(table, digest, directory, scene=False, id_map=None):
    doc, rows, found=plan(table,digest,scene)
    directory=Path(directory)
    require(directory.is_dir(),"STL directory not found")
    # Recurse, retaining duplicate filename stems and unexpected STL files.
    files=sorted(p for p in directory.rglob("*") if p.is_file() and p.suffix.lower()==".stl")
    observed=[]
    source=dict(kind="per-id-stl-directory",path=str(directory))
    mapping=None
    if id_map is not None:
        id_map=Path(id_map).resolve()
        try: map_rel=id_map.relative_to(directory.resolve()).as_posix()
        except ValueError: raise ValueError("ID mapping must be stored inside STL directory")
        mapping,map_digest=load(id_map)
        require(isinstance(mapping,dict) and all(isinstance(k,str) and isinstance(v,str) and v for k,v in mapping.items()),"invalid per-file ID map")
        require(set(mapping)=={p.relative_to(directory).as_posix() for p in files},"ID mapping must cover exact actual STL file set")
        source.update(id_map=map_rel,id_map_sha256=map_digest)
    for p in files:
        before=sha256(p)
        vertices,faces=mesh_from_stl(p)
        require(sha256(p)==before,f"artifact changed during audit: {p}")
        rel=p.relative_to(directory).as_posix()
        observed.append(dict(id=mapping[rel] if mapping is not None else p.stem,artifact=rel,artifact_sha256=before,
                             topology=analyze(vertices,faces)))
    if mapping is not None: require(sha256(id_map)==source["id_map_sha256"],"ID map changed during audit")
    return report(doc,rows,found,observed,source)


def finish(result, dest=None):
    raw=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
    if dest:
        with Path(dest).open("x",encoding="utf-8") as f:
            f.write(raw)
    else:
        print(raw,end="")
    print(f"Identity {result['identity']} | decomposition {result['decomposition']} | "
          f"expected {result['expected_occurrences']} | actual IDs {result['actual_occurrences']} | "
          f"shells {result['actual_connected_shells']}",file=sys.stderr)
    for part in result["occurrences"]:
        if part["errors"]:
            print(f"{part['id']}: {'; '.join(part['errors'])}",file=sys.stderr)
    return 0 if result["decomposition"]=="PASS" else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("table",type=Path)
    p.add_argument("--expect-sha256",required=True)
    p.add_argument("--stl-dir",type=Path,required=True)
    p.add_argument("--id-map",type=Path,help="optional lossless actual relative STL path -> full physical ID JSON inside directory")
    p.add_argument("--scene",action="store_true")
    p.add_argument("--report",type=Path)
    args=p.parse_args()
    try:
        require(args.report is None or not args.report.exists(),"choose a fresh report path")
        result=stl_audit(args.table,args.expect_sha256,args.stl_dir,args.scene,args.id_map)
        return finish(result,args.report)
    except (ValueError,OSError,OverflowError) as exc:
        p.exit(2,f"NOT RUN / invalid evidence: {exc}\n")

if __name__=="__main__":
    sys.exit(main())
