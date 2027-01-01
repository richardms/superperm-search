"""Offline controls for simultaneous interval replacement and interrupted receipts."""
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
sys.path.insert(0,str(LAB))
import two_regions as trial
import bridge_edit

FIXED="1 0 16 29 -1 0 0 0 3000000 64666446666[4321]66664664[312]6[312]366646663[312]6[312]466466626663[213]65[213]46663[312]6[312]46666[4321]666646646666[4321]666646646666[4321]6666446664666\n"
PAIR="4 0 8 29 12 0 0 0 3000000 66646663[213]65[213]46666[4321]666646646666[4321]666646646666[4321]66663[213]66[312]36663[213]65[213]46666[4321]666646646666[4321]666646646666[4321]66663[213]65[213]466646\n"
FIXED_OUT="F 1 12 1 175603 37966 0 8 8 0 8 0 27 721 6664666446666[4321]666646646666[4321]66664663[312]6[312]46666[4321]666646664[132]56[132]366626664664[312]6[312]366646663[312]6[312]46646666[4321]66664466646\n"
PAIR_OUT="F 4 -1 2 1773544 763034 0 13 0 0 0 0 721 721 -\n"


DEEP_IN="18148 158 20 29 12 0 0 0 40000000 66646663[213]6[312]46666[4321]666646646666[4321]666646646666[4321]66664[312]6[312]3666446666[4321]666646646666[4321]666646646666[4321]66664[312]5[213]466646\n"
DEEP_OUT="F 18148 -1 2 9580398 2258232 0 1818 78 78 78 0 17 721 66646663[213]6[312]46666[4321]666646646666[4312]65[213]466466646646662666626646666[4321]66664664[312]6[312]3666446646664636646664[312]5[213]466646\n"


class TwoRegions(unittest.TestCase):
    def test_check_and_partial(self):
        plans=[trial.PILOT[i] for i in (1,4)]
        raw=FIXED_OUT+PAIR_OUT
        result=trial.stats(trial.check(plans,raw))
        self.assertEqual((result['pairs'],result['gap'],result['limited']),(8,27,0))
        for bad in (FIXED_OUT,PAIR_OUT+FIXED_OUT,raw.replace('F 4','F 6'),
                    raw.replace('8 8 0','8 8 9'),raw.replace('F 1','U 1')):
            with self.assertRaises(AssertionError):
                trial.check(plans,bad)

    def test_disjoint_sources(self):
        seeds=list(trial.cases('paired',None))
        self.assertEqual(len(seeds),895*23)
        self.assertEqual({p[1] for p in seeds[:895]},set(range(895)))
        self.assertEqual(len({tuple(p[1:]) for p in seeds}),len(seeds))
        for family in ('paired','exchange','budget','scores','asymmetric',
                       'focus','near','slide','units','interior','joint'):
            settings=list(trial.settings(family))
            self.assertEqual(len(settings),len(set(settings)))
            for i,width,pad,exchange,shift,delta in settings:
                self.assertLessEqual(i+width,51+12-pad)
                self.assertTrue(-1<=delta<=2)

    def test_extended_plan(self):
        a=list(trial.cases('paired',None))[18148]
        b=list(trial.cases('deep-paired',None))[18148]
        self.assertEqual(a[:-1],b[:-1])
        self.assertEqual(b[-1],40000000)
        stats=trial.check([b],DEEP_OUT)[0]
        self.assertEqual((stats['limited'],stats['pairs'],stats['gap']),(0,78,17))

    def test_stop_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            tmp=Path(d)
            exe=tmp/'exe'
            for name in (*trial.DATA,'exe'):
                (tmp/name).touch()
            groups=[[],[FIXED.split()[-1]]]
            with patch.object(trial,'HERE',tmp),patch.object(trial,'EXE',exe), \
                    patch.object(bridge_edit,'HERE',tmp),patch.object(trial,'load',return_value=groups), \
                    patch.object(subprocess,'check_output',return_value=FIXED_OUT) as call, \
                    patch.dict(os.environ,{'PCSHARE_REQUEST':str(tmp/'stop')}):
                (tmp/'stop').touch()
                self.assertIsNone(trial.run('pilot',1,1))
                call.assert_not_called()
                (tmp/'stop').unlink()
                folder=trial.run('pilot',1,1)
                trial.run('pilot',1,1)
                call.assert_called_once()
                data=json.loads((folder/'pilot-1.json').read_bytes())
                self.assertEqual(data['input'],FIXED)
                pending=folder/'pilot-1.pending'
                pending.write_text('partial')
                with self.assertRaisesRegex(RuntimeError,'pending'):
                    trial.run('pilot',1,1)
                self.assertEqual(pending.read_text(),'partial')
                call.assert_called_once()

    def test_native(self):
        if os.name!='nt' and not shutil.which('c++'):
            self.skipTest('Needs C++17')
        if os.name=='nt':
            vs=Path(os.environ.get("ProgramFiles",r"C:\Program Files"))/'Microsoft Visual Studio/2022'
            if not list(vs.glob('*/VC/Tools/MSVC/*/bin/Hostx64/x64/cl.exe')):
                self.skipTest('Needs MSVC')
        with tempfile.TemporaryDirectory() as d:
            for name in (*trial.SOURCE,*trial.DATA,'build.py'):
                shutil.copyfile(LAB/name,Path(d)/name)
            if trial.stopped():
                self.skipTest('Paused')
            subprocess.run([sys.executable,'-I','-B','build.py','--two'],cwd=d,timeout=180,check=True)
            if trial.stopped():
                self.skipTest('Paused')
            raw=subprocess.check_output([str(Path(d)/trial.EXE.name),'run'],input=FIXED+PAIR+DEEP_IN,
                                        cwd=d,text=True,timeout=90)
            self.assertEqual(raw,FIXED_OUT+PAIR_OUT+DEEP_OUT)


if __name__=='__main__':
    unittest.main()
