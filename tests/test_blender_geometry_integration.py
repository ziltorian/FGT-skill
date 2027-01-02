"""Optional live Blender round-trip regression, skipped on hosts without Blender."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from test_geometry_audit import fixture
ROOT=Path(__file__).resolve().parents[1]
BLENDER=shutil.which("blender")
BUILD=r'''
import bpy,sys
from pathlib import Path
root,out=map(Path,sys.argv[sys.argv.index("--")+1:])
sys.path.insert(0,str(root/"tests"))
from test_geometry_audit import sample,join
for mode in ("bad","fixed"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objects=[("C2",join(sample()))] if mode=="bad" else [("C2" if i==0 else f"C2.{i}",m) for i,m in enumerate(sample())]
    for key,(v,f) in objects:
        mesh=bpy.data.meshes.new(key)
        mesh.from_pydata(v,[],f);mesh.update()
        ob=bpy.data.objects.new(key,mesh)
        bpy.context.scene.collection.objects.link(ob)
        ob["fgt_id"]=key
        ob.select_set(True)
    directory=out/mode
    bpy.ops.wm.save_as_mainfile(filepath=str(directory/"fixture.blend"))
    bpy.ops.export_scene.gltf(filepath=str(directory/"fixture.glb"),export_format="GLB",use_selection=True,export_extras=True)
'''

@unittest.skipUnless(BLENDER,"Blender executable unavailable")
class BlenderRegression(unittest.TestCase):
    def test_native_and_glb_actual_geometry(self):
        with tempfile.TemporaryDirectory() as d:
            tmp=Path(d);fixture(tmp)
            builder=tmp/"builder.py";builder.write_text(BUILD)
            p=subprocess.run([BLENDER,"-b","-t","2","--python-exit-code","1","--python",str(builder),"--",str(ROOT),str(tmp)],capture_output=True,text=True,timeout=90)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            for mode,expected in [("bad",1),("fixed",0)]:
                folder=tmp/mode;table=folder/"parts.json"
                digest=hashlib.sha256(table.read_bytes()).hexdigest()
                for ext in ("blend","glb"):
                    with self.subTest(mode=mode,ext=ext):
                        dest=folder/f"{ext}.json"
                        p=subprocess.run([BLENDER,"-b","-t","2","--python-exit-code","1","--python",str(ROOT/"fgt/scripts/audit_blender.py"),"--",str(table),"--expect-sha256",digest,"--artifact",str(folder/f"fixture.{ext}"),"--report",str(dest)],capture_output=True,text=True,timeout=90)
                        self.assertEqual(p.returncode,expected,p.stdout+p.stderr)
                        report=json.loads(dest.read_text())
                        self.assertEqual(report["identity"],"PASS")
                        self.assertEqual(report["decomposition"],"FAIL" if expected else "PASS")
                        self.assertEqual(report["actual_connected_shells"],4)
