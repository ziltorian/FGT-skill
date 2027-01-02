from pathlib import Path
import json
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / "fgt"
sys.path.insert(0, str(ROOT / "scripts"))
from prepare_3d import prepare
from check_3d_table import load, validate
from render_3d_fgt import graph, interfaces

@unittest.skipUnless(shutil.which("dot"), "Graphviz dot unavailable")
class PreparationTests(unittest.TestCase):
    def test_receipt_matches_views_and_preserves_existing(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "r01"
            src = ROOT / "references/parts.json"
            receipt = prepare(src, out, legacy_structure_only=True)
            self.assertEqual(receipt, json.loads((out / "freeze.json").read_text()))
            self.assertEqual(receipt["sha256"], load(src)[1])
            self.assertIn(receipt["sha256"], (out / "FGT.md").read_text())
            self.assertEqual(receipt["inspection"], "NOT RUN")
            self.assertEqual(receipt["parts"], 3)
            self.assertEqual(receipt["interfaces"], 2)
            with self.assertRaises(ValueError):
                prepare(src, out, legacy_structure_only=True)

    def test_graph_labels_parallel_interfaces(self):
        doc, digest = load(ROOT / "references/parts.json")
        for row in doc["parts"][:2]:
            row["links"].append(dict(row["links"][0], key="return", highlight=True))
        rows = validate(doc)
        dot = graph(doc, digest, rows, list(interfaces(rows)))
        self.assertIn("fixed: return", dot)
        doc["inventory_kind"] = "nodes"
        self.assertIn("Nodes 3", graph(doc, digest, rows, list(interfaces(rows))))

    def test_bad_schema_no_output(self):
        with tempfile.TemporaryDirectory() as folder:
            src, out = Path(folder) / "invalid.json", Path(folder) / "r01"
            src.write_text('{}')
            with self.assertRaises(ValueError):
                prepare(src, out, legacy_structure_only=True)
            self.assertFalse(out.exists())
