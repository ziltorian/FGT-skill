"""Shore Garage regression: actual watertight STL pairs, not the user's model."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "fgt/scripts"))
from audit_fit import evaluate
from audit_geometry import mesh_from_stl, stl_audit
from check_3d_table import compare, load, validate
from prepare_3d import prepare
from test_geometry_audit import write_stl

FACES = [(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),
         (1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
SLOPE = .85/2.85


def prism(x0, x1, low, high):
    """Extruded linear-profile solid; both end sections identical."""
    v = [(x,y,z) for z in (0,.24)
         for x,y in ((x0,low(x0)),(x1,low(x1)),(x1,high(x1)),(x0,high(x0)))]
    return v, FACES


def table():
    link = dict(type="seated", key="roof_seam", anchor=[0,4.15,0],
                tolerance=.01, fit=dict(extent="surface", region="Full support top strip and roof underside, zero nominal gap, no penetration or protrusion; all x and z"))
    parts = [dict(id=a, kind="physical", name=name, function=name, check="Inspect all intended mating area",
                  geometry={"shape":"extruded profile"}, links=[dict(to=b, **deepcopy(link))])
             for a,b,name in (("A","B","Support"),("B","A","Roof"))]
    return dict(schema="FGT-1.3", revision=1, source="Synthetic roof fit fixture from reported dimensions", scope="Local roof/support fit on linear extrusions, not full garage", units="m",
                axes="X lateral, Y up, Z span", lod=dict(max_depth=1,goal="test"), parts=parts,
                functional_contract=dict(coverage_basis="Fixture brief",requirements=[
                    dict(id="shelter", mode="local", source="Fixture brief", intent="Roof on support", parts=["A","B"], acceptance="Roof and support represented")]))


def measure(stl):
    """Read actual exported surface vertices, compute exact profile extrema.
    For these linear extrusions those extrema occur at support x endpoints;
    repeated z sections are verified. Not a general-purpose mesh solver.
    """
    def section(path):
        vertices, _ = mesh_from_stl(path)
        xs = sorted(set(v[0] for v in vertices))
        zs = sorted(set(v[2] for v in vertices))
        assert len(xs) == len(zs) == 2
        levels = {}
        for x in xs:
            t = [sorted(set(v[1] for v in vertices if v[0]==x and v[2]==z)) for z in zs]
            assert t[0] == t[1] and len(t[0]) == 2
            levels[x] = t[0]
        return xs, levels, zs
    ax,a,az=section(stl/"A.stl")
    bx,b,bz=section(stl/"B.stl")
    assert az==bz and bx[0]<=ax[0]<ax[1]<=bx[1]
    def level(x,i):
        return b[bx[0]][i]+(b[bx[1]][i]-b[bx[0]][i])*(x-bx[0])/(bx[1]-bx[0])
    gaps=[level(x,0)-a[x][1] for x in ax]
    intrusion=[a[x][1]-level(x,0) for x in ax]
    protrusion=[a[x][1]-level(x,1) for x in ax]
    return dict(gap=max(0,*gaps), penetration=max(0,*intrusion),protrusion=max(0,*protrusion))


class FitTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.d=table()
        self.stl=self.root/"stl";self.stl.mkdir()
        self.path=self.root/"parts.json"
        self.gpath=self.root/"geometry.json"

    def setup_case(self, case):
        roof_low=lambda x: 4.15-SLOPE*x
        roof_high=lambda x: roof_low(x)+.18
        write_stl(self.stl/"B.stl",prism(0,2.85,roof_low,roof_high))
        if case=="wedge":
            write_stl(self.stl/"A.stl",prism(0,2.43,lambda x:0,lambda x:roof_low(x)-.125*x/2.43))
        elif case=="wall":
            write_stl(self.stl/"A.stl",prism(2.43,2.67,lambda x:0,lambda x:3.57))
        elif case=="good":
            write_stl(self.stl/"A.stl",prism(0,2.43,lambda x:0,roof_low))
        else:
            raise AssertionError(case)
        self.path.write_text(json.dumps(self.d))
        self.digest=hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.rows=validate(self.d)
        self.g=stl_audit(self.path,self.digest,self.stl)
        self.gpath.write_text(json.dumps(self.g))
        self.gdigest=hashlib.sha256(self.gpath.read_bytes()).hexdigest()
        self.assertEqual(self.g["identity"],"PASS")
        self.assertEqual(self.g["decomposition"],"PASS")
        # Synthetic review statuses exercise evidence mechanics, not a visual audit of a real garage.
        obs=dict(status="PASS",method="synthetic regression review",observation="fixture-only evidence")
        self.e=dict(schema="FGT-fit-evidence-1",plan_sha256=self.digest,geometry_audit_sha256=self.gdigest,units="m",
                    plan_review=dict(obs),interference=dict(obs,coverage="whole_assembly"),
                    visual_inspection=dict(obs,coverage="whole_assembly_and_critical_joints"),
                    interfaces=[dict(obs,a="A",b="B",type="seated",key="roof_seam",coverage="full_extent",
                                     coverage_detail="actual STL top/underside: all piecewise-linear profile corners and both z ends",
                                     method="read binary STL profile and compare signed linear extrema",
                                     max_deviations=measure(self.stl),uncertainty=.000002,
                                     bound_basis="linear extrema plus float32 roundoff bound in metre-scale fixture")])

    def check(self):
        return evaluate(self.d,self.rows,self.digest,self.g,self.gdigest,self.e,stl_dir=self.stl)

    def test_wedge_anchor_pass_but_full_extent_fail(self):
        self.setup_case("wedge")
        self.assertIn((0.0,4.150000095367432,0.0),mesh_from_stl(self.stl/"A.stl")[0])
        self.assertIn((0.0,4.150000095367432,0.0),mesh_from_stl(self.stl/"B.stl")[0])
        self.assertEqual(compare(self.d,inventory=["A","B"])["structure"],"PASS")
        self.assertAlmostEqual(self.e["interfaces"][0]["max_deviations"]["gap"],.125,places=5)
        r=self.check()
        self.assertEqual(r["assembly_fit"],"FAIL")
        self.assertIn("gap",r["interfaces"][0]["exceeded"])

    def test_wall_through_roof_fails(self):
        self.setup_case("wall")
        m=self.e["interfaces"][0]["max_deviations"]
        self.assertAlmostEqual(m["protrusion"],.0363,places=3)
        self.assertGreater(m["penetration"],.18)
        r=self.check()
        self.assertEqual(r["assembly_fit"],"FAIL")
        self.assertIn("penetration",r["interfaces"][0]["exceeded"])
        self.assertIn("protrusion",r["interfaces"][0]["exceeded"])

    def test_correct_common_profile_passes_fit(self):
        self.setup_case("good")
        self.assertEqual(self.check()["assembly_fit"],"PASS")

    def test_point_only_is_not_full_seam(self):
        self.setup_case("wedge")
        rec=self.e["interfaces"][0]
        rec.update(coverage="point",max_deviations=dict(gap=0,penetration=0,protrusion=0))
        self.assertEqual(self.check()["assembly_fit"],"NOT RUN")

    def test_genuine_point_interface_can_pass(self):
        for r in self.d["parts"]:
            r["links"][0]["fit"]["extent"]="point"
            r["links"][0]["fit"]["region"]="Genuine point-contact fixture"
        self.setup_case("good")
        self.e["interfaces"][0]["coverage"]="point"
        self.assertEqual(self.check()["assembly_fit"],"PASS")

    def test_missing_bounds_or_metrics_is_not_run(self):
        self.setup_case("good")
        rec=self.e["interfaces"][0];rec.pop("uncertainty")
        self.assertEqual(self.check()["assembly_fit"],"NOT RUN")
        rec["uncertainty"]=0;rec["max_deviations"].pop("protrusion")
        self.assertEqual(self.check()["assembly_fit"],"NOT RUN")

    def test_bound_crosses_tolerance(self):
        self.setup_case("good");self.e["interfaces"][0]["uncertainty"]=.02
        self.assertEqual(self.check()["assembly_fit"],"NOT RUN")

    def test_missing_interface_or_interference_not_run(self):
        self.setup_case("good")
        self.e["interference"]["coverage"]="linked_pairs_only"
        self.assertEqual(self.check()["assembly_fit"],"NOT RUN")
        self.e["interference"]["coverage"]="whole_assembly";self.e["interfaces"]=[]
        self.assertEqual(self.check()["assembly_fit"],"NOT RUN")

    def test_interference_fail_is_independent(self):
        self.setup_case("good");self.e["interference"]["status"]="FAIL"
        self.assertEqual(self.check()["assembly_fit"],"FAIL")

    def test_visual_fail_blocks_delivery(self):
        self.setup_case("good");self.e["visual_inspection"]["status"]="FAIL"
        r=self.check()
        self.assertEqual(r["assembly_fit"],"PASS")
        self.assertEqual(r["fit_and_visual_acceptance"],"FAIL")

    def test_hash_or_unit_change_rejected(self):
        self.setup_case("good")
        self.e["units"]="mm"
        with self.assertRaises(ValueError):self.check()
        self.e["units"]="m";self.e["geometry_audit_sha256"]="0"*64
        with self.assertRaises(ValueError):self.check()
        self.e["geometry_audit_sha256"]=self.gdigest
        (self.stl/"A.stl").write_bytes(b"changed")
        with self.assertRaises(ValueError):self.check()

    def test_legacy_fit_absent_does_not_pass(self):
        for r in self.d["parts"]:r["links"][0].pop("fit")
        self.setup_case("good")
        self.assertEqual(compare(self.d)["structure"],"PASS")
        self.assertEqual(self.check()["assembly_fit"],"NOT RUN")
        with self.assertRaisesRegex(ValueError,"fit plan NOT RUN"):
            prepare(self.path,self.root/"views",require_fit=True)

    def test_reciprocal_fit_mismatch_rejected(self):
        self.d["parts"][0]["links"][0]["fit"]["tolerance"]=.02
        with self.assertRaises(ValueError):validate(self.d)

    def test_cli_fails_on_wedge_and_accepts_good(self):
        for case,ret in (("wedge",1),("good",0)):
            with self.subTest(case=case):
                self.setup_case(case)
                ev=self.root/(case+"-fit.json");ev.write_text(json.dumps(self.e))
                report=self.root/(case+"-report.json")
                p=subprocess.run([sys.executable,str(ROOT/"fgt/scripts/audit_fit.py"),str(self.path),
                    "--expect-sha256",self.digest,"--geometry-audit",str(self.gpath),"--evidence",str(ev),
                    "--report",str(report)],capture_output=True,text=True,timeout=10)
                self.assertEqual(p.returncode,ret,p.stderr+p.stdout)
                self.assertEqual(json.loads(report.read_text())["assembly_fit"],"FAIL" if ret else "PASS")


if __name__=="__main__":unittest.main()
