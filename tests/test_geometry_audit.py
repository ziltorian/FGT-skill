"""Regression for false PASS of an ID hiding four independent mesh components."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"fgt/scripts"))
from audit_geometry import mesh_from_stl, stl_audit
from check_3d_table import compare, load
from mesh_topology import analyze, problems


def cowling():
    profiles=[(.94,.36,.42),(1.02,.48,.53),(1.38,.52,.58),(1.50,.46,.52),(1.59,.34,.43)]
    verts=[]
    for y,w,d in profiles:
        ch=min(w,d)*.22
        ring=[(-w/2+ch,y,-d/2),(w/2-ch,y,-d/2),(w/2,y,-d/2+ch),
              (w/2,y,d/2-ch),(w/2-ch,y,d/2),(-w/2+ch,y,d/2),
              (-w/2,y,d/2-ch),(-w/2,y,-d/2+ch)]
        verts.extend((x,yy,z-3.59) for x,yy,z in ring)
    faces=[]
    for i in range(4):
        for j in range(8):
            a=i*8+j;b=i*8+(j+1)%8;c=b+8;d=a+8
            faces.extend(((a,b,c),(a,c,d)))
    verts.extend([(0,.94,-3.59),(0,1.59,-3.59)])
    for j in range(8):
        faces.extend(((40,(j+1)%8,j),(41,32+j,32+(j+1)%8)))
    return verts,faces


def box(size,center):
    x,y,z=[v/2 for v in size];a,b,c=center
    verts=[(a+dx,b+dy,c+dz) for dx,dy,dz in [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
                                             (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]]
    faces=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),
           (2,3,7),(2,7,6),(3,0,4),(3,4,7)]
    return verts,faces


def join(meshes):
    v=[];f=[]
    for verts,faces in meshes:
        n=len(v);v.extend(verts);f.extend(tuple(n+i for i in face) for face in faces)
    return v,f


def write_stl(path,mesh,ascii=False):
    verts,faces=mesh
    if ascii:
        lines=["solid fixture"]
        for f in faces:
            lines.extend(["facet normal 0 0 0","outer loop"])
            lines.extend("vertex "+" ".join(map(str,verts[i])) for i in f)
            lines.extend(["endloop","endfacet"])
        lines.append("endsolid fixture")
        Path(path).write_text("\n".join(lines)+"\n")
    else:
        data=bytearray(80);data.extend(struct.pack("<I",len(faces)))
        for f in faces:
            data.extend(struct.pack("<12fH",0,0,0,*(x for i in f for x in verts[i]),0))
        Path(path).write_bytes(data)


def sample():
    return [cowling(),box((.018,.035,.42),(.265,1.23,-3.59)),
            box((.018,.035,.42),(-.265,1.23,-3.59)),box((.30,.055,.035),(0,1.58,-3.59))]


def table(split=False):
    rows=[dict(id="C2",name="Cowling",function="Cover engine",geometry={"shape":"loft"},
               check="One connected closed shell",links=[{"to":"@world","type":"placed","datum":"fixture"}])]
    if split:
        for i,name in enumerate(("left trim","right trim","top trim"),1):
            k=f"C2.{i}"
            rows[0]["links"].append(dict(to=k,type="fixed",rule="trim on cover"))
            rows.append(dict(id=k,name=name,function="decorative trim",geometry={"shape":"box"},
                            check="separate closed shell",links=[dict(to="C2",type="fixed",rule="trim on cover")]))
    return {"schema":"FGT-1.2","revision":6 if split else 5,"source":"C2 defect reproduction from user-provided code and counts (subsystem only)",
            "scope":"synthetic topology fixture; not original Coastal Runner STL","units":"m","axes":"XYZ","parts":rows}


def fixture(root):
    root=Path(root)
    for split,dirname in [(False,"bad"),(True,"fixed")]:
        out=root/dirname;out.mkdir(parents=True,exist_ok=True)
        (out/"parts.json").write_text(json.dumps(table(split),indent=2)+"\n")
        meshdir=out/"stl";meshdir.mkdir(exist_ok=True)
        if split:
            for idx,mesh in enumerate(sample()):
                write_stl(meshdir/("C2.stl" if idx==0 else f"C2.{idx}.stl"),mesh)
        else:
            write_stl(meshdir/"C2.stl",join(sample()))


class GeometryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        fixture(self.root)
    def audit(self,mode):
        folder=self.root/mode
        return stl_audit(folder/"parts.json",hashlib.sha256((folder/"parts.json").read_bytes()).hexdigest(),folder/"stl")
    def test_reported_cowling_exact_counts_fails_even_when_identity_passes(self):
        old=compare(table(),inventory=["C2"])
        self.assertEqual(old["identity"],"PASS")
        self.assertEqual(old["decomposition"],"NOT RUN")
        result=self.audit("bad")
        self.assertEqual(result["identity"],"PASS")
        self.assertEqual(result["decomposition"],"FAIL")
        s=result["occurrences"][0]["topology"]
        self.assertEqual((s["vertices"],s["triangles"],s["component_count"]),(66,116,4))
        self.assertEqual(sorted((x["vertices"],x["triangles"]) for x in s["components"]),[(8,12)]*3+[(42,80)])
        self.assertTrue(all(c["watertight"] for c in s["components"]))
    def test_split_four_ids_pass(self):
        r=self.audit("fixed")
        self.assertEqual((r["identity"],r["decomposition"],r["actual_connected_shells"]),("PASS","PASS",4))
    def test_cli_status_and_fresh_report(self):
        script=Path(__file__).resolve().parents[1]/"fgt/scripts/audit_geometry.py"
        for mode,code in (("bad",1),("fixed",0)):
            folder=self.root/mode;table=folder/"parts.json";out=folder/"audit.json"
            cmd=[sys.executable,str(script),str(table),"--expect-sha256",hashlib.sha256(table.read_bytes()).hexdigest(),"--stl-dir",str(folder/"stl"),"--report",str(out)]
            p=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(p.returncode,code,p.stdout+p.stderr)
            self.assertEqual(json.loads(out.read_text())["decomposition"],"FAIL" if code else "PASS")
            p=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(p.returncode,2)
    def test_ascii_stl(self):
        p=self.root/"bad"/"stl"/"C2.stl"
        write_stl(p,join(sample()),ascii=True)
        self.assertEqual(self.audit("bad")["actual_connected_shells"],4)
    def test_material_seam_duplicate_vertices_pass(self):
        # STL duplicates all face vertices. Exact indexing reconstructs a single body.
        write_stl(self.root/"bad"/"stl"/"C2.stl",cowling())
        r=self.audit("bad")
        self.assertEqual(r["decomposition"],"PASS")
        self.assertEqual(r["occurrences"][0]["topology"]["vertices"],42)
    def test_native_index_separation_not_hidden_by_exact_seams(self):
        v,f=cowling();soup=[v[i] for tri in f for i in tri];faces=[tuple(range(i,i+3)) for i in range(0,len(soup),3)]
        self.assertEqual(analyze(soup,faces)["component_count"],1)
        self.assertEqual(analyze(soup,faces,merge_exact=False)["component_count"],80)
        self.assertTrue(problems(analyze(soup,faces,merge_exact=False)))
    def test_point_contact_not_connected(self):
        s=analyze(*join([box((2,2,2),(0,0,0)),box((2,2,2),(2,2,2))]))
        self.assertEqual(s["component_count"],2)
        self.assertTrue(problems(s))
    def test_edge_contact_nonmanifold_fails(self):
        s=analyze(*join([box((2,2,2),(0,0,0)),box((2,2,2),(2,2,0))]))
        self.assertTrue(problems(s))
    def test_intersect_without_shared_edge_not_joined(self):
        s=analyze(*join([box((2,2,2),(0,0,0)),box((2,2,2),(1,0,0))]))
        self.assertEqual(s["component_count"],2)
    def test_near_but_separate_no_implicit_weld(self):
        s=analyze(*join([box((2,2,2),(0,0,0)),box((2,2,2),(2+1e-10,0,0))]))
        self.assertEqual(s["component_count"],2)
    def test_duplicate_identical_body(self):
        m=box((2,2,2),(0,0,0))
        s=analyze(*join([m,m]))
        self.assertGreater(s["duplicate_triangles"],0)
        self.assertTrue(problems(s))
    def test_open_surface_explicit(self):
        v,f=box((2,2,2),(0,0,0));s=analyze(v,f[:-2])
        self.assertTrue(problems(s,"closed"))
        self.assertFalse(problems(s,"surface"))
    def test_duplicate_filename_stems_in_subfolders(self):
        sub=self.root/"fixed"/"stl"/"extra";sub.mkdir()
        write_stl(sub/"C2.stl",cowling())
        self.assertEqual(self.audit("fixed")["duplicates"],{"C2":2})
        self.assertEqual(self.audit("fixed")["decomposition"],"FAIL")
    def test_unknown_and_missing_id(self):
        folder=self.root/"fixed"/"stl"
        (folder/"C2.2.stl").rename(folder/"wrong.stl")
        r=self.audit("fixed")
        self.assertEqual((r["missing"],r["extra"]),(["C2.2"],["wrong"]))
        self.assertEqual(r["decomposition"],"FAIL")
    def test_stale_digest_rejected(self):
        folder=self.root/"bad"
        with self.assertRaises(ValueError):
            stl_audit(folder/"parts.json","0"*64,folder/"stl")
    def test_degenerate_triangle_fails(self):
        v,f=cowling();s=analyze(v,f+[(0,0,1)])
        self.assertTrue(problems(s))
    def test_loose_geometry_fails(self):
        v,f=cowling();s=analyze(v+[(100,100,100)],f)
        self.assertTrue(problems(s))
    def test_empty_mesh_fails(self):
        self.assertTrue(problems(analyze([],[])))

if __name__=="__main__":
    unittest.main()
