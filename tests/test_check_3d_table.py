"""Portable contract tests. No 3D tool or network required."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fgt/scripts"))

from check_3d_table import compare, load, unique_fields

EXAMPLE = Path(__file__).resolve().with_name("pedestal.json")


class TableTests(unittest.TestCase):
    def setUp(self):
        self.doc, self.digest = load(EXAMPLE)
        self.rows = self.doc["parts"]

    def test_exact_inventory(self):
        self.assertTrue(compare(self.doc, inventory=["A1.1", "A1"])["inventory_match"])

    def test_equal_count_cannot_hide_another_object(self):
        for actual in (["A1", "X1"], ["A1", "A1"], ["A1"], ["A1", "A1.1", "C1"]):
            with self.assertRaises(ValueError):
                compare(self.doc, inventory=actual)

    def test_duplicate_id(self):
        self.rows.append(deepcopy(self.rows[0]))
        with self.assertRaises(ValueError):
            compare(self.doc)

    def test_conflicting_interface(self):
        self.rows[0]["links"][0]["anchor"][0] = 1
        with self.assertRaises(ValueError):
            compare(self.doc)

    def test_dangling(self):
        self.rows[0]["links"][0]["to"] = "B9"
        with self.assertRaises(ValueError):
            compare(self.doc)

    def test_disconnected(self):
        for row in deepcopy(self.rows):
            row["id"] = row["id"].replace("A", "B")
            row["links"][0]["to"] = row["links"][0]["to"].replace("A", "B")
            self.rows.append(row)
        with self.assertRaises(ValueError):
            compare(self.doc)

    def test_add_branch(self):
        prior = deepcopy(self.doc)
        self.doc["revision"] += 1
        self.rows.append(dict(self.rows[1], id="B1", name="Second post",
                              geometry={"bottom": [15, 0, 6], "axis": [0, 0, 1], "diameter": 12, "height": 40},
                              links=[dict(self.rows[1]["links"][0], anchor=[15, 0, 6])]))
        self.rows[0]["links"].append(dict(self.rows[0]["links"][0], to="B1", anchor=[15, 0, 6]))
        result = compare(self.doc, prior)
        self.assertEqual(result["added"], ["B1"])
        self.assertEqual(result["changed"], ["A1"])

    def test_retirement(self):
        prior = deepcopy(self.doc)
        self.doc["revision"] = 2
        self.rows.pop()
        self.rows[0]["links"] = [{"to": "@world", "type": "support", "datum": "XY plane"}]
        with self.assertRaises(ValueError):
            compare(self.doc, prior)
        self.doc["retired"] = ["A1.1"]
        self.assertEqual(compare(self.doc, prior)["removed"], ["A1.1"])
        reused = dict(prior, revision=3)
        with self.assertRaises(ValueError):
            compare(reused, self.doc)

    def test_shots_reuse_ids(self):
        shot = {"id": "S1", "frames": [1, 24], "parts": ["A1", "A1.1"],
                "action": "reveal", "camera": "side", "check": "foot visible"}
        self.doc["shots"] = [shot, dict(shot, id="S2", frames=[25, 48])]
        self.assertEqual(compare(self.doc)["parts"], 2)
        shot["parts"] = ["X9"]
        with self.assertRaises(ValueError):
            compare(self.doc)

    def test_invalid_json_fields(self):
        with self.assertRaises(ValueError):
            json.loads('{"id":"A1","id":"A2"}', object_pairs_hook=unique_fields)


if __name__ == "__main__":
    unittest.main()
