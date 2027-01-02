"""Exercise derived FGT views without invoking a CAD or modeling engine."""
from copy import deepcopy
from pathlib import Path
import shutil
import tempfile
import sys
import unittest
from unittest.mock import patch
from subprocess import CompletedProcess

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fgt/scripts"))

from render_3d_fgt import graph, interfaces, load, render, render_png, specification, validate

EXAMPLE = Path(__file__).resolve().with_name("pedestal.json")


class ViewTests(unittest.TestCase):
    def setUp(self):
        self.doc, self.digest = load(EXAMPLE)
        self.parts = self.doc["parts"]

    def views(self):
        rows = validate(self.doc)
        edges = list(interfaces(rows))
        return specification(self.doc, self.digest, edges), graph(self.doc, self.digest, rows, edges)

    def test_single_instance(self):
        self.parts.pop()
        self.parts[0]["links"] = [{"to": "@world", "type": "placed", "datum": "floor"}]
        md, dot = self.views()
        self.assertIn("Parts 1 · Interfaces 0", dot)
        self.assertNotIn(" -> ", dot)
        self.assertIn("@world", md)

    def test_cross_group_flow_and_parallel_ports(self):
        self.doc.update(groups={"A": "Основа", "B": "Вал"}, language="ru")
        self.parts[1].update(id="B1", name="Вал | ось")
        self.parts[0]["links"][0]["to"] = "B1"
        for row in self.parts:
            link = row["links"][0]
            row["links"].append(dict(link, key="second", direction=["B1", "A1"], highlight=True))
        md, dot = self.views()
        self.assertIn(r"Вал \| ось", md)
        self.assertEqual(dot.count("subgraph cluster_"), 2)
        self.assertEqual(dot.count(" -> "), 2)
        self.assertIn('"B1" -> "A1" [dir=forward', dot)
        self.assertIn("Деталей 2 · Интерфейсов 2", dot)
        self.assertEqual(dot.count("penwidth=2.6"), 1)

    def test_cycle(self):
        a, b = self.parts
        c = deepcopy(b)
        c.update(id="C1", name="Brace")
        self.parts.append(c)
        a["links"].append(dict(a["links"][0], to="C1"))
        b["links"].append(dict(b["links"][0], to="C1"))
        c["links"].append(dict(c["links"][0], to="A1.1"))
        self.assertEqual(self.views()[1].count(" -> "), 3)

    def test_invalid_flow(self):
        for part in self.parts:
            part["links"][0]["direction"] = ["A1", "X1"]
        with self.assertRaisesRegex(ValueError, "direction"):
            self.views()

    def test_shot_only(self):
        self.doc.update(parts=[], shots=[dict(id="S1", parts=[], frames=[1, 5], camera="pan",
                                             action="move", check="steady")])
        md, dot = self.views()
        self.assertIn("Parts 0", md)
        self.assertIn("S1 · pan", dot)

    def test_v12_and_legacy_layout(self):
        original = self.views()
        self.doc["schema"] = "FGT-1.2"
        self.assertEqual(original, self.views())  # Hold the displayed digest constant.
        self.doc["assumptions"] = "Nominal sizes"
        md, dot = self.views()
        self.assertIn("Nominal sizes", md)
        self.assertIn("rankdir=LR", dot)
        self.assertIn("DejaVu Sans", dot)
        self.assertIn(self.digest[:12], dot)

    def test_scene_and_assembly_are_distinct(self):
        for row in self.parts:
            row["links"] = [{"to": "@world", "type": "placed", "datum": "stage"}]
        with self.assertRaisesRegex(ValueError, "disconnected"):
            self.views()
        self.assertEqual(list(interfaces(validate(self.doc, scene=True))), [])

    def test_malformed_symmetric_data(self):
        for field, value in (("anchor", [0]), ("highlight", "false"), ("direction", ["A1", "X1"])):
            doc = deepcopy(self.doc)
            for part in doc["parts"]:
                part["links"][0][field] = value
            with self.assertRaisesRegex(ValueError, field):
                validate(doc)

    @patch("render_3d_fgt.subprocess.run")
    def test_font_fallback_only(self, run):
        dot = self.views()[1]
        warning = b'couldn\'t load font "DejaVu Sans Not-Rotated 17", falling back to "Sans 17", expect ugly output.'
        png = b"\x89PNG\r\n\x1a\n" + bytes.fromhex("49454e44ae426082")
        run.side_effect = [CompletedProcess([], 0, png, warning * 2), CompletedProcess([], 0, png, b"")]
        self.assertEqual(render_png(dot), (png, "Segoe UI"))
        self.assertEqual(run.call_args.kwargs["input"], dot.replace("DejaVu Sans", "Segoe UI").encode())
        run.side_effect = [CompletedProcess([], 0, png, warning + b"unexpected error")]
        with self.assertRaisesRegex(ValueError, "unexpected error"):
            render_png(dot)

    def test_stale_plan(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "views"
            with self.assertRaisesRegex(ValueError, "frozen"):
                render(EXAMPLE, out, "0" * 64)
            self.assertFalse(out.exists())

    @unittest.skipUnless(shutil.which("dot"), "Graphviz dot unavailable")
    def test_actual_files(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "views"
            report = render(EXAMPLE, out, self.digest)
            self.assertEqual(report["interfaces"], 1)
            self.assertIn(self.digest, (out / "FGT.md").read_text(encoding="utf-8"))
            self.assertTrue((out / "functional_graph.png").read_bytes().startswith(b"\x89PNG"))
            with self.assertRaises(FileExistsError):
                render(EXAMPLE, out)


if __name__ == "__main__":
    unittest.main()
