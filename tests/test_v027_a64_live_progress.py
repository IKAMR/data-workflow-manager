"""Progress clocks and bounded index milestones, using synthetic workloads."""
from datetime import datetime, timezone
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace as NS
import os
import subprocess
import sys
import unittest

from app.progress_v027_a64 import (
    Count, DocumentProgressReporter, Milestones, ProgressMeasure,
    MILESTONE_PREFIX, PREPARING, count_from_status, milestone_step, parse_count,
)
from app.run_status_v027_a23 import RunTelemetry, LiveSnapshot

ROOT = Path(__file__).resolve().parents[1]


class Clock:
    def __init__(self): self.now = 100.0
    def __call__(self): return self.now
    def advance(self, seconds): self.now += seconds


def status(done, total=2_500_000, indexed=None, state='running'):
    return dict(done=done, total=total, indexed=done if indexed is None else indexed,
                state=state, current='sensitive-filename.pdf', message='not for log')


def ev(kind, message='', progress=None, job_id='JOB-001'):
    return NS(kind=kind, job_id=job_id, message=message, progress=progress)


class CounterTests(unittest.TestCase):
    def test_million_file_counts_and_norwegian_grouping(self):
        count = parse_count('Dokumentindeks: 10 000 / 2 500 000 behandlet; 9 900 med tekst')
        self.assertEqual(count, Count('document', 10000, 2500000, 9900))
        self.assertEqual(parse_count(count.message), count)
        self.assertEqual(parse_count('Siegfried: 1,234 av 5,000 filer analysert'), Count('siegfried', 1234, 5000))

    def test_invalid_and_untrusted_values_are_not_counts(self):
        for line in ('Dokumentindeks: 10 / 9 behandlet; 8 med tekst',
                     'Dokumentindeks: 1 / 10 behandlet; 2 med tekst',
                     'Dokumentindeks: – / 10 behandlet; 0 med tekst',
                     'Siegfried: 2 50 av 1000 filer analysert',
                     'Siegfried: 2 av 10 filer analysert\nraw text',
                     'C:/sensitive.xml: 5 metadatafelt'):
            with self.subTest(line=line): self.assertIsNone(parse_count(line))
        self.assertIsNone(count_from_status(status(None)))
        self.assertIsNone(count_from_status(status(True)))
        self.assertIsNone(count_from_status(status(1, indexed=2)))

    def test_unknown_total_metadata_counts(self):
        a = parse_count('Indekserer arkivstruktur: 1,234 objekter')
        b = parse_count('offentligJournal.xml: 20,000 metadatafelt')
        self.assertEqual((a.done, a.total), (1234, None))
        self.assertEqual((b.done, b.total), (20000, None))
        self.assertIn('total ukjent', b.message)

    def test_adaptive_steps(self):
        self.assertEqual([milestone_step(n) for n in (678, 3696, 100000, 2500000)],
                         [100, 1000, 5000, 10000])


class MilestoneTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.m = Milestones(clock=self.clock)

    def due(self, done, total=2500000, **kw):
        return self.m.due(Count('document', done, total, done), **kw)

    def test_resume_at_first_actual_counter(self):
        self.assertTrue(self.due(1999990))
        self.assertFalse(self.due(1999991))
        self.assertTrue(self.due(2000000))
        self.assertFalse(self.due(2000001))

    def test_time_interval_needs_new_processed_units(self):
        self.assertTrue(self.due(0))
        self.clock.advance(60)
        self.assertFalse(self.due(0))
        self.assertTrue(self.due(1))
        self.assertFalse(self.due(2))

    def test_crossed_threshold_uses_actual_not_invented_count(self):
        self.assertTrue(self.due(0))
        self.assertTrue(self.due(10005))
        self.assertEqual(self.m.last.done, 10005)
        self.assertFalse(self.due(10004))

    def test_final_partial_count_logged_once(self):
        self.assertTrue(self.due(0))
        self.assertTrue(self.due(22, final=True))
        self.assertFalse(self.due(22, final=True))


class TelemetryTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.t = RunTelemetry(monotonic=self.clock, wall_clock=lambda: datetime(2026, 12, 1, tzinfo=timezone.utc))
        self.t.observe(ev('run.started'))
        self.t.observe(ev('run.log', 'START: Dokumentfulltekstindeksering'))

    def snap(self): return self.t.snapshot('JOB-001')

    def count(self, done, total=2500000):
        c = Count('document', done, total, done)
        self.t.observe(ev('run.progress', c.message, done/total if total else 0))

    def test_same_count_livstegn_does_not_reset_progress_age(self):
        self.count(10000)
        self.clock.advance(73)
        self.count(10000)
        s = self.snap()
        self.assertEqual((s.since_signal,s.since_progress),('00:00:00','00:01:13'))
        self.assertIn('usikker', s.count_summary)
        self.count(10001)
        self.assertEqual(self.snap().since_progress, '00:00:00')

    def test_percent_rounding_does_not_hide_actual_progress(self):
        self.count(10000); self.clock.advance(15); self.count(10001)
        self.assertEqual(self.snap().operation_percent, 0)
        self.assertEqual(self.snap().since_progress, '00:00:00')
        self.assertIn('10 001', self.snap().count_summary)

    def test_near_complete_count_never_rounds_to_100(self):
        self.count(2499999)
        self.assertEqual(self.snap().operation_percent,99)
        self.count(2500000)
        self.assertEqual(self.snap().operation_percent,100)
        self.assertTrue(self.t.active)

    def test_blank_numeric_measurement_is_not_new_message(self):
        self.t.observe(ev('run.progress', 'Tester', .1))
        self.clock.advance(80)
        self.t.observe(ev('run.progress', '', .2))
        self.assertEqual((self.snap().since_signal,self.snap().since_progress),('00:01:20','00:00:00'))
        self.clock.advance(10)
        self.t.observe(ev('run.progress', 'livstegn', .2))
        self.assertEqual(self.snap().since_progress, '00:00:10')

    def test_regressing_fraction_is_not_progress(self):
        self.t.observe(ev('run.progress','Fase',.4)); self.clock.advance(40)
        self.t.observe(ev('run.progress','ny fase',.2))
        self.assertEqual(self.snap().since_progress,'00:00:40')
        self.assertEqual(self.snap().operation_percent,20)

    def test_eta_excludes_preexisting_resume_count(self):
        self.count(2000000)
        self.clock.advance(10); self.count(2000010)
        self.clock.advance(10); self.count(2000020)
        rate,eta=self.t.measure.estimate(self.clock())
        self.assertEqual(rate,1.0)
        self.assertIn('138 t',eta)
        self.assertIn('2 000 020', self.snap().count_summary)

    def test_preparing_does_not_create_false_zero_percent(self):
        self.t.observe(ev('run.progress',PREPARING,0))
        self.clock.advance(9)
        self.t.observe(ev('run.progress',PREPARING,0))
        self.assertIsNone(self.snap().operation_percent)
        self.assertEqual(self.snap().since_progress,'--:--:--')
        self.assertEqual(self.snap().operation_elapsed,'00:00:09')

    def test_unknown_total_metadata_and_reset_between_scopes(self):
        self.t.observe(ev('run.log','START: Metadataindeksering til innsyn'))
        self.t.observe(ev('run.progress','Indekserer arkivstruktur: 10 objekter',0))
        self.clock.advance(4)
        self.t.observe(ev('run.progress','Indekserer arkivstruktur: 20 objekter',0))
        self.assertIsNone(self.snap().operation_percent)
        self.assertIn('20 objekter',self.snap().count_summary)
        self.assertNotIn('filer/s',self.snap().count_summary)
        self.t.observe(ev('run.progress','offentligJournal.xml: 500 metadatafelt',0))
        self.assertEqual(self.t.measure.advances,0)
        self.t.observe(ev('run.progress','Metadataindekser klargjort',1))
        self.assertEqual(self.snap().operation_percent,100)

    def test_final_count_is_not_job_completion(self):
        self.count(10,10)
        self.assertIn('avsluttende kontroll',self.snap().count_summary)
        self.assertTrue(self.t.active)
        self.t.observe(ev('run.log','OK: Dokumentfulltekstindeksering'))
        self.assertNotIn('avsluttende kontroll',self.snap().count_summary)
        self.t.observe(ev('run.finished'))
        self.assertIsNone(self.snap())

    def test_state_ui_ticks_and_other_jobs_do_not_change_clock(self):
        self.count(20); self.clock.advance(30)
        self.t.observe(ev('run.state','Lagret',.8))
        self.t.observe(ev('run.progress','Dokumentindeks: 5 / 10 behandlet; 5 med tekst',.5,'JOB-002'))
        self.assertEqual(self.snap().since_progress,'00:00:30')
        self.assertEqual(self.snap().since_signal,'00:00:30')
        self.assertIn('20 /',self.snap().count_summary)
        self.t.observe(ev('run.started',job_id='JOB-002'))
        s=self.t.snapshot('JOB-002')
        self.assertEqual(s.since_progress,'--:--:--')
        self.assertFalse(s.count_summary)

    def test_scope_change_resets_rate_not_total_job_progress(self):
        self.count(10,100);self.clock.advance(4);self.count(20,100)
        self.clock.advance(4);self.count(30,100)
        self.assertIsNotNone(self.t.measure.estimate(self.clock())[0])
        self.count(30,200)
        self.assertIsNone(self.t.measure.estimate(self.clock())[0])
        self.assertEqual(self.snap().operation_percent,15)

    def test_safe_milestone_display_does_not_invent_progress(self):
        self.count(10);self.clock.advance(9)
        self.t.observe(ev('run.log', MILESTONE_PREFIX+Count('document',10,2500000,10).message))
        self.assertEqual(self.snap().since_progress,'00:00:09')
        self.assertIn('10 / 2 500 000',self.snap().last_message)


class ReporterTests(unittest.TestCase):
    def setUp(self):
        self.clock=Clock();self.live=[];self.logs=[];self.structured=[]
        self.r=DocumentProgressReporter(lambda f,m:self.live.append((f,m)),self.logs.append,
                                        structured=self.structured.append,clock=self.clock)

    def test_high_frequency_callbacks_are_coalesced(self):
        self.r.report(status(0))
        for i in range(1,10000): self.r.report(status(i))
        self.assertEqual(len(self.live),1)
        self.assertEqual(len(self.logs),1)
        self.r.report(status(10000))
        self.assertEqual(len(self.live),2)
        self.assertIn('10 000 / 2 500 000',self.logs[-1])
        self.assertNotIn('sensitive-filename', '\n'.join(self.logs))

    def test_time_based_live_updates_separate_from_log(self):
        self.r.report(status(0));self.clock.advance(.25);self.r.report(status(2))
        self.assertEqual((len(self.live),len(self.logs)),(2,1))
        self.clock.advance(60);self.r.report(status(2))
        self.assertEqual(len(self.logs),2) # count advanced since last durable milestone
        self.clock.advance(60);self.r.report(status(2))
        self.assertEqual(len(self.logs),2)

    def test_partial_final_and_resume_are_reported(self):
        self.r.report(status(1000000));self.r.finish(status(1000005,state='paused'))
        self.assertIn('1 000 005',self.live[-1][1])
        self.assertEqual(self.structured[-1]['state'],'paused')
        self.assertEqual(len(self.logs),2)

    def test_structured_session_estimate_does_not_mutate_checkpoint(self):
        self.r.report(status(2000000));self.clock.advance(5);self.r.report(status(2000005))
        self.clock.advance(5);s=status(2000010);self.r.report(s)
        self.assertNotIn('live_eta',s)
        self.assertEqual(self.structured[-1]['live_rate'],1.0)
        self.assertEqual(self.structured[-1]['done'],s['done'])

    def test_reused_and_empty_final_result_have_no_fake_file_processing(self):
        self.r.preparing();self.r.finish(status(0,total=0,state='finished'))
        self.assertEqual(self.live[-1][0],1.0)
        self.assertEqual(self.structured[-1]['state'],'finished')
        self.assertEqual(self.structured[-1]['done'],0)
        self.assertEqual(len(self.logs),1)

    def test_unknown_preparation_is_not_logged_as_completed_files(self):
        self.r.report(status(None,indexed=None))
        self.assertEqual(self.live[-1],(0.0,PREPARING))
        self.assertFalse(self.logs)
        self.assertIsNone(self.structured[-1]['done'])

    def test_actual_workflow_producer_uses_shared_reporter(self):
        source=(ROOT/'noark5_workflow/operations/insight_indices_v027_a54.py').read_text(encoding='utf-8')
        self.assertIn('progress=reporter.report',source)
        self.assertIn('reporter.finish(s)',source)
        self.assertIn('structured=self.document_progress',source)


class NativeCardTests(unittest.TestCase):
    @unittest.skipUnless(find_spec('PySide6') is not None,'Native PySide6 not installed')
    def test_new_clock_and_counts_in_native_card(self):
        program = r'''
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout
from gui_qt.run_status_card_v027_a25 import create_status_card
from app.run_status_v027_a23 import LiveSnapshot
app=QApplication([])
w=QWidget(); layout=QVBoxLayout(w); c=create_status_card(w,'A64Test'); layout.addWidget(c)
s=LiveSnapshot('JOB-001','run',95,18,19,'A280',1,'10:00:00','00:03:20','00:00:00','Dokumentindeks',19,False,'00:02:00','10 000 / 2 500 000 behandlet')
c.render_snapshot(s); w.resize(850,300); w.show(); app.processEvents()
assert c.tiles[2].value.text()=='< 1 s'
assert '00:02:00' in c.measurement.text()
assert '2 500 000' in c.measurement.text()
for n in (1,2,3): c._arrange(n)
assert c.grid.getItemPosition(c.grid.indexOf(c.tiles[2]))==(0,2,1,1)
c.render_snapshot(None); assert c.isHidden()
w.close()
'''
        result=subprocess.run([sys.executable,'-c',program],cwd=ROOT,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+'\n'+result.stderr)


if __name__ == '__main__':
    unittest.main()
