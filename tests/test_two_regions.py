"""Offline controls for simultaneous interval replacement and interrupted receipts."""
import json
import os
import re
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
import focus_gaps
import tail_repair
import tail_audit
import three_gaps
import middle_gaps
import middle_audit
import forced_core
import slim_core
import one_exchange
import balanced_gaps
import branch_loops
import contact_core
import reverse_audit
import unit_repairs
import wider_proof
from bridge_verify import main_rings

NEAR_IN="3721 891 20 29 12 0 0 -1 9000000 66646664[312]6[132]36666[4321]666646646666[4321]666646646666[4321]66664[312]6[312]36664[312]6[132]36666[4321]666646646666[4321]666646646666[4321]66664[132]5[312]466646\n"
NEAR_OUT="F 3721 -1 2 4272341 3522756 0 441 78 62 78 0 5 721 66646664[312]6[132]36666[4321]666646646666[4321]666646646666[4321]6666446663[312]66[132]36666[4321]666646645[213]4664666466636666[4132]56664[132]5[312]466646\n"
FIXED="1 0 16 29 -1 0 0 0 3000000 64666446666[4321]66664664[312]6[312]366646663[312]6[312]466466626663[213]65[213]46663[312]6[312]46666[4321]666646646666[4321]666646646666[4321]6666446664666\n"
PAIR="4 0 8 29 12 0 0 0 3000000 66646663[213]65[213]46666[4321]666646646666[4321]666646646666[4321]66663[213]66[312]36663[213]65[213]46666[4321]666646646666[4321]666646646666[4321]66663[213]65[213]466646\n"
FIXED_OUT="F 1 12 1 175603 37966 0 8 8 0 8 0 27 721 6664666446666[4321]666646646666[4321]66664663[312]6[312]46666[4321]666646664[132]56[132]366626664664[312]6[312]366646663[312]6[312]46646666[4321]66664466646\n"
PAIR_OUT="F 4 -1 2 1773544 763034 0 13 0 0 0 0 721 721 -\n"


DEEP_IN="18148 158 20 29 12 0 0 0 40000000 66646663[213]6[312]46666[4321]666646646666[4321]666646646666[4321]66664[312]6[312]3666446666[4321]666646646666[4321]666646646666[4321]66664[312]5[213]466646\n"
DEEP_OUT="F 18148 -1 2 9580398 2258232 0 1818 78 78 78 0 17 721 66646663[213]6[312]46666[4321]666646646666[4312]65[213]466466646646662666626646666[4321]66664664[312]6[312]3666446646664636646664[312]5[213]466646\n"


FOCUS_IN="18908 238 21 29 12 3 0 0 9000000 6664666446666[4321]666646646666[4321]666646646666[4321]66664[132]56[312]36664[132]5[312]46666[4321]666646646666[4321]666646646666[4321]66663[213]6[312]466646\n"
FOCUS_OUT="F 18908 -1 2 5057493 851461 0 1 2 2 2 0 11 721 6664666446666[4321]666646646666[4321]6666466466646626646664666446666[4321]6666466446646664[312]6[312]43664666[4321]66663[213]6[312]466646\n"


TAIL_OUT="F 26 -1 368 168347 43140 31 1167 0 131 0 8 66646663[213]6[312]46666[4321]666646646666[4321]6666466466646626646664666446666[4321]6666466446646664666463[312]6[312]32666646626646\n"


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
                       'focus','three','near','early','widen','slide','units','units20','interior','joint'):
            settings=list(trial.settings(family))
            self.assertEqual(len(settings),len(set(settings)))
            for i,width,pad,exchange,shift,delta in settings:
                self.assertLessEqual(i+width,51+12-pad)
                self.assertTrue(-1<=delta<=2)

    def test_independent_gaps(self):
        ring=focus_gaps.read_rings(LAB)
        readings=focus_gaps.available(ring)
        self.assertEqual(focus_gaps.gaps(FOCUS_OUT.split()[-1],ring,readings),focus_gaps.EXPECTED)
        self.assertEqual(len(focus_gaps.gaps(DEEP_OUT.split()[-1],ring,readings)),17)

    def test_shortest_release_by_direct_replay(self):
        # Check the optimized span calculation by direct exterior coverage.
        # A shorter success could always be enlarged to 25 rows.
        z=FOCUS_OUT.split()[-1]
        ring=focus_gaps.read_rings(LAB)
        readings=focus_gaps.available(ring)
        windows=focus_gaps.release_windows(z,ring,readings)
        self.assertEqual(windows,[(66,92)])
        rows=[]
        entry='1234567'
        for row in re.findall(r'\d(?:\[\d+\])?',z):
            group,entry=focus_gaps.visit(row,entry)
            rows.append(group)
        for size in (25,26):
            feasible=[]
            for lo in range(len(rows)-size+1):
                hi=lo+size
                occupied=set().union(*rows[:lo],*rows[hi:])
                labels={ring[e] for e in occupied}
                missing=set(focus_gaps.EXPECTED)
                for piece,ways in readings.items():
                    if len(labels & piece)<=1 and any(occupied.isdisjoint(w) for w in ways):
                        missing.difference_update(piece)
                if not missing:
                    feasible.append((lo,hi))
            self.assertEqual(feasible,windows if size==26 else [])

    def test_three_ring_boundaries(self):
        new=set(trial.settings('three'))
        self.assertEqual(len(new),24)
        self.assertTrue(new.isdisjoint(trial.settings('focus')))
        for offset,width,pad,shift,units,delta in new:
            self.assertEqual((shift,units,delta),(3,0,0))
            self.assertEqual(offset+width,51+(12-pad))
        self.assertEqual(sum(1 for p in trial.cases('three',None)),21480)

    def test_balanced_boundaries(self):
        settings=list(trial.settings('balanced'))
        self.assertEqual(len(set(settings)),32)
        self.assertEqual(len(settings),32)
        self.assertTrue(set(settings).isdisjoint(trial.settings('near')))
        self.assertTrue(set(settings).isdisjoint(trial.settings('joint')))
        for i,(start,width,pad,shift,units,delta) in enumerate(settings):
            self.assertEqual((shift,units,delta),(0,0,-1))
            self.assertLessEqual(start+width,51+(12-pad))
            if i<16:
                self.assertEqual(width,29)
            else:
                self.assertEqual(start+width,51+(12-pad))
        self.assertEqual(sum(1 for _ in trial.cases('balanced',None)),28640)
        first=next(trial.cases('deep-balanced',None))
        self.assertEqual(first,[0,0,20,29,11,0,0,-1,40000000])

    def test_early_starts(self):
        early=list(trial.settings('early'))
        near=[s for s in trial.settings('near') if s[3:]==(0,0,-1)]
        self.assertEqual(early,[(i,29,12,0,0,-1) for i in range(19)])
        self.assertEqual(sorted(s[0] for s in early+near),list(range(23)))
        self.assertTrue(set(early).isdisjoint(trial.settings('balanced')))
        plans=list(trial.cases('early',None))
        extended=list(trial.cases('deep-early',None))
        self.assertEqual(len(plans),17005)
        self.assertEqual(len(extended),len(plans))
        for i,(p,q) in enumerate(zip(plans,extended,strict=True)):
            self.assertEqual(p,[i,i*311%895,i//895,29,12,0,0,-1,9000000])
            self.assertEqual(q,[*p[:-1],40000000])

    def test_score_twenty_budget_transfer(self):
        settings=list(trial.settings('units20'))
        original=list(trial.settings('units'))
        self.assertEqual(settings,[(*s[:-1],-1) for s in original[12:24]+original[:12]])
        for family in ('units','near','early','balanced','widen','joint'):
            self.assertTrue(set(settings).isdisjoint(trial.settings(family)))
        plans=list(trial.cases('units20',None))
        deep=list(trial.cases('deep-units20',None))
        self.assertEqual(len(plans),21480)
        for i,(p,q) in enumerate(zip(plans,deep,strict=True)):
            self.assertEqual(p,[i,i*311%895,*settings[i//895],9000000])
            self.assertEqual(q,[*p[:-1],40000000])
            left=5*p[6]+p[5]
            right=-5*p[6]+p[7]-p[5]
            self.assertEqual(left+right,-1)
            self.assertEqual(left,(5,4,6,-5,-6,-4)[i//3580])

    def test_earlier_five_ring_transfers(self):
        early=list(trial.settings('early5'))
        later=[s for s in trial.settings('units20') if s[3:]==(0,-1,-1)]
        self.assertEqual(early,[(i,29,12,0,-1,-1) for i in range(19)])
        self.assertEqual(sorted(s[0] for s in early+later),list(range(23)))
        for family in ('units20','early','units','near','balanced','widen','joint'):
            self.assertTrue(set(early).isdisjoint(trial.settings(family)))
        plans=list(trial.cases('early5',None))
        deep=trial.cases('deep-early5',None)
        self.assertEqual(len(plans),17005)
        for i,(p,q) in enumerate(zip(plans,deep,strict=True)):
            self.assertEqual(p,[i,i*311%895,i//895,29,12,0,-1,-1,9000000])
            self.assertLessEqual(p[2]+p[3],51)
            self.assertEqual(q,[*p[:-1],40000000])

    def test_widen(self):
        settings=list(trial.settings('widen'))
        self.assertEqual(len(settings),18)
        for family in ('early','near','balanced','joint'):
            self.assertTrue(set(settings).isdisjoint(trial.settings(family)))
        plans=list(trial.cases('widen',None))
        deeper=list(trial.cases('deep-widen',None))
        self.assertEqual(len(plans),16110)
        for i,(p,q) in enumerate(zip(plans,deeper,strict=True)):
            width=30+i//5370
            self.assertEqual(p,[i,i*311%895,14+i//895%6,width,12,0,0,-1,9000000])
            self.assertEqual(q,[*p[:-1],40000000])

    def test_six_ring_transfer(self):
        # Left transfer case 20042, one of the limited 14-gap examples.
        z="6664666446666[4321]66664663666446666[4321]666646666[4321]666466646646666[4321]666646636664[312]6[312]26466636646646664[132]5[312]466646"
        ring=focus_gaps.read_rings(LAB)
        ways=focus_gaps.available(ring)
        gaps,whole=tail_audit.check_spelling(z,21,ring,ways)
        self.assertEqual(gaps,(24,30,64,238,322,370,372,380,431,473,477,606,608,693))
        self.assertEqual(whole,3)
        self.assertEqual(focus_gaps.release_windows(z,ring,ways,gaps),[(25,50)])
        main=forced_core.footprint(z,ring)
        common=forced_core.footprint(forced_core.EXAMPLE,ring)
        self.assertEqual(len(common-main),110)
        self.assertEqual(len(main-common-balanced_gaps.EXTRAS),104)
        rows=re.findall(r'\d(?:\[\d+\])?',z)
        _,start=focus_gaps.visit(''.join(rows[:25]),'1234567')
        entries,end=focus_gaps.visit(''.join(rows[25:50]),start)
        self.assertEqual((start,end,len(entries)),('5263417','4125367',140))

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

    def test_failed_run_preserves_partial_output(self):
        for failure in (subprocess.TimeoutExpired('worker',180,b'P x',b'timeout'),
                        subprocess.CalledProcessError(3,'worker','P x','failed')):
            with tempfile.TemporaryDirectory() as d:
                tmp=Path(d)
                for name in (*trial.DATA,'exe'):
                    (tmp/name).touch()
                with patch.object(trial,'HERE',tmp),patch.object(trial,'EXE',tmp/'exe'), \
                        patch.object(bridge_edit,'HERE',tmp), \
                        patch.object(trial,'load',return_value=[[],[FIXED.split()[-1]]]), \
                        patch.dict(os.environ,{'PCSHARE_REQUEST':str(tmp/'stop')}), \
                        patch.object(subprocess,'check_output',side_effect=failure) as call:
                    with self.assertRaises(type(failure)):
                        trial.run('pilot',1,1)
                    pending,=tmp.rglob('*.pending')
                    data=json.loads(pending.read_bytes())
                    self.assertEqual(data['input'],FIXED)
                    self.assertEqual(data['output'],'P x')
                    self.assertTrue(data['stderr'] and data['error'])
                    with self.assertRaisesRegex(RuntimeError,'pending'):
                        trial.run('pilot',1,1)
                    call.assert_called_once()

    def test_suffix_receipt_and_coverage(self):
        fields=tail_repair.validate(TAIL_OUT,26,-1)
        self.assertEqual(fields[-1],'8')
        ways=focus_gaps.available(focus_gaps.read_rings(LAB))
        gaps,_=tail_audit.check_spelling(TAIL_OUT.split()[-1],20,focus_gaps.read_rings(LAB),ways)
        self.assertEqual(gaps,(122,357,477,552,669,693,695,714))
        for bad in (TAIL_OUT.replace('F 26','F 27'),TAIL_OUT.replace('1167 0','1167 1'),
                    'L 26 -1 20 30',TAIL_OUT.replace('131 0','131 1')):
            with self.assertRaises(AssertionError):
                tail_repair.validate(bad,26,-1)

    def test_extra_exterior_controls(self):
        raw='F 28 0 378 112331 73911 18 36 2 36 0 11 66646663[213]6[312]46666[4321]666646646666[4321]66664664666466266466646663[213]6[312]46666[4321]6666466446646664[312]6[312]43664666[4321]66663[213]65[213]466646\n'
        fields=tail_repair.validate(raw,28,0,extra=True)
        self.assertEqual(fields[7:9],['2','36'])
        z=raw.split()[-1]
        (head,last),middle=three_gaps.split(z,27)
        self.assertEqual(head+middle+last,z)
        self.assertEqual(last,'6')
        self.assertEqual(focus_gaps.visit(head,'1234567')[1],'2415637')
        with self.assertRaises(AssertionError):
            tail_repair.validate(raw,28,0)
        with self.assertRaises(AssertionError):
            tail_repair.validate(raw.replace('36 2 36','36 1 36'),28,0,extra=True)

    def test_score_twenty_five_gaps(self):
        ring=focus_gaps.read_rings(LAB)
        ways=focus_gaps.available(ring)
        loops={k:v for k,v in ways.items() if len(k)==6}
        z=NEAR_OUT.split()[-1]
        gaps,whole=tail_audit.check_spelling(z,20,ring,ways)
        self.assertEqual((gaps,whole),((24,59,460,477,672),0))
        self.assertEqual(focus_gaps.release_windows(z,ring,loops,gaps),[(66,81)])
        self.assertEqual(len(main_rings(NEAR_IN.split()[-1],ring))-len(main_rings(z,ring)),1)

    def test_shorter_interval_repair(self):
        raw="F 15 0 418 26906 33 1 9 0 9 0 4 66646664[312]6[132]36666[4321]666646646666[4321]666646646666[4321]6666446663[312]66[132]36666[4321]666646645[213]4664666466636666[4312]6664[132]5[312]466646\n"
        fields=tail_repair.validate(raw,15,0,middle=66)
        self.assertEqual(fields[-1],'4')
        ring=focus_gaps.read_rings(LAB)
        ways=focus_gaps.available(ring)
        z=NEAR_OUT.split()[-1]
        middle_gaps.verify(z,ring,ways)
        repaired=z.replace('64666466636666[4132]5','64666466636666[4312]')
        self.assertEqual(repaired,raw.split()[-1])
        self.assertEqual(tail_audit.check_spelling(repaired,20,ring,ways),((59,460,477,672),0))
        with self.assertRaises(AssertionError):
            tail_repair.validate(raw,15,0,middle=63)

    def test_individual_coverage_without_joint_closure(self):
        ring=focus_gaps.read_rings(LAB)
        ways=focus_gaps.available(ring)
        z="66646664[312]6[132]36666[4321]666646646666[4321]666646646666[4321]6666446663[312]66[132]36666[4321]666646646666[4321]666646646666[4321]66664[132]5[312]466646"
        self.assertEqual(middle_audit.check_pass(z,ring,ways),{0:12,3:1,4:1})
        # A connected test case must never be classified as an obstruction.
        with self.assertRaisesRegex(RuntimeError,'connected forest'):
            middle_audit.obstruction(set(range(691)),set(range(690,720)),[])

    def test_relaxed_closure_condition(self):
        if trial.stopped():
            self.skipTest('Paused')
        common=forced_core.prove()
        self.assertEqual(len(common),491)
        self.assertEqual(len(forced_core.REQUIRED),58)
        self.assertTrue(common.isdisjoint(forced_core.REQUIRED))
        # Optional components may remain separate. Reaching the required
        # ring suffices to prevent a negative certificate.
        with self.assertRaisesRegex(RuntimeError,'Relaxed solution'):
            forced_core.obstruction({0,1},{2},{1,2},[])
        # Reaching an optional vertex is sufficient even without
        # reaching the common main component.
        with self.assertRaisesRegex(RuntimeError,'Relaxed solution'):
            forced_core.obstruction({0,1},{2},{2,3},[])
        self.assertEqual(forced_core.obstruction({0,1},{3},{1,2},[]),(0,1))

    def test_smaller_obstruction(self):
        if trial.stopped():
            self.skipTest('Paused')
        self.assertEqual(slim_core.prove(),521)

    def test_budget_repairs_and_splices(self):
        ring=focus_gaps.read_rings(LAB)
        ways=focus_gaps.available(ring)
        examples=["6664666446666[4321]666646646666[4321]666646646666[4321]66663[213]6[312]46663[312]66[132]36666[4321]666646645[213]4664666466636666[4312]6664[312]6[132]366646",
                  "6664666446666[4321]666646646666[4321]666646646666[4321]66663[213]6[312]46663[312]65[213]46666[4321]666646645[213]4664666466636666[4312]6664[312]6[132]366646"]
        paths=set(unit_repairs.splices())
        self.assertEqual(len(paths),600)
        self.assertEqual(len({forced_core.footprint(q,ring) for q in paths}),64)
        mains=set()
        for z in examples:
            self.assertEqual(tail_audit.check_spelling(z,20,ring,ways),((59,460,477,672,677,691),0))
            q=unit_repairs.repair(z,ring,*unit_repairs.REPAIRS[1])
            self.assertIn(q,paths)
            self.assertEqual(middle_audit.check_pass(q,ring,ways),{0:12,3:1,4:1})
            mains.add(forced_core.footprint(q,ring))
        self.assertEqual(len(mains),1)
        extra=mains.pop()-forced_core.footprint(forced_core.EXAMPLE,ring)
        self.assertEqual(extra,{19,22,23,29,32,56,61,62,245,248,353,689,692,693,695})
        a="66646664[312]6[132]36666[4321]666646646666[4321]666646646666[4321]66664636664[312]55[312]46666[4321]66664664[312]4664666466636666[4132]56664[312]5[213]466646"
        q=unit_repairs.repair(a,ring,*unit_repairs.REPAIRS[0])
        self.assertEqual(tail_audit.check_spelling(q,21,ring,ways),((311,353,692,693),14))
        clash="66646664[312]5[213]46666[4321]666646646666[4321]666646646666[4321]66663[312]6[312]4664663[213]6[312]46666[4321]666646645[213]4664666466636666[4312]6663[213]65[213]466646"
        self.assertIn(unit_repairs.REPAIRS[1][0],clash)
        self.assertIsNone(unit_repairs.repair(clash,ring,*unit_repairs.REPAIRS[1]))

    def test_reverse_budget_repair(self):
        ring=focus_gaps.read_rings(LAB)
        ways=focus_gaps.available(ring)
        first="66646664[312]5[213]46666[4321]666646646666[4321]666646646666[4321]6666446663[312]65[213]46666[4321]66664664662666466366646636662664[132]56[132]366646"
        later="66646663[213]65[213]46666[4321]666646646666[4321]666646646666[4321]66664[312]6[312]36663[213]65[213]46666[4321]66664664662666466366646636662663[213]65[213]466646"
        self.assertEqual(tail_audit.check_spelling(first,20,ring,ways),(reverse_audit.GAPS,0))
        self.assertIn(reverse_audit.repair(first),set(unit_repairs.splices()))
        q=reverse_audit.repair(later)
        paths=set(reverse_audit.splices())
        self.assertIn(q,paths)
        self.assertEqual(len(paths),2000)
        self.assertTrue(paths.isdisjoint(unit_repairs.splices()))
        self.assertEqual(tail_audit.check_spelling(q,21,ring,ways),((),14))
        mains={forced_core.footprint(z,ring) for z in paths}
        common=frozenset.intersection(*mains)
        union=frozenset.union(*mains)
        self.assertEqual((len(mains),len(common),len(union)),(128,491,526))
        self.assertEqual(union-common,reverse_audit.EXTRAS)
        self.assertEqual(len(common & forced_core.footprint(forced_core.EXAMPLE,ring)),462)

    def test_three_coupled_substitutions(self):
        from itertools import product
        ring=focus_gaps.read_rings(LAB)
        ways=focus_gaps.available(ring)
        known=set(unit_repairs.splices())
        suffix='6666[4321]666646646666[4312]65[213]462666644666466466646646666[4321]66664664636664466266636646646664466646'
        edits=(('6[4312]65[213]','6[4321]6'),
               ('4626666446664664666466','66646646666[4321]6666446663[312]6[312]'),
               ('3666446626663664664','666[4321]666646646666[4321]6'))
        gaps=(24,30,61,64,173,187,229,248,249,322,375,377,693)
        clashes={(0,0,1):24,(0,1,0):52,(0,1,1):8,(1,0,1):24,(1,1,0):44}
        for start in ('3[213]6[312]4','4[132]5[312]4','4[312]5[213]4','4[312]6[132]3'):
            z='6664666'+start+suffix
            self.assertEqual(tail_audit.check_spelling(z,20,ring,ways),(gaps,2))
            for flags in product((0,1),repeat=3):
                q=z
                for use,(old,new) in zip(flags,edits):
                    if use:
                        self.assertEqual(q.count(old),1)
                        entry=focus_gaps.visit(z.split(old)[0],'1234567')[1]
                        self.assertEqual(focus_gaps.visit(old,entry)[1],focus_gaps.visit(new,entry)[1])
                        q=q.replace(old,new)
                entry='1234567'
                used=set()
                repeated=set()
                for token in re.findall(r'\d(?:\[\d+\])?',q):
                    batch,entry=focus_gaps.visit(token,entry)
                    labels={ring[e] for e in batch}
                    self.assertEqual(len(batch),len(labels))
                    repeated.update(labels & used)
                    used.update(labels)
                self.assertEqual(entry,'1345267')
                self.assertEqual(len(repeated),clashes.get(flags,0))
                if flags==(1,0,0):
                    self.assertEqual(len(tail_audit.check_spelling(q,20,ring,ways)[0]),15)
                if flags==(1,1,1):
                    self.assertIn(q,known)
                    self.assertEqual(tail_audit.check_spelling(q,21,ring,ways),((),14))

    def test_all_five_ring_minima(self):
        """The two extra starts need a fourth boundary-preserving substitution."""
        from itertools import product
        ring=focus_gaps.read_rings(LAB)
        ways=focus_gaps.available(ring)
        known=set(unit_repairs.splices())
        starts=('3[213]6[312]4','4[132]5[312]4','4[312]5[213]4','4[312]6[132]3','44')
        first=('6[4312]65[213]','6[4312]6[312]')
        second=('4626666446664664666466','66646646666[4321]6666446663[312]6[312]')
        third=('3666446626663664664','666[4321]666646646666[4321]6')
        fourth=('4[312]6[312]','46')
        gaps=((24,30,61,64,173,187,229,248,249,322,375,377,693),
              (24,30,61,64,159,173,209,248,249,322,375,377,693))
        seen=set()
        results=set()
        for start,source in product(starts,first):
            extra=start=='44'
            middle=fourth[0] if extra else fourth[1]
            z=('6664666'+start+'6666[4321]66664664666'+source+second[0]
               +'46666[4321]6666466'+middle+third[0]+'6664466646')
            seen.add(z)
            self.assertEqual(tail_audit.check_spelling(z,20,ring,ways),(gaps[extra],2))
            edits=[(source,'6[4321]6'),second,third]
            if extra:
                edits.append(fourth)
            for old,new in edits:
                self.assertEqual(z.count(old),1)
                before=z.split(old)[0]
                self.assertIsNotNone(re.fullmatch(r'(?:\d(?:\[\d+\])?)*',before))
                entry=focus_gaps.visit(before,'1234567')[1]
                self.assertEqual(focus_gaps.visit(old,entry)[1],focus_gaps.visit(new,entry)[1])
            # Edit 3 is the only one that raises the score. Check every
            # subset containing it, including the three-edit attempt on 44.
            for flags in product((0,1),repeat=len(edits)):
                if not flags[2]:
                    continue
                q=z
                for use,(old,new) in zip(flags,edits):
                    if use:
                        self.assertEqual(q.count(old),1)
                        q=q.replace(old,new)
                entry='1234567'
                occupied=set()
                repeated=set()
                for token in re.findall(r'\d(?:\[\d+\])?',q):
                    entries,entry=focus_gaps.visit(token,entry)
                    labels={ring[e] for e in entries}
                    self.assertEqual(len(labels),len(entries))
                    repeated.update(occupied & labels)
                    occupied.update(labels)
                self.assertEqual(entry,'1345267')
                self.assertEqual(not repeated,all(flags))
                if flags==(1,1,1,0):
                    self.assertEqual(len(repeated),3)
                if all(flags):
                    self.assertIn(q,known)
                    self.assertEqual(tail_audit.check_spelling(q,21,ring,ways),((),14))
                    results.add(q)
        self.assertEqual((len(seen),len(results)),(10,5))

    def test_four_ring_windows_and_refills(self):
        import four_windows as windows
        ring=focus_gaps.read_rings(LAB)
        ways=focus_gaps.available(ring)
        paths=windows.examples()
        self.assertEqual(len(paths),10)
        for z in sorted(paths):
            self.assertEqual(windows.analyze(z,ring,ways),
                             (((31,51),),10,(((27,33),(47,51)),)))
            outcome=(((10,20,10,0),1),)
            self.assertEqual(windows.refills(z,ring,ways,10),(3,1,outcome))
            self.assertEqual(windows.refills(z,ring,ways,15),(72,23,outcome))

    def test_four_single_row_extensions(self):
        import four_windows as windows
        ring=focus_gaps.read_rings(LAB)
        ways=focus_gaps.available(ring)
        expected=[(16,173,23),(13,21,23),(16,72,34),(16,72,37)]
        for cut,(budget,left,right) in zip(windows.EXTENSIONS,expected,strict=True):
            for z in sorted(windows.examples()):
                outcome=(((11,20,10,0),1),)
                self.assertEqual(windows.refills(z,ring,ways,budget,cut),
                                 (left,right,outcome))
                with self.assertRaises(AssertionError):
                    windows.refills(z,ring,ways,budget+1,cut)

    def test_wider_groups(self):
        ring=focus_gaps.read_rings(LAB)
        ways=focus_gaps.available(ring)
        common,outer=wider_proof.bounds(ring,ways)
        panels=list(wider_proof.panels(common,ways))
        self.assertEqual(len(panels),415)
        # Check coverage of critical removals directly against all pieces.
        choices={p for p in ways if p&wider_proof.GAPS}
        self.assertEqual(len(choices),99)
        critical=set().union(*(p&common for p in choices if len(p&common)<=4))
        seen={}
        for forced,options,blocks in panels:
            for d in options:
                self.assertTrue(d<=critical)
                self.assertEqual(seen.setdefault(d,forced),forced)
                self.assertEqual(len(d)+len(blocks),3)
        self.assertEqual(len(seen),3430)
        for d,forced in seen.items():
            left=set(wider_proof.GAPS)
            fixed=common-d
            for p in choices:
                if len(p&fixed)<=1:
                    left-=p
            self.assertEqual(left,forced)
        # This group requires subdivision. Both halves must be checked.
        graph=wider_proof.graph_for(ways)
        final=[]
        self.assertEqual(wider_proof.check_panel(graph,common,outer,panels[9],final),(4,4108))
        self.assertEqual(len(final),4)
        for fixed,required,allowance in final:
            self.assertGreater(wider_proof.explicit_check(fixed,required,allowance,ways),0)

    def test_two_exchanges(self):
        graph=one_exchange.incidence(5,[],[{1,2}])
        # An extra outer contact changes the answer on this small graph.
        self.assertGreater(one_exchange.reject(graph,{0},{1,3,4},allowance=1),0)
        with self.assertRaisesRegex(RuntimeError,'Relaxed solution'):
            one_exchange.reject(graph,{0},{1,3,4},allowance=2)
        self.assertGreater(one_exchange.reject(graph,{0},{1,3},allowance=0),0)
        with self.assertRaisesRegex(RuntimeError,'branch limit'):
            one_exchange.reject(graph,{0},{1,3,4},limit=1,allowance=2)

    def test_four_gap_contacts(self):
        ring=focus_gaps.read_rings(LAB)
        ways=focus_gaps.available(ring)
        main=forced_core.footprint(contact_core.EXAMPLE,ring)
        outer=frozenset(range(720))-main-contact_core.ADDITIONS
        self.assertEqual(len(main),491)
        self.assertEqual(len(outer),199)
        self.assertEqual(tail_audit.check_spelling(contact_core.EXAMPLE,21,ring,ways),
                         ((311,353,692,693),14))
        # Enumerate unreached rings directly for every single removal.
        # No assumptions about which of the four gaps must be visited.
        allowed={}
        for c in main:
            fixed=main-{c}
            missing=set(outer)
            for p in ways:
                if len(p&fixed)<=1:
                    missing-=p
            if len(missing)<=2:
                allowed[c]=missing
        self.assertEqual(allowed,{112:{311,353},616:{311,353},665:{311},689:{311}})
        self.assertEqual({next(iter(d)):s for d,s in contact_core.candidates(main,ways)
                          if len(d)==1},allowed)

    def test_single_exchange_allowance(self):
        # Toy pieces permit a direct check of the two relaxations.
        # The compulsory piece reaches one outer vertex through an
        # optional vertex, and a second vertex can be on the main.
        graph=one_exchange.incidence(5,[],[{1,2}])
        with self.assertRaisesRegex(RuntimeError,'Relaxed solution'):
            one_exchange.reject(graph,{0},{1,3})
        # With two further isolated vertices one free merge cannot suffice.
        self.assertGreater(one_exchange.reject(graph,{0},{1,3,4}),0)
        # Merging the compulsory piece into the main invalidates the
        # loop meeting that component twice. No other loop is available.
        graph=one_exchange.incidence(5,[{0,1,2,3}],[{0,1}])
        self.assertGreater(one_exchange.reject(graph,{0},{1,2,3}),0)
        # A usable loop and the free merge give a surviving branch.
        graph=one_exchange.incidence(5,[{1,2}],[{0,1}])
        with self.assertRaisesRegex(RuntimeError,'Relaxed solution'):
            one_exchange.reject(graph,{0},{1,2,3})
        with self.assertRaisesRegex(RuntimeError,'branch limit'):
            one_exchange.reject(graph,{0},{1,2,3},limit=1)

    def test_exchange_groups(self):
        ring=focus_gaps.read_rings(LAB)
        common=forced_core.footprint(forced_core.EXAMPLE,ring)
        blocks=list(one_exchange.groups(common))
        self.assertEqual(len(blocks),36)
        self.assertEqual(sum(map(len,blocks)),491)
        self.assertEqual(frozenset.union(*blocks),common)
        self.assertEqual(len(common|one_exchange.EXTRAS),511)

    def test_balanced_transfer(self):
        ring=focus_gaps.read_rings(LAB)
        z=NEAR_OUT.split()[-1]
        repaired=balanced_gaps.repair(z,ring)
        self.assertIsNotNone(repaired)
        self.assertIsNone(balanced_gaps.repair(repaired,ring))
        self.assertEqual(tail_audit.check_spelling(
            repaired,21,ring,focus_gaps.available(ring)),((),14))

    def test_attachment_count(self):
        from functools import cache
        ring=focus_gaps.read_rings(LAB)
        common=forced_core.footprint(forced_core.EXAMPLE,ring)
        parts=balanced_gaps.additions(common,focus_gaps.available(ring))
        # Independent inclusion/exclusion recurrence for the 28 choices.
        @cache
        def count(options):
            if not options:
                return 1
            x=max(options,key=lambda p:sum(bool(p&q) for q in options))
            return count(options-{x})+count(frozenset(q for q in options if not x&q))
        self.assertEqual(count(frozenset(parts)),23887872)
        self.assertEqual(balanced_gaps.count_unions(parts),23887872)
        blocks=list(balanced_gaps.larger_groups(common))
        self.assertEqual(len(blocks),40)
        self.assertEqual(sum(map(len,blocks)),491)
        self.assertEqual(frozenset.union(*blocks),common)
        self.assertEqual(len(common|balanced_gaps.EXTRAS),521)

    def test_indirect_attachments_against_explicit_growth(self):
        # Direct choices can overlap. The indirect pieces allow a chain,
        # an ambiguous outer signature and a forbidden double contact.
        parts=[frozenset(p) for p in (range(5),range(4,9),range(9,14))]
        loops=[frozenset(p) for p in (
            [1,14,15,16,17,18],[6,14,15,16,17,18],
            [17,19,20,21,22,23],[2,3,24,25,26,27],
            [9,14,19,24,28,29],[9,30,31,32,33,34],
            [14,15,35,36,37,38],[1,9,10,11,12,13])]
        explicit={frozenset()}
        for part in parts:
            explicit|={v|part for v in explicit if not v&part}
        for limit in range(3):
            ext=branch_loops.Extensions(parts,loops,limit)
            self.assertEqual(ext.count(),len(explicit))
            self.assertTrue(all(ext.includes(v) for v in explicit))
            self.assertFalse(ext.includes(frozenset({999})))
            self.assertFalse(ext.includes(parts[0]|loops[3]))
            if limit==2:
                self.assertTrue(ext.includes(parts[0]|loops[0]|loops[2]))
            explicit|={v|p for v in explicit for p in loops if len(v&p)==1}

    def test_indirect_attachment_count(self):
        if trial.stopped():
            self.skipTest('Paused')
        ring=focus_gaps.read_rings(LAB)
        common=forced_core.footprint(forced_core.EXAMPLE,ring)
        ways=focus_gaps.available(ring)
        parts=balanced_gaps.additions(common,ways)
        indirect=[p for p in ways if len(p)==6 and not p&common]
        ext=branch_loops.Extensions(parts,indirect,2)
        self.assertTrue(ext.includes(balanced_gaps.EXTRAS))
        self.assertEqual(ext.count(),7763654016)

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
            raw=subprocess.check_output([str(Path(d)/trial.EXE.name),'run'],input=FIXED+PAIR+FOCUS_IN+NEAR_IN,
                                        cwd=d,text=True,timeout=90)
            self.assertEqual(raw,FIXED_OUT+PAIR_OUT+FOCUS_OUT+NEAR_OUT)
            if trial.stopped():
                self.skipTest('Paused')
            audited=subprocess.check_output([str(Path(d)/trial.EXE.name),'audit'],input=DEEP_IN,
                                            cwd=d,text=True,timeout=90)
            line,check=audited.splitlines()
            self.assertEqual(line+'\n',DEEP_OUT)
            tag,idx,total,clashes=check.split()
            self.assertEqual((tag,idx),('J','18148'))
            self.assertGreater(int(clashes),0)
            self.assertEqual(int(total)-int(clashes),78)
            ring={s.split()[0]:int(s.split()[1]) for s in (LAB/'perm.dat').read_text().splitlines()}
            for original,answer in [(DEEP_IN,DEEP_OUT),(FOCUS_IN,FOCUS_OUT)]:
                old,new=original.split()[-1],answer.split()[-1]
                before,after=main_rings(old,ring),main_rings(new,ring)
                self.assertNotEqual(before,after)
                self.assertEqual(len(before),len(after))
                rows=re.findall(r'(\d)(?:\[(\d+)\])?',new)
                self.assertEqual(sum(int(x)-5*(1+(len(j)==4)) for x,j in rows),21)


if __name__=='__main__':
    unittest.main()
