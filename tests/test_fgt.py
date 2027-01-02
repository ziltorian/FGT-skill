"""Exercise the public checker against the bundled example and damaged variants."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / "fgt"
EXAMPLE = ROOT / "references" / "parts.json"
CHECK = ROOT / "scripts" / "check.py"


class ContractTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.doc = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        self.parts = self.doc["parts"]

    def run_check(self, *args, error=None, raw=None):
        path = self.folder / "parts.json"
        path.write_bytes(raw if raw is not None else json.dumps(self.doc).encode())
        result = subprocess.run([sys.executable, str(CHECK), str(path), *args],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, int(error is not None), result.stderr)
        if error:
            self.assertIn("FAIL ", result.stderr)
            self.assertIn(error, result.stderr)
        else:
            self.assertIn("Structure PASS", result.stdout)
        return result.stdout

    def inventory(self, ids, error=None):
        path = self.folder / "observed.json"
        path.write_text(json.dumps(ids), encoding="utf-8")
        return self.run_check("--inventory", str(path), error=error)

    def test_frozen_bytes(self):
        raw = EXAMPLE.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        self.assertIn("IDs NOT RUN", self.run_check("--expect-sha256", digest, raw=raw))
        self.run_check("--expect-sha256", digest, raw=raw + b" ", error="mismatch")

    def test_inventory(self):
        self.assertIn("IDs PASS", self.inventory(["A1.2", "A1", "A1.1"]))
        self.inventory(["A1", "A1.2", "A1.2"], "missing=['A1.1'] extra=[] duplicates=['A1.2']")
        self.inventory(["A1", "A1.1", "X1"], "extra=['X1']")

    def test_duplicate_or_retired(self):
        self.parts.append(deepcopy(self.parts[0]))
        self.run_check(error="duplicate or retired")
        self.parts.pop()
        self.doc["retired"] = ["A1.1"]
        self.run_check(error="duplicate or retired")

    def test_bad_links(self):
        link = self.parts[0]["links"][0]
        link["anchor"][0] = -19
        self.run_check(error="unmatched")
        link["to"] = "X1"
        self.run_check(error="bad target")
        link["to"] = "A1"
        self.run_check(error="bad target")

    def test_multiple_islands(self):
        self.parts.append(dict(self.parts[0], id="B1", links=[
            {"to": "@world", "type": "placed", "datum": "second stand"}]))
        self.run_check(error="disconnected")
        self.run_check("--scene", error="unanchored")
        self.parts[0]["links"].append({"to": "@world", "type": "placed", "datum": "first stand"})
        self.run_check("--scene")
        self.run_check(error="disconnected")

    def test_invalid_data(self):
        self.run_check(raw=b'{"a":1,"a":2}', error="duplicate JSON")
        self.parts[0]["links"][0]["anchor"] = [1, 2]
        self.run_check(error="bad anchor")
        self.parts[0]["links"][0]["anchor"] = [0, 0, 0]
        self.parts[0]["links"][0]["tolerance"] = -1
        self.run_check(error="bad tolerance")

    def test_spool_dimensions(self):
        drum, *flanges = self.parts
        for sign, flange in zip((-1, 1), flanges):
            face = sign * drum["geometry"]["length"] / 2
            g = flange["geometry"]
            self.assertEqual(flange["links"][0]["anchor"], [face, 0, 0])
            self.assertEqual(g["center"], [face + sign * g["length"] / 2, 0, 0])
            self.assertEqual(abs(g["center"][0]) + g["length"] / 2, 22)
