"""A25: visual message-age status must never masquerade as process health."""
from __future__ import annotations

from datetime import datetime, timezone
from importlib.util import find_spec
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as NS
import unittest

from app.run_status_v027_a23 import RunTelemetry
from gui_qt.run_status_card_v027_a25 import (
    CLOCK_HELP, START, ELAPSED, UNKNOWN, RECENT, NORMAL, QUIET, LONG, FAILED,
    clock_seconds, signal_tone, column_count,
)
from gui_qt.run_status_v027_a23 import LiveStatusPanels, _render_status

ROOT = Path(__file__).resolve().parents[1]


def ev(kind, message='', progress=None, job_id='JOB-001'):
    return NS(kind=kind, message=message, progress=progress, job_id=job_id)


class ClockCardTests(unittest.TestCase):
    def test_message_age_exact_boundaries(self):
        for age, tone in (('00:00:00', RECENT), ('00:00:59', RECENT),
                          ('00:01:00', NORMAL), ('00:04:59', NORMAL),
                          ('00:05:00', QUIET), ('00:29:59', QUIET),
                          ('00:30:00', LONG), ('99:00:00', LONG),
                          ('1234:56:59', LONG)):
            with self.subTest(age=age):
                self.assertEqual(signal_tone(age), tone)
                self.assertNotEqual(tone, FAILED)

    def test_unknown_or_invalid_clock_not_green(self):
        for age in ('--:--:--', '', None, '-1:00:00', '00:60:00', '00:00:60'):
            self.assertIsNone(clock_seconds(age))
            self.assertEqual(signal_tone(age), UNKNOWN)
        self.assertEqual(clock_seconds('123:59:59'), 123*3600 + 3599)

    def test_error_override_only_on_explicit_signal(self):
        for age in ('--:--:--', '00:00:00', '99:00:00'):
            self.assertEqual(signal_tone(age, failed=True), FAILED)
            self.assertNotEqual(signal_tone(age), FAILED)
        self.assertIn('betyr ikke', CLOCK_HELP)

    def test_palette_contrast_on_both_application_themes(self):
        def luminance(hexcolor):
            rgb = [int(hexcolor[i:i+2], 16) / 255 for i in (1, 3, 5)]
            linear = [c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in rgb]
            return sum(c*w for c,w in zip(linear, (.2126,.7152,.0722)))
        for tone in (START, ELAPSED, UNKNOWN, RECENT, NORMAL, QUIET, LONG, FAILED):
            with self.subTest(tone=tone.key):
                fg, bg = sorted((luminance(tone.foreground), luminance(tone.background)))
                self.assertGreaterEqual((bg+.05)/(fg+.05), 4.5)
        self.assertEqual(len({tone.background for tone in (UNKNOWN,RECENT,NORMAL,QUIET,LONG,FAILED)}), 6)

    def test_responsive_layout(self):
        self.assertEqual([column_count(w) for w in (320, 359, 360, 559, 560, 2000)],
                         [1, 1, 2, 2, 3, 3])

    def test_version_and_no_extra_timer(self):
        from version import VERSION
        import tomllib
        self.assertEqual(tomllib.loads((ROOT/'pyproject.toml').read_text(encoding='utf-8'))['project']['version'],
                         VERSION.replace('-a','a'))
        for name in ('run_status_card_v027_a25.py','run_status_v027_a23.py'):
            self.assertNotIn('QTimer(', (ROOT/'gui_qt'/name).read_text(encoding='utf-8'))


class LiveClockTests(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.state = RunTelemetry(monotonic=lambda: self.now,
                                  wall_clock=lambda: datetime(2026,11,30,13,0,22,tzinfo=timezone.utc))
        self.details = NS(job=NS(job_id='JOB-001', status='Fullført med avvik', progress=1.0,
                                 current_operation=14, operation_count=14),
                          operations=[NS(position=5, operation_id='arkade5_noark5_test',
                                         name='Arkade 5 – Noark 5-test', completed=False,
                                         failure_message='Historic access denied')])
        self.state.observe(ev('subjob.started', 'Deljobb 5: Arkade 5 – Noark 5-test'))
        self.state.observe(ev('subjob.progress', 'Arkade starter', .05))

    def snap(self):
        return self.state.snapshot('JOB-001', self.details)

    def tone(self):
        s = self.snap()
        return signal_tone(s.since_signal, failed=s.operation_failed)

    def test_parent_historical_error_does_not_colour_repair_red(self):
        s = self.snap()
        self.assertIn('Separat deljobb', s.overall_title)
        self.assertEqual((s.overall_percent,s.operation_percent),(100,5))
        self.assertFalse(s.operation_failed)
        self.assertEqual(self.tone(), RECENT)

    def test_long_silence_no_artificial_progress_or_failure(self):
        self.now += 1810
        self.state.observe(ev('subjob.state', 'State persisted'))
        self.state.observe(ev('subjob.progress', '', .05))
        s = self.snap()
        self.assertEqual((s.operation_elapsed,s.since_signal),('00:30:10','00:30:10'))
        self.assertEqual(s.operation_percent,5)
        self.assertEqual(self.tone(), LONG)
        self.assertFalse(s.operation_failed)

    def test_real_message_resets_colour_not_elapsed(self):
        self.now += 1810
        self.state.observe(ev('subjob.log', '[Arkade 5/stdout] actual message'))
        s = self.snap()
        self.assertEqual(s.since_signal,'00:00:00')
        self.assertEqual(s.operation_elapsed,'00:30:10')
        self.assertEqual(self.tone(), RECENT)

    def test_failure_explicit_then_next_operation_resets(self):
        self.state.observe(ev('subjob.log','[Arkade 5/stdout] FEIL: tool diagnostic'))
        self.assertEqual(self.tone(), RECENT)
        self.state.observe(ev('subjob.log','FEIL SELEKTIV: Arkade 5 – Noark 5-test'))
        self.assertTrue(self.snap().operation_failed)
        self.assertEqual(self.tone(), FAILED)
        self.state.observe(ev('subjob.finished','FEIL'))
        self.assertIsNone(self.snap())
        self.state.observe(ev('subjob.started','Deljobb 5: Arkade 5 – Noark 5-test'))
        self.assertEqual(self.tone(), RECENT)

    def test_normal_workflow_failure_then_next_start(self):
        self.state.observe(ev('run.started'))
        self.state.observe(ev('run.log','START: Arkade 5 – Noark 5-test'))
        self.state.observe(ev('run.log','FEIL: Arkade 5 – Noark 5-test'))
        self.assertEqual(self.tone(), FAILED)
        self.state.observe(ev('run.log','START: Siegfried – PRONOM'))
        self.assertEqual(self.tone(), RECENT)

    def test_log_cards_explicitly_separate_live_and_historical(self):
        calls=[]
        card=NS(render_snapshot=lambda snap,**kw:calls.append((snap,kw)))
        snap=self.snap()
        options=[('old','finished'),('current','running')]
        LiveStatusPanels._render_log(card,snap,'old',options)
        self.assertIn('ikke status for valgt logg',calls[-1][1]['heading'])
        self.assertIs(calls[-1][0],snap)
        LiveStatusPanels._render_log(card,snap,'current',options)
        self.assertNotIn('ikke status for valgt logg',calls[-1][1]['heading'])
        LiveStatusPanels._render_log(card,None,'old',options)
        self.assertIsNone(calls[-1][0])

    def test_renderer_forwards_snapshot_without_inventing_values(self):
        values=[]
        card=NS(render_snapshot=lambda snap,**kw:values.append((snap,kw)))
        s=self.snap()
        _render_status(card,s,heading='A150',plain_text=s.timing_text)
        _render_status(card,None)
        self.assertIs(values[0][0],s)
        self.assertEqual(values[0][1]['heading'],'A150')
        self.assertIsNone(values[1][0])


class NativeQtCardTests(unittest.TestCase):
    @unittest.skipUnless(find_spec('PySide6') is not None, 'Native PySide6 not installed')
    def test_native_cards_all_views_and_resizing(self):
        # Isolate QApplication and offscreen platform from other GUI tests.
        program = r'''
from types import SimpleNamespace as NS
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar, QComboBox
from gui_qt.run_status_v027_a23 import LiveStatusPanels
from gui_qt.run_status_card_v027_a25 import QUIET, RECENT, FAILED
from app.run_status_v027_a23 import LiveSnapshot
app = QApplication([])
roots=[]
def mount(*classes):
    root=QWidget(); roots.append(root)
    layout=QVBoxLayout(root)
    widgets=[cls(root) for cls in classes]
    for w in widgets: layout.addWidget(w)
    root.resize(800,400)
    return widgets
w=NS(_active_id='JOB-001', _basic_job_id='JOB-001', _basic_timer=object(),
     _job_log_last_options=(('old','finished'),('new','running')),
     _detached_log_window=None, _detached_run_window=None,
     api=NS(job_details=lambda _:None))
w.progress_label,=mount(QLabel)
w.job_log_text,w.job_run_combo=mount(QLabel,QComboBox)
w.job_run_combo.addItem('Current','new')
w.run_summary,w.run_progress_bar=mount(QLabel,QProgressBar)
basic=QWidget(); roots.append(basic); layout=QVBoxLayout(basic)
w.basic_pinned_panel=basic
w.basic_pinned_operation=QLabel(basic); layout.addWidget(w.basic_pinned_operation)
row=QHBoxLayout(); layout.addLayout(row)
old_caption=QLabel('Old caption',basic); row.addWidget(old_caption)
w.basic_pinned_elapsed=QLabel(basic); row.addWidget(w.basic_pinned_elapsed)
w.basic_pinned_message=QLabel(basic); layout.addWidget(w.basic_pinned_message)
for name in ('basic_pinned_status','basic_active_operation','basic_activity'):
    setattr(w,name,QLabel(basic))
for name in ('basic_progress','basic_pinned_progress','basic_operation_progress','basic_pinned_operation_progress'):
    setattr(w,name,QProgressBar(basic))
p=LiveStatusPanels(w)
assert p.basic_card is not None
assert old_caption.isHidden() and w.basic_pinned_elapsed.isHidden() and w.basic_pinned_message.isHidden()
v=NS(); v.summary,v.progress=mount(QLabel,QProgressBar); w._detached_run_window=v
p.attach_run_view(v)
log=NS(); log.log_text,log.run_combo=mount(QLabel,QComboBox); log.run_combo.addItem('Old','old'); w._detached_log_window=log
s=LiveSnapshot('JOB-001','subjob',100,14,14,'Active [A150]',5,'13:00:22','00:06:00','00:05:59','actual',5)
# Mirror the RunTelemetry contract, including the identity of the live job.
p.telemetry=NS(job_id=s.job_id, live_for=lambda job:job==s.job_id,
               snapshot=lambda job,details=None:s if job==s.job_id else None, active=True)
p.refresh()
cards=[p.overview,p.log,p.run.timing,v._a23_run_panel.timing,log._a23_log_status,p.basic_card]
for root in roots: root.show()
app.processEvents()
for card in cards:
    assert not card.isHidden()
    assert card.tiles[0].value.text()=='13:00:22'
    assert card.tiles[1].value.text()=='00:06:00'
    assert card.tiles[2].value.text()=='00:05:59'
    assert QUIET.background in card.tiles[2].styleSheet()
assert 'ikke status for valgt logg' in log._a23_log_status.heading.text()
assert p.run.overall.value()==100 and p.run.operation_bar.value()==5
assert w.basic_pinned_operation_progress.value()==5
# Exercise the actual grid's span/positions, not just the width classifier.
card=p.overview
card._arrange(2)
assert card.grid.getItemPosition(card.grid.indexOf(card.tiles[2]))==(1,0,1,2)
card._arrange(1)
assert card.grid.getItemPosition(card.grid.indexOf(card.tiles[2]))==(2,0,1,1)
card._arrange(3)
assert card.grid.getItemPosition(card.grid.indexOf(card.tiles[2]))==(0,2,1,1)
p.telemetry=NS(job_id=s.job_id, live_for=lambda _:False,snapshot=lambda *a:None,active=False)
p.refresh()
for card in cards: assert card.isHidden()
for root in roots: root.close()
'''
        result = subprocess.run([sys.executable,'-c',program],cwd=ROOT,
                                env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},
                                capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+'\n'+result.stderr)


if __name__ == '__main__':
    unittest.main()
