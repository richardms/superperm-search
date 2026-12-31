"""Receipt-only regressions: synthetic routes, no solver dependency or research claims."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "experiments/glue"

def stub_modules():
    glue = types.ModuleType("glue")
    glue.glue = lambda A, B, codes, minv, least, maxv: (
        dict(route=a+b, a=i, b=j, value=minv)
        for i, a in enumerate(A) for j, b in enumerate(B))
    routes = types.ModuleType("superperm.routes")
    routes.lay = routes.mirror = lambda r: r
    return {"glue": glue, "lay_other": types.ModuleType("lay_other"),
            "extend": types.ModuleType("extend"), "superperm": types.ModuleType("superperm"),
            "superperm.routes": routes}

def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

class ResumeReceipts(unittest.TestCase):
    def setUp(self):
        self.modules = patch.dict(sys.modules, stub_modules())
        self.modules.start()
        self.addCleanup(self.modules.stop)
        self.path = list(sys.path)
        self.addCleanup(lambda: sys.path.__setitem__(slice(None), self.path))
        self.gp = load("glue_parts")
        self.gp.profile = lambda route: (10, route, b"")
        self.sp = load("settle_parts")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.parts = self.root / "parts"
        self.out = self.root / "settled.jsonl"

    def glue(self, A=("A","C"), B=("B",), minv=10, maxv=10, least=8, size=1):
        self.gp.run(list(A), list(B), minv, maxv, least, size, str(self.parts))

    def test_resume_identical_prefix(self):
        self.glue()
        files = sorted(self.parts.glob("part_*.jsonl"))
        first, last = files[0], files[-1]
        before = first.read_bytes()
        last.unlink()
        (self.parts / "part_1.jsonl.tmp").write_text("interrupted")
        self.glue()
        self.assertEqual(first.read_bytes(), before)
        self.assertEqual(len(self.gp.known_profiles(self.parts)), 2)

    def test_incompatible_glue_config(self):
        self.glue()
        before = {p:p.read_bytes() for p in self.parts.iterdir()}
        for kwargs in ({"A":("C","A")},{"B":("D",)},{"minv":5},{"maxv":15},{"least":7},{"size":2}):
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(ValueError, "configuration"):
                self.glue(**kwargs)
        self.assertEqual({p:p.read_bytes() for p in self.parts.iterdir()}, before)

    def test_legacy_and_invalid_parts(self):
        self.glue()
        file = self.parts / "part_0.jsonl"
        contents = file.read_bytes()
        manifest = self.parts / "run.json"
        cfg = manifest.read_bytes()
        manifest.unlink()
        with self.assertRaisesRegex(ValueError, "no manifest"):
            self.glue()
        manifest.write_bytes(cfg)
        for damaged in (contents.rstrip(b"\n"), contents.splitlines()[0]+b"\n",
                        contents.replace(b'"new_paths": 1',b'"new_paths": 2')):
            with self.subTest(damaged=damaged):
                file.write_bytes(damaged)
                with self.assertRaises(ValueError):
                    self.glue()
                self.assertEqual(file.read_bytes(), damaged)
        file.unlink()
        with self.assertRaisesRegex(ValueError, "inconsistent part"):
            self.glue()

    def settle(self, cap=100):
        class Pool:
            def __init__(self, procs): pass
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def imap_unordered(self, fn, work, chunksize):
                return (dict(r, result="dead", nodes=0) for r, cap in work)
        with patch.object(self.sp, "Pool", Pool):
            return self.sp.run(str(self.parts), cap, 1, str(self.out))

    def test_settle_resume_and_growing_parts(self):
        self.glue()
        last = self.parts / "part_1.jsonl"
        last.unlink()
        self.assertEqual(self.settle()["settled"], 1)
        first = self.out.read_bytes()
        self.glue()
        self.assertEqual(self.settle()["settled"], 1)
        self.assertTrue(self.out.read_bytes().startswith(first))
        self.assertEqual(self.settle()["settled"], 0)

    def test_settle_rejects_mixed_budget_and_bad_receipts(self):
        self.glue()
        self.assertEqual(self.settle()["settled"], 2)
        before = self.out.read_bytes()
        with self.assertRaisesRegex(ValueError, "configuration"):
            self.settle(cap=200)
        self.assertEqual(self.out.read_bytes(), before)
        rows = before.splitlines()
        for damaged in (before.rstrip(b"\n"), rows[0]+b"\n"+rows[0]+b"\n",
                        b'{"route":"AB"}\n', before.replace(b'"nodes": 0',b'"nodes": -1'),
                        before.replace(b'"route": "AB"',b'"route": "OTHER"')):
            with self.subTest(damaged=damaged):
                self.out.write_bytes(damaged)
                with self.assertRaises(ValueError):
                    self.settle()
                self.assertEqual(self.out.read_bytes(), damaged)
        self.out.write_bytes(before)
        Path(str(self.out)+".run.json").unlink()
        with self.assertRaisesRegex(ValueError, "no manifest"):
            self.settle()
        self.assertEqual(self.out.read_bytes(), before)

if __name__ == "__main__":
    unittest.main()
