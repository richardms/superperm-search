"""No live searches or remote services. Check the paired native ranking."""
from pathlib import Path
import importlib.util
from itertools import permutations
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

LAB=Path(__file__).resolve().parents[1]/'experiments/map_elites'
spec=importlib.util.spec_from_file_location('joint_fold',LAB/'joint_fold.py')
trial=importlib.util.module_from_spec(spec)
spec.loader.exec_module(trial)


def toolchain():
    if os.name != 'nt':
        return bool(shutil.which('c++'))
    vs=Path(os.environ.get('ProgramFiles', r'C:\Program Files'))/'Microsoft Visual Studio/2022'
    return any((p/'bin/Hostx64/x64/cl.exe').exists() for p in vs.glob('*/VC/Tools/MSVC/*'))


class JointFold(unittest.TestCase):
    def test_both_directions_required(self):
        raw='D 0 0 1 20 16 70 40 0 12 34 600\nR 0 0\n'
        plan=[0,1,20,16,1]
        info=dict(plan=plan,text=raw,sha256=trial.sha256(raw.encode()).hexdigest())
        with self.assertRaises(AssertionError):
            trial.validate(info,plan)

    def test_stop_before_recording_slice(self):
        for tag, marker in [('U', 'unresolved.json'), ('W', 'record.json')]:
            with self.subTest(tag=tag), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                text = tag + ' candidate\n'
                with patch.object(trial, 'HERE', root), patch.object(trial, 'folder', return_value=root), \
                     patch.object(subprocess, 'check_output', return_value=text) as call:
                    if trial.stopped():
                        self.skipTest('Paused')
                    with self.assertRaisesRegex(RuntimeError, marker):
                        trial.run([[0,5,20,16,1], [5,5,20,16,1]])
                    call.assert_called_once()
                self.assertEqual(json.loads((root/marker).read_bytes())['text'], text)
                self.assertFalse(list(root.glob('0-*.json')))

    def test_preserve_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            receipt = root/'0-5-20-16-1.pending'
            receipt.write_text('partial output')
            with patch.object(trial, 'HERE', root), patch.object(trial, 'folder', return_value=root), \
                 patch.object(subprocess, 'check_output') as launch:
                if trial.stopped():
                    self.skipTest('Paused')
                with self.assertRaisesRegex(RuntimeError, 'pending'):
                    trial.run([[0,5,20,16,1]])
                launch.assert_not_called()
            self.assertEqual(receipt.read_text(), 'partial output')

    def test_diagnostic_pause(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for f in ('joint_fold.py', 'joint_diag.py'):
                shutil.copyfile(LAB/f,root/f)
            (root/'build.py').write_text("from pathlib import Path\nPath('PAUSE').touch()\n")
            for pre in (True, False):
                if pre:
                    (root/'PAUSE').touch()
                cmd = [sys.executable, '-I', '-B', 'joint_diag.py', 'unused', '--build']
                out = subprocess.check_output(cmd, cwd=root, text=True, timeout=20)
                self.assertEqual(out.strip(), 'Incomplete, resume after release.')
                (root/'PAUSE').unlink()

    def test_checkpoint_signal(self):
        with tempfile.TemporaryDirectory() as tmp:
            signal=Path(tmp)/'request'
            with patch.object(trial,'HERE',Path(tmp)),patch.dict(os.environ,{'PCSHARE_REQUEST':str(signal)}):
                self.assertFalse(trial.stopped())
                signal.touch()
                self.assertTrue(trial.stopped())

    @unittest.skipUnless(toolchain(), 'requires a C++17 toolchain')
    def test_rankings_and_residual_pair(self):
        expected=[
            '4a962c5846c4ab75f3024506ff4a72171e47623d1d84effda16d70bd93710daa',
            '696a2f647472c6e5b6d3f873f330187abdffc736a1ce3e10d59c5539f0b6d639',
            '693f82d8cbf80fdf893d47a405d8cc53f7e2d314aaa50828dfe3af5be2d07e36',
        ]
        with tempfile.TemporaryDirectory() as tmp:
            if trial.stopped():
                self.skipTest('Paused')
            for name in (*trial.FILES, 'joint_fold.py', 'build.py'):
                shutil.copyfile(LAB/name,Path(tmp)/name)
            cmd=[sys.executable,'-I','-B','joint_fold.py','35','5','20','16','--build']
            text=subprocess.check_output(cmd,cwd=tmp,text=True,timeout=180)
            if 'Incomplete' in text or trial.stopped():
                self.skipTest('Interrupted')
            self.assertIn('Complete ', text)
            for mode, digest in enumerate(expected,1):
                receipts=list(Path(tmp).glob(f'joint_replay/*/35-5-20-16-{mode}.json'))
                self.assertEqual(len(receipts),1)
                data=json.loads(receipts[0].read_bytes())
                trial.validate(data,[35,5,20,16,mode])
                self.assertEqual(data['sha256'],digest)
            z=('64666446666[4321]666646646666[4321]666646646666[4321]66663[213]65[213]46663'
               '[312]65[213]46666[4321]666646646666[4321]666646646666[4321]66663[213]65[213]46664666')
            exe=Path(tmp)/trial.EXE.name
            out=subprocess.check_output([str(exe),'--check'],cwd=tmp,input=z+'\n',
                                        text=True,timeout=60).splitlines()
            tag, word=out[0].split()
            self.assertEqual((tag,len(word)),('V',5905))
            self.assertTrue({''.join(p) for p in permutations('1234567')} <=
                            {word[i:i+7] for i in range(len(word)-6)})
            self.assertEqual(out[-2], 'B 4 4 0 0 1 0 1')
            self.assertEqual(out[-1],'H 1 10 6 5 10 0 1')
            deep=[l.split() for l in out if l.startswith('A ') and l.split()[3]=='34']
            self.assertEqual(len(deep),1)
            self.assertEqual(list(map(int,deep[0][4:])), [0,0,0,1,0,0]*2)


if __name__=='__main__':
    unittest.main()
