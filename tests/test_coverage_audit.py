"""Small local fixtures for replay, inspection stops and placement counts."""
from collections import Counter
from contextlib import redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

LAB = Path(__file__).resolve().parents[1]/'experiments/map_elites'
spec = importlib.util.spec_from_file_location('coverage_audit', LAB/'coverage_audit.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
trial = audit.trial


class CoverageAudit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dummy = self.root/'fixture'
        self.dummy.write_bytes(b'fixture')
        for obj, name, value in (
            (audit, 'HERE', self.root), (trial, 'HERE', self.root),
            (trial, 'EXE', self.dummy), (trial, 'FILES', ()),
            (audit, 'PROGRAMS', [self.dummy, self.dummy]),
        ):
            ctx = patch.object(obj, name, value)
            ctx.start()
            self.addCleanup(ctx.stop)
        # These tests never launch the real solvers or access a live cache.
        ctx = patch.dict(os.environ, {'PCSHARE_REQUEST': str(self.root/'request')})
        ctx.start()
        self.addCleanup(ctx.stop)

    def test_startup_pause_is_success(self):
        for name in ('coverage_audit.py', 'coverage_first.py'):
            shutil.copyfile(LAB/name, self.root/name)
        for name in ('PAUSE', 'request'):
            signal = self.root/name
            signal.touch()
            result = subprocess.run([sys.executable, '-I', '-B', 'coverage_audit.py'],
                                    cwd=self.root, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('paused', result.stdout)
            signal.unlink()

    def test_slice_stops(self):
        for tag, marker in [('W', 'record.json'), ('U', 'unresolved.json')]:
            with self.subTest(tag=tag), patch.object(sys, 'argv', ['test','0','10','20','16']):
                text = tag + ' candidate\n'
                with patch.object(subprocess, 'check_output', return_value=text) as call:
                    with self.assertRaisesRegex(RuntimeError, marker):
                        trial.main()
                    call.assert_called_once()
                self.assertEqual(json.loads((self.root/marker).read_bytes())['text'], text)
                self.assertFalse(list((self.root/'coverage_replay').rglob('*.json')))
                (self.root/marker).unlink()

    def test_both_chain_formats_stop_for_inspection(self):
        for i, (score, line) in enumerate((
            (21, 'W path word'), (22, 'W path word 2'),
            (21, '1 1 0 0 0 0 0'), (22, '22 1 1 0 0 0 0 0 0 0'),
            (21, '1 0 0 0 0 0 1'), (22, '22 1 0 1 0 0 0 0 0 0'),
        )):
            marker = 'record.json' if line.startswith('W') else 'unresolved.json'
            with self.subTest(score=score, line=line), redirect_stdout(io.StringIO()) as log:
                folder = self.root/str(i)
                folder.mkdir()
                with patch.object(subprocess, 'check_output', return_value=line+'\n') as call:
                    with self.assertRaisesRegex(RuntimeError, marker):
                        audit.scan_lists(folder, {'path':score, 'later':20})
                    call.assert_called_once()
                self.assertEqual(json.loads((self.root/marker).read_bytes()),
                                 {'group':['path'], 'line':line})
                self.assertNotIn('Closed chains '+str(score), log.getvalue())
                (self.root/marker).unlink()

    def test_long_join_guards(self):
        (self.root/('coverage_long'+audit.SUFFIX)).write_bytes(b'fixture')
        for i, line in enumerate(('8 1 120 1 0', '8 2 240 0 0', '8 1 119 0 0', '8 1 120 0 1')):
            with self.subTest(line=line), patch.object(subprocess, 'check_output',
                                                       return_value=line+'\n'):
                key = 'path'+str(i)
                with self.assertRaisesRegex(RuntimeError, 'longer-join'):
                    audit.long_checks(self.root, [key], ['0 0 0 0 0 0 1'])
                marker = self.root/'unresolved.json'
                self.assertEqual(json.loads(marker.read_bytes()),
                                 {'path':key, 'result':line, 'sites':1})
                marker.unlink()

    def test_placement_pairs_and_bad_receipts(self):
        group = ['p2', 'p4', 'p8']
        lines = [f'0 0 0 {n} 0 0 0' for n in (2,4,8)]
        key = ''.join(z+' 0 30000000\n' for z in group)
        cache = self.root/('pairs-'+audit.digest(key.encode())+'.json')
        base = list(range(141))

        def placement(values):
            return 'P 6,' + ','.join(map(str, values))

        rows = []
        for n, line in zip((2,4,8), lines):
            rows.extend([placement(base)] + [placement(base+[141+j]) for j in range(n-1)])
            rows.append(line)

        def review(transcript):
            out = '\n'.join(transcript)+'\n'
            cache.write_text(json.dumps(dict(output=out, sha256=audit.digest(out.encode()))))
            hist = Counter()
            with patch.object(subprocess, 'check_output', side_effect=AssertionError('cache miss')):
                result = audit.pairs(self.root, group, lines, hist)
            return result, hist

        self.assertEqual(review(rows), ((35,0,141), Counter({2:1,4:1,8:1})))
        broken = rows.copy()
        broken[1] = placement(base[1:]+[145,146])
        for transcript in (broken, rows[:-1], rows+['extra']):
            with self.assertRaises((AssertionError, StopIteration)):
                review(transcript)


if __name__ == '__main__':
    unittest.main()
