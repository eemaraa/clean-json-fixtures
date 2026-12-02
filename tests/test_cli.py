import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "clean_json_fixtures.py"


class FixtureTest(unittest.TestCase):
    def test_projection_repeatability_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "input.json").write_text('[{"email":"sample@private.invalid","account":13,"token":"REMOVE","qty":3},{"email":"sample@private.invalid","account":13,"qty":1}]')
            (p / "schema.json").write_text('[{"email":"email","account":"id","qty":"keep"}]')
            (p / "key").write_bytes(bytes(range(32)))
            def run(n):
                return subprocess.run([sys.executable, SCRIPT, p/"input.json", p/"schema.json",
                                       "--key-file", p/"key", "--output", p/n], capture_output=True)
            self.assertEqual(run("a.json").returncode, 0)
            self.assertEqual(run("b.json").returncode, 0)
            self.assertEqual((p/"a.json").read_bytes(), (p/"b.json").read_bytes())
            a, b = json.loads((p/"a.json").read_text())
            self.assertEqual(a["email"], b["email"])
            self.assertTrue(a["email"].endswith("@example.invalid"))
            self.assertEqual(a["account"], b["account"])
            self.assertNotIn("token", a)
            self.assertEqual(a["qty"], 3)
            self.assertEqual(run("a.json").returncode, 2)
            (p/"schema.json").write_text('[{"not_present":"bogus"}]')
            self.assertEqual(run("invalid.json").returncode, 2)
            self.assertFalse((p/"invalid.json").exists())
