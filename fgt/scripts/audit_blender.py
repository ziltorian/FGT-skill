"""Run inside Blender: blender -b --python-exit-code 1 --python audit_blender.py -- TABLE ..."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from audit_geometry import plan, report, finish, sha256
import json
from mesh_topology import analyze

def audit(table,digest,artifact,scene=False):
    doc,rows,found=plan(table,digest,scene)
    artifact=Path(artifact).resolve()
    before=sha256(artifact)
    ext=artifact.suffix.lower()
    if ext==".blend":
        bpy.ops.wm.open_mainfile(filepath=str(artifact),load_ui=False,use_scripts=False)
        if len(bpy.data.scenes)!=1:
            raise ValueError("multiple native scenes need explicit all-scene coverage adapter")
        if bpy.data.libraries:
            raise ValueError("external linked Blender libraries require an independently hashed adapter")
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if ext in (".glb",".gltf"):
            if ext==".gltf":
                gltf=json.loads(artifact.read_text(encoding="utf-8"))
                if any(not b.get("uri","").startswith("data:") for b in gltf.get("buffers",[])):
                    raise ValueError("external glTF buffers are not covered by artifact digest; use GLB or audited adapter")
            bpy.ops.import_scene.gltf(filepath=str(artifact))
        elif ext==".obj":
            bpy.ops.wm.obj_import(filepath=str(artifact))
        elif ext==".fbx":
            bpy.ops.import_scene.fbx(filepath=str(artifact))
        else:
            raise ValueError("unsupported Blender input; use direct STL audit for per-ID STL")
    # Explicit names/properties only. No fuzzy guessing or filtering unknown meshes.
    # Evaluated scene occurrences include generated/instanced objects; duplicate IDs fail.
    deps=bpy.context.evaluated_depsgraph_get()
    observed=[]
    types={"MESH","CURVE","SURFACE","FONT","META","CURVES","POINTCLOUD","VOLUME","GREASEPENCIL","GPENCIL"}
    covered=set()
    for instance in deps.object_instances:
        obj=instance.object
        if obj.type not in types:
            continue
        if obj.type not in {"MESH","CURVE","SURFACE","FONT","META"}:
            raise ValueError(f"unsupported evaluated geometry {obj.type}: {obj.name}")
        if not instance.is_instance:
            covered.add(obj.original.name)
        # Non-mesh geometry is converted on an evaluated copy. Missing IDs fail.
        key=obj.get("fgt_id",obj.name)
        if not isinstance(key,str):
            key=str(key)
        mesh=obj.to_mesh()
        if mesh is None:
            raise ValueError(f"cannot evaluate {obj.name}")
        try:
            mesh.calc_loop_triangles()
            vertices=[tuple(v.co) for v in mesh.vertices]
            faces=[tuple(t.vertices) for t in mesh.loop_triangles]
            loose_edges=sum(e.is_loose for e in mesh.edges)
            observed.append(dict(id=key,object=obj.name,is_instance=bool(instance.is_instance),
                                 artifact_sha256=before,topology=analyze(vertices,faces,loose_edges,merge_exact=ext!=".blend")))
        finally:
            obj.to_mesh_clear()
    missing_scene=[o.name for o in bpy.context.scene.objects if o.type in types and o.name not in covered]
    if missing_scene:
        raise ValueError("scene geometry not evaluated (hidden/excluded/unsupported): "+", ".join(missing_scene))
    if sha256(artifact)!=before:
        raise ValueError("artifact changed during audit")
    return report(doc,rows,found,observed,dict(kind="blender-evaluated-occurrences",format=ext,
                    artifact=str(artifact),artifact_sha256=before,blender=bpy.app.version_string,
                    note="native Blender uses vertex indices; imported exchange meshes reconstruct exact-coordinate seams; render visibility and physical roles require separate review"))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("table",type=Path)
    p.add_argument("--expect-sha256",required=True)
    p.add_argument("--artifact",type=Path,required=True)
    p.add_argument("--scene",action="store_true")
    p.add_argument("--report",type=Path)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.report and args.report.exists():
        raise ValueError("choose a fresh report path")
    result=audit(args.table,args.expect_sha256,args.artifact,args.scene)
    if finish(result,args.report):
        raise RuntimeError("FGT physical decomposition FAIL")

if __name__=="__main__":
    main()
