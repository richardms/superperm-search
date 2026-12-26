"""Exercise the #140 sample reader against the archived #102 and #112 verdicts."""
import json
import subprocess
import sys
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "experiments" / "every_path" / "gap_overlap.py"


@unittest.skipUnless(find_spec("numba"), "closed_chains imports numba")
class TestGapOverlap(unittest.TestCase):
    def test_sample_sources_and_preservation(self):
        dead_pal = "6666[4321]66663666366466644666466366636666[4321]6666"
        # Open in the palindrome archive, dead via a different cut of the chain.
        extra_pal = "6366646664664636666364664666466636"
        source = "3646646664666366366646664664636666"
        chain = "33664666466466646646664664666466"
        reverse = chain[::-1]  # Only 321 joins.
        open_pal = "464664666466646646664666466464"
        open_chain = "336646664666466466646664664666"

        with tempfile.TemporaryDirectory() as tmp:
            samples = {}
            for i, routes in enumerate(((dead_pal, open_pal, chain), (reverse, extra_pal, open_chain))):
                path = Path(tmp) / f"sample{i}.jsonl"
                data = "".join(json.dumps({"route": s}) + "\n" for s in routes).encode()
                path.write_bytes(data)
                samples[path] = data

            result = subprocess.run([sys.executable, SCRIPT, *samples], cwd=tmp, check=True,
                                    stdout=subprocess.PIPE, text=True)
            self.assertEqual([json.loads(line) for line in result.stdout.splitlines()], [
                {"route": dead_pal, "palindrome_dead": True, "dead_chain": None},
                {"route": chain, "palindrome_dead": False, "dead_chain": chain},
                {"route": reverse, "palindrome_dead": False, "dead_chain": chain},
                {"route": extra_pal, "palindrome_dead": False, "dead_chain": source},
            ])
            for path, original in samples.items():
                self.assertEqual(path.read_bytes(), original)
