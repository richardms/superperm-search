"""Offline tests for the result gate, independent of CUDA and production data."""
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import unittest

HERE = Path(__file__).resolve().parent

class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.ref = self.folder / "saved"
        self.ref.mkdir()
        self.checks = runpy.run_path(str(HERE / "compare.py"))
        manifest = self.checks["MANIFEST"]
        for key in ("initial", "b153"):
            meta = manifest[key]
            data = b"sum\n" + meta["header"].encode() + b"\nMASKS\n\0\r\n\x91"
            meta.update(size=len(data), sha256=hashlib.sha256(data).hexdigest())
            (self.ref / (key+".bin")).write_bytes(data)
            (self.folder / (key+".bin")).write_bytes(data)
        self.receipt = dict(block=153, roots=697, nodes=6483094544, hits=291580,
                            passes=262338, peak=620, bytes=len(data), steps=10,
                            gpu_search_seconds=25, cpu_replay_nodes=2500, cpu_replay_seconds=0.1)
        self.save()

    def save(self):
        self.checks["publish"](self.folder / "b153.json", self.receipt)

    def compare(self, local=True):
        return self.checks["compare"](self.folder, 153, self.ref if local else None)

    def test_local_and_portable(self):
        self.assertTrue(self.compare()["byte_compared"])
        self.assertFalse(self.compare(False)["byte_compared"])

    def test_mask_bit(self):
        f = self.folder / "b153.bin"
        f.write_bytes(f.read_bytes()[:-1] + b"\x90")
        with self.assertRaisesRegex(RuntimeError, "first difference"):
            self.compare()
        with self.assertRaisesRegex(RuntimeError, "SHA-256"):
            self.compare(False)

    def test_wrong_counter(self):
        self.receipt["passes"] += 1
        self.save()
        with self.assertRaisesRegex(RuntimeError, "counters"):
            self.compare()

    def test_wrong_initial_even_if_saved_copy_is_identical(self):
        for directory in (self.ref, self.folder):
            (directory / "initial.bin").write_bytes(b"bad")
        with self.assertRaisesRegex(RuntimeError, "SHA-256"):
            self.compare()

    def test_no_wall_rate_on_resume_and_use_weighted_duration(self):
        a = dict(self.compare(), process_seconds=30)
        b = dict(a, nodes=2*a["nodes"], gpu_search_seconds=10, process_seconds=11)
        s = self.checks["summary"]([a,b])
        self.assertAlmostEqual(s["gpu_Mps"], 3*a["nodes"]/35e6)
        self.assertAlmostEqual(s["process_Mps"], 3*a["nodes"]/41e6)
        b["process_seconds"] = None
        self.assertIsNone(self.checks["summary"]([a,b])["process_Mps"])

if __name__ == "__main__":
    unittest.main()
