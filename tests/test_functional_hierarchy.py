"""FGT v1.3.2 regression: independent ownership, physical topology, functional coverage."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"fgt/scripts"))
from check_3d_table import validate,compare
from hierarchy import hierarchy,tree_lines
from functional_contract import contract
from prepare_3d import prepare
from render_branch import render_branch
from audit_functional import evaluate
from audit_geometry import stl_audit
from test_geometry_audit import box,write_stl


def physical(key,name):
    return dict(id=key,kind="physical",name=name,function=name,geometry={"shape":"fixture"},check="Inspect actual local geometry",links=[])
def assembly(key,name):
    return dict(id=key,kind="assembly",name=name,function=name,check="Descendants cover the intended assembly")
def doc(rows,max_depth=2,requirements=None):
    return dict(schema="FGT-1.3",revision=1,source="Synthetic regression; not original boat geometry",
                scope="Declared test scope",units="m",axes="XYZ",lod={"max_depth":max_depth,"goal":"fixture"},
                parts=rows,functional_contract={"coverage_basis":"Test brief before decomposition", "requirements":requirements or []})
def local(key):
    return dict(id="appearance",intent="Local visual shape only",source="Fixture brief",mode="local",parts=[key],acceptance="Visible intended silhouette")
def connect(rows,a,b,kind,key,transfer=None):
    common={"type":kind,"key":key,"rule":"Synthetic local interface for structural regression, not measurement"}
    if transfer:
        common["functional_transfers"]=[dict(requirement=transfer[0],direction=[a,b],mode=transfer[1],action=transfer[2])]
    for x,y in ((a,b),(b,a)):rows[x]["links"].append(dict(to=y,**deepcopy(common)))

def steering(full=False):
    names=["Hull","Dashboard","Rim","Spoke","Hub","Mount bracket","Motor housing","Lower motor unit"]
    r={f"A.{i+1}":physical(f"A.{i+1}",name) for i,name in enumerate(names)}
    connect(r,"A.1","A.2","fixed","dashboard_support")
    connect(r,"A.2","A.5","pivot","wheel_bearing")
    connect(r,"A.1","A.6","fixed","transom_support")
    connect(r,"A.6","A.7","fixed","engine_mount")
    connect(r,"A.7","A.8","pivot","outboard_trim_axis")
    connect(r,"A.3","A.4","fixed","rim_spoke",("steering","transmit","wheel torque through spoke"))
    connect(r,"A.4","A.5","fixed","spoke_hub",("steering","transmit","spoke applies torque to hub"))
    stages=["rim","spoke","hub","shaft","gearbox","cable","rod","link","lever","steerable_output"]
    route=[dict(part=f"A.{i}",stages=[s]) for i,s in zip([3,4,5],stages[:3])]
    hops=[dict(type="fixed",key="rim_spoke"),dict(type="fixed",key="spoke_hub")]
    if full:
        for i,name in enumerate(["Shaft","Gearbox","Cable","Rod","Link","Lever"],9):
            r[f"A.{i}"]=physical(f"A.{i}",name)
        path=["A.5",*[f"A.{i}" for i in range(9,15)],"A.8"]
        types=["fixed","drive","drive","drive","joint","joint","fixed"]
        keys=["hub_shaft","shaft_gearbox","gearbox_cable","cable_rod","rod_link","link_lever","lever_output"]
        actions=["Hub torque into shaft","Shaft turns gearbox input","Gearbox converts input into cable displacement","Cable end drives rod","Rod moves link","Link moves lever","Lever turns steerable output"]
        for a,b,k,key,action in zip(path,path[1:],types,keys,actions):
            connect(r,a,b,k,key,("steering","convert" if k=="drive" else "transmit",action))
            hops.append(dict(type=k,key=key))
        route.extend(dict(part=k,stages=[s]) for k,s in zip(path[1:],stages[3:]))
        connect(r,"A.6","A.8","pivot","outboard_steering_axis")
    req=dict(id="steering",intent="Transmit steering input to steerable motor output",source="Reported steering brief before graph",mode="chain",domain="control",
             input="A.3",output="A.8",required_stages=stages,route=route,hops=hops,
             constraints=[dict(a="A.6",b="A.8",type="pivot",key="outboard_steering_axis",check="Separate steering axis; differs from tilt")],
             acceptance="Every intermediary and interface present; steering output separate from trim",kinematics="not_modeled")
    return doc([assembly("A","Boat"),*r.values()],requirements=[req])

class FunctionalTests(unittest.TestCase):
    def test_connected_boat_missing_steering_fails(self):
        d=steering();rows=validate(d)
        self.assertEqual(len(rows),8)
        result=contract(d,rows)
        self.assertEqual(result["status"],"FAIL")
        self.assertTrue(any("endpoints" in x for x in result["errors"]))
        self.assertTrue(any("required stage" in x for x in result["errors"]))
        self.assertTrue(any("constraint" in x for x in result["errors"]))
        self.assertEqual(compare(d,inventory=list(rows))["identity"],"PASS")
    def test_complete_steering_passes_plan_only(self):
        d=steering(True);r=compare(d,inventory=list(validate(d)))
        self.assertEqual(r["functional_plan"]["status"],"PASS",r)
        self.assertEqual(r["functional_completeness"],"NOT RUN")
        self.assertEqual(r["kinematics"],"NOT RUN")
    def test_support_route_not_transmission(self):
        d=steering(True);rows=validate(d)
        for a,b in (("A.5","A.9"),("A.9","A.5")):
            for l in rows[a]["links"]:
                if l["to"]==b:l["functional_transfers"][0]["mode"]="support"
        self.assertEqual(contract(d,validate(d))["status"],"FAIL")
    def test_wrong_direction(self):
        d=steering(True);rows=validate(d)
        for a,b in (("A.5","A.9"),("A.9","A.5")):
            for l in rows[a]["links"]:
                if l["to"]==b:l["functional_transfers"][0]["direction"]=["A.9","A.5"]
        self.assertEqual(contract(d,validate(d))["status"],"FAIL")
    def test_missing_intermediate_role(self):
        d=steering(True);req=d["functional_contract"]["requirements"][0]
        req["route"][4]["stages"]=["rod"]
        self.assertEqual(contract(d,validate(d))["status"],"FAIL")
    def test_trim_not_steering_axis(self):
        d=steering(True)
        for row in d["parts"]:
            row["links"]=[l for l in row.get("links",[]) if l.get("key")!="outboard_steering_axis"] if row["kind"]=="physical" else []
        self.assertEqual(contract(d,validate(d))["status"],"FAIL")
    def test_missing_contract_not_run(self):
        d=steering(True);del d["functional_contract"]
        self.assertEqual(contract(d,validate(d))["status"],"NOT RUN")
    def test_exclusion_requires_scope_authority(self):
        d=steering(True);d["functional_contract"]["requirements"].append(dict(id="propulsion",intent="Drive prop",source="brief",mode="excluded",scope_reason="far LOD"))
        self.assertEqual(contract(d,validate(d))["status"],"FAIL")
    def test_preflight_blocks_incomplete_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"p.json";p.write_text(json.dumps(steering()))
            with self.assertRaisesRegex(ValueError,"functional plan FAIL"):prepare(p,Path(tmp)/"r1")
            self.assertFalse((Path(tmp)/"r1").exists())
    @unittest.skipUnless(shutil.which("dot"),"Graphviz missing")
    def test_preflight_outputs_complete_views(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"p.json";p.write_text(json.dumps(steering(True)))
            out=Path(tmp)/"r1";receipt=prepare(p,out)
            self.assertEqual(receipt["functional_plan"],"PASS")
            self.assertEqual(receipt["functional_completeness"],"NOT RUN")
            self.assertTrue((out/"hierarchy.md").exists())
            self.assertIn("steering", (out/"functional_routes.md").read_text())

class HierarchyTests(unittest.TestCase):
    def test_150_levels_flat_no_recursive_limit(self):
        deepest="A";rows=[]
        for n in range(149):
            rows.append(assembly(deepest,f"Level {n+1}"))
            deepest+=".1"
        leaf=physical(deepest,"Bearing ball");leaf["links"]=[dict(to="@world",type="placed",datum="fixture")]
        d=doc([*rows,leaf],150,[local(deepest)])
        p=validate(d)
        self.assertEqual(list(p),[deepest])
        self.assertEqual(len(tree_lines(d)),150)
        self.assertEqual(tree_lines(d)[-1][2],150)
        self.assertEqual(contract(d,p)["status"],"PASS")
    def test_mixed_lod_root_and_branch(self):
        d=json.loads((ROOT/"fgt/references/hierarchy-example.json").read_text())
        allr,leaves,_=hierarchy(d);self.assertIn("B",leaves);self.assertIn("C",leaves)
        self.assertNotIn("A",leaves);self.assertNotIn("A.2.1",leaves)
        self.assertIn("A.2.1.1",leaves)
        self.assertEqual(contract(d,validate(d))["status"],"PASS")
    def test_no_double_count_parent_and_children(self):
        d=steering(True);d["parts"][0]["kind"]="physical"
        with self.assertRaises(ValueError):validate(d)
    def test_no_physical_link_to_assembly(self):
        d=steering(True);d["parts"][1]["links"].append(dict(to="A",type="fixed",rule="invalid"))
        with self.assertRaises(ValueError):validate(d)
    def test_no_missing_ancestor(self):
        d=steering(True);d["parts"].pop(0)
        with self.assertRaises(ValueError):validate(d)
    def test_depth_budget(self):
        d=steering(True);d["lod"]["max_depth"]=1
        with self.assertRaises(ValueError):validate(d)
    def test_expand_proxy_preserves_group_id(self):
        root=physical("A","Wheel proxy");root["links"]=[dict(to="@world",type="placed",datum="origin")]
        old=doc([root],1,[local("A")])
        a,b=physical("A.1","Tyre"),physical("A.2","Rim")
        connect({a["id"]:a,b["id"]:b},"A.1","A.2","seated","tyre_rim")
        a["links"].append(dict(to="@world",type="placed",datum="origin"))
        new=doc([assembly("A","Wheel"),a,b],2,[local("A.1")]);new["revision"]=2
        r=compare(new,previous=old,inventory=["A.1","A.2"])
        self.assertEqual(r["expanded"],{"A":["A.1","A.2"]})
        self.assertEqual(r["parts"],2)
        self.assertEqual(len(r["refined_boundaries"]),1)
        a["links"].pop()
        with self.assertRaisesRegex(ValueError,"unmapped boundary"):compare(new,previous=old)
    def test_long_leaf_id_short_stl_mapping(self):
        key="A";rows=[]
        for i in range(149):
            rows.append(assembly(key,"Group"));key+=".1"
        leaf=physical(key,"Tiny bearing ball");leaf["links"]=[dict(to="@world",type="placed",datum="origin")]
        d=doc([*rows,leaf],150,[local(key)])
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/"plan.json";p.write_text(json.dumps(d));stl=root/"stl";stl.mkdir()
            write_stl(stl/"tiny.stl",box((1,1,1),(0,0,0)));m=stl/"id-map.json";m.write_text(json.dumps({"tiny.stl":key}))
            audit=stl_audit(p,hashlib.sha256(p.read_bytes()).hexdigest(),stl,id_map=m)
            self.assertEqual(audit["decomposition"],"PASS");self.assertEqual(audit["occurrences"][0]["id"],key)
    @unittest.skipUnless(shutil.which("dot"),"Graphviz unavailable")
    def test_branch_views(self):
        p=ROOT/"fgt/references/hierarchy-example.json"
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"branch";render_branch(p,out,"A.2",2)
            self.assertTrue((out/"hierarchy_branch.png").exists())
            self.assertTrue((out/"physical_branch.png").exists())

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.d=steering(True);self.rows=validate(self.d);self.p=self.root/"parts.json";self.p.write_text(json.dumps(self.d))
        self.digest=hashlib.sha256(self.p.read_bytes()).hexdigest()
        # Test the evidence gate mechanically; these boxes are NOT a working steering model.
        self.stl=self.root/"stl";self.stl.mkdir()
        for k in self.rows:write_stl(self.stl/(k+".stl"),box((1,1,1),(0,0,0)))
        self.g=stl_audit(self.p,self.digest,self.stl)
        self.gdigest=hashlib.sha256(json.dumps(self.g,sort_keys=True).encode()).hexdigest()
        plan=contract(self.d,self.rows)
        obs=lambda k:dict(id=k,status="PASS",method="synthetic test data",observation="test observation only; not real steering proof")
        self.e=dict(schema="FGT-functional-evidence-1",plan_sha256=self.digest,geometry_audit_sha256=self.gdigest,
                    brief_coverage=obs("scope"),requirements=[dict(id=r["id"],checks=[obs(k) for k in r["checks"]]) for r in plan["requirements"]])
    def evaluate(self):
        return evaluate(self.d,self.rows,self.digest,self.g,self.gdigest,self.e,stl_dir=self.stl)
    def test_static_evidence_no_kinematics_claim(self):
        r=self.evaluate();self.assertEqual(r["functional_completeness"],"PASS")
        self.assertEqual(r["kinematics"],"NOT RUN");self.assertFalse(r["kinematics_required"])
        self.assertEqual(r["overall_asset"],"NOT RUN")
    def test_missing_hop_evidence(self):
        self.e["requirements"][0]["checks"]=[x for x in self.e["requirements"][0]["checks"] if not x["id"].startswith("hop:")]
        self.assertEqual(self.evaluate()["functional_completeness"],"NOT RUN")
    def test_failed_hop_evidence(self):
        self.e["requirements"][0]["checks"][0]["status"]="FAIL"
        self.assertEqual(self.evaluate()["functional_completeness"],"FAIL")
    def test_stale_evidence(self):
        self.e["geometry_audit_sha256"]="0"*64
        with self.assertRaises(ValueError):self.evaluate()
    def test_actual_artifact_changed(self):
        (self.stl/"A.3.stl").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError,"hash changed"):self.evaluate()
    def test_dynamic_not_inferred_from_complete_path(self):
        self.d["functional_contract"]["requirements"][0]["kinematics"]="required"
        self.assertEqual(self.evaluate()["kinematics"],"NOT RUN")
        self.e["requirements"][0]["kinematics"]=dict(status="PASS",method="synthetic",observation="one sampled pose",range_coverage="sample")
        self.assertEqual(self.evaluate()["kinematics"],"NOT RUN")

if __name__=="__main__":unittest.main()
