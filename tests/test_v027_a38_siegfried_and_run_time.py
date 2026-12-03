"""Regression for preserved Siegfried stages and local run time presentation."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import unittest

from app.subjob_history_v018_a9 import format_run_timestamp, run_history_lines
from gui_qt.run_time_display_v027_a38 import extend_run_time_display, run_label
from noark5_workflow.operations import canonical_siegfried_selector_v027_a30 as selector


class PublishedSiegfriedTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.identity = {'job_id': 'JOB-001', 'job_uid': 'uid-1'}
        self.source = 'G:/archive/content'
        self.rid = '20261125T155452Z-aaaaaaaaaa'
        self.put('job.json', {'job': {'source_extraction': self.source}})

    def put(self, rel, doc):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc), encoding='utf-8')
        return path

    def run_files(self, name, rid=None, *, uid=None, scope='DOKUMENT', when='2026-11-25T15:54:52+00:00', count=13):
        rid = rid or name
        folder = 'external_evidence/siegfried/' + name + '/'
        m = self.put(folder + 'manifest.json', {'file_type': 'dwm-siegfried-run',
            **self.identity, 'job_uid': uid or self.identity['job_uid'],
            'source_root': self.source, 'run_id': rid, 'created_at': when,
            'source_scope': scope, 'files_total': count})
        s = self.put(folder + 'pronom_statistics.json', {'run_id': rid,
            'source_scope': scope, 'files_total': count})
        return m, s

    def choose(self):
        return selector.select_external_sources(self.root, self.identity)

    def test_completed_copy_and_preserved_partial_are_one_published_run(self):
        original = self.run_files('.partial-' + self.rid, self.rid)
        public = self.run_files(self.rid)
        self.put('external_evidence/siegfried/' + self.rid + '/.dwm-siegfried-publishing.json',
                 {'run_id': self.rid, 'state': 'complete', 'preserved_partial': '.partial-' + self.rid})
        before = {p: p.read_bytes() for p in (*original, *public)}
        selected = self.choose()['siegfried_pronom']
        self.assertEqual(selected['manifest'], public[0].relative_to(self.root).as_posix())
        self.assertEqual(selected['file'], public[1].relative_to(self.root).as_posix())
        self.assertEqual(selected['manifest_sha256'], sha256(before[public[0]]).hexdigest())
        self.assertEqual(selected['sha256'], sha256(before[public[1]]).hexdigest())
        self.assertEqual({p: p.read_bytes() for p in before}, before)

    def test_only_preserved_stage_is_not_a_published_run(self):
        paths = self.run_files('.partial-' + self.rid, self.rid)
        self.assertEqual(self.choose(), {})
        self.assertTrue(all(p.is_file() for p in paths))

    def test_invalid_stage_not_read_or_validated(self):
        m, _ = self.run_files('.partial-' + self.rid, self.rid, uid='wrong-job')
        m.write_text('not a valid json document', encoding='utf-8')
        self.run_files(self.rid)
        self.assertIn('/' + self.rid + '/', self.choose()['siegfried_pronom']['manifest'])

    def test_hidden_stage_does_not_count_toward_candidate_limit(self):
        for i in range(85):
            self.run_files('.partial-' + str(i), 'unfinished-' + str(i))
        self.run_files(self.rid)
        self.assertIn('/' + self.rid + '/', self.choose()['siegfried_pronom']['file'])

    def test_hidden_nonstage_directory_not_a_publication(self):
        self.run_files('.backup', self.rid)
        self.assertEqual(self.choose(), {})

    def test_real_directory_id_conflict_remains_blocking_and_diagnostic(self):
        self.run_files('renamed-public-run', self.rid)
        with self.assertRaisesRegex(selector.base.EvidenceError, 'konsistent run_id') as error:
            self.choose()
        self.assertIn('renamed-public-run/manifest.json', str(error.exception))
        self.assertIn(self.rid, str(error.exception))

    def test_public_stat_id_conflict_remains_blocking(self):
        m, s = self.run_files(self.rid)
        data = json.loads(s.read_text(encoding='utf-8'))
        data['run_id'] = 'foreign-run'
        s.write_text(json.dumps(data), encoding='utf-8')
        with self.assertRaises(selector.base.EvidenceError):
            self.choose()

    def test_public_foreign_uid_remains_blocking(self):
        self.run_files(self.rid, uid='other-job')
        with self.assertRaisesRegex(selector.base.EvidenceError, 'varig jobb-ID'):
            self.choose()

    def test_public_broad_scope_is_not_reused(self):
        self.run_files(self.rid, scope='Hele uttrekksmappen')
        self.assertEqual(self.choose(), {})

    def test_legacy_missing_ids_remain_accepted(self):
        for p in self.run_files('legacy-run', scope=''):
            doc = json.loads(p.read_text(encoding='utf-8'))
            doc.pop('run_id')
            doc.pop('source_scope')
            p.write_text(json.dumps(doc), encoding='utf-8')
        self.assertIn('/legacy-run/', self.choose()['siegfried_pronom']['manifest'])

    def test_two_published_runs_are_not_merged(self):
        self.run_files(self.rid, count=13)
        latest = '20261126T155452Z-bbbbbbbbbb'
        m, s = self.run_files(latest, count=21, when='2026-11-26T15:54:52+00:00')
        result = self.choose()['siegfried_pronom']
        self.assertEqual(result['manifest'], m.relative_to(self.root).as_posix())
        self.assertEqual(result['sha256'], sha256(s.read_bytes()).hexdigest())


class TimeDisplayTests(unittest.TestCase):
    def test_utc_to_winter_local(self):
        self.assertEqual(format_run_timestamp('2026-12-03T09:49:01+00:00', zone=timezone(timedelta(hours=1))),
                         '2026-12-03 10:49:01')

    def test_utc_z_to_summer_local(self):
        self.assertEqual(format_run_timestamp('2026-07-03T09:49:01Z', zone=timezone(timedelta(hours=2))),
                         '2026-07-03 11:49:01')

    def test_already_local_offset_not_added_twice(self):
        self.assertEqual(format_run_timestamp('2026-12-03T10:49:01+01:00', zone=timezone(timedelta(hours=1))),
                         '2026-12-03 10:49:01')

    def test_local_date_rollover(self):
        self.assertEqual(format_run_timestamp('2026-12-02T23:59:59Z', zone=timezone(timedelta(hours=1))),
                         '2026-12-03 00:59:59')

    def test_unknown_offset_not_guessed(self):
        self.assertEqual(format_run_timestamp('2026-12-03T09:49:01'),
                         '2026-12-03 09:49:01 (tidssone ukjent)')
        self.assertEqual(format_run_timestamp(''), 'Ukjent tid')
        self.assertIn('tidssone ukjent', format_run_timestamp('broken'))

    def test_oslo_zone_both_seasons(self):
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
        try:
            zone = ZoneInfo('Europe/Oslo')
        except ZoneInfoNotFoundError:
            self.skipTest('IANA tzdata not installed; OS-local production path is independent')
        self.assertEqual(format_run_timestamp('2026-12-03T09:49:01Z', zone=zone), '2026-12-03 10:49:01')
        self.assertEqual(format_run_timestamp('2026-07-03T09:49:01Z', zone=zone), '2026-07-03 11:49:01')

    def test_both_labels_use_actual_stored_time_and_preserve_run_id(self):
        run = SimpleNamespace(run_id='20261203T094900Z-aabbccdd',
            started_at='2026-12-03T09:49:01+00:00', status='failed', run_kind='subjob',
            operation_id='build_noark5_canonical_evidence', operation_name='A210')
        stored = vars(run).copy()
        expected = datetime.fromisoformat(run.started_at).astimezone().strftime('%Y-%m-%d %H:%M:%S')
        self.assertTrue(run_label(run).startswith(expected + '  '))
        self.assertTrue(run_history_lines([run])[0].startswith(expected + '  '))
        self.assertIn('Deljobb: A210', run_label(run))
        self.assertEqual(vars(run), stored)

    def test_startup_double_is_not_replaced(self):
        class Headless:
            pass
        self.assertIs(extend_run_time_display(Headless), Headless)


class Combo:
    def __init__(self):
        self.entries = []
        self.index = -1
        self.blocked = False
    def blockSignals(self, value): self.blocked = value
    def clear(self): self.entries, self.index = [], -1
    def addItem(self, label, key): self.entries.append((label, key))
    def currentData(self): return self.entries[self.index][1] if self.index >= 0 else None
    def findData(self, key): return next((i for i, (_, k) in enumerate(self.entries) if key == k), -1)
    def setCurrentIndex(self, i): self.index = i
    def setToolTip(self, text): self.tip = text


class LogView:
    def __init__(self):
        self._active_id = 'JOB-001'
        self._job_log_selected_job = None
        self._job_log_last_options = ()
        self._a8_live_job = None
        self.job_run_combo = Combo()
        self.job_log_text = SimpleNamespace(setPlainText=lambda s: setattr(self, 'message', s))
        self._detached_log_window = None
        self.runs = []
        self.legacy = ''
        self.selected = []
        self.synced = []
        self.api = SimpleNamespace(
            workspace=lambda: SimpleNamespace(job_list_path='demo.n5jobs', jobs=[
                SimpleNamespace(job_id='JOB-001', effective_work_operations='C:/work')]),
            run_log_history=lambda jid: tuple(self.runs), saved_job_log=lambda jid: self.legacy)
    def _a8_refresh_job_log(self, *, force=False): raise AssertionError('Old labels must not be constructed')
    def _a8_show_selected_run(self): self.selected.append(self.job_run_combo.currentData())
    def _a9_sync_detached_log_choices(self): self.synced = list(self.job_run_combo.entries)


def example_run(key, status='finished'):
    return SimpleNamespace(run_id=key, started_at='2026-12-03T09:49:01+00:00', status=status)


class LogSelectionTests(unittest.TestCase):
    def setUp(self):
        self.cls = extend_run_time_display(LogView)
        self.view = self.cls()

    def test_log_dropdown_and_detached_mirror_are_local(self):
        v = self.view
        v.runs = [example_run('a')]
        v._a8_refresh_job_log()
        self.assertEqual(v.synced, [(run_label(v.runs[0]), 'a')])
        self.assertEqual(v.selected, ['a'])
        self.assertFalse(v.job_run_combo.blocked)
        self.assertIs(extend_run_time_display(self.cls), self.cls)

    def test_preserve_historical_selection_and_cached_rows(self):
        v = self.view
        v.runs = [example_run('a'), example_run('b')]
        v._a8_refresh_job_log()
        v.job_run_combo.setCurrentIndex(1)
        v._a8_refresh_job_log(force=True)
        self.assertEqual(v.selected[-1], 'b')
        v.runs.insert(0, example_run('c'))
        v._a8_refresh_job_log()
        self.assertEqual(v.selected[-1], 'b')

    def test_live_run_follows_newest_id(self):
        v = self.view
        v.runs = [example_run('a')]
        v._a8_refresh_job_log()
        v._a8_live_job = v._active_id
        v.runs.insert(0, example_run('live', status='running'))
        v._a8_refresh_job_log()
        self.assertEqual(v.selected[-1], 'live')

    def test_no_job_clears_choices(self):
        v = self.view
        v.runs = [example_run('a')]
        v._a8_refresh_job_log()
        v._active_id = ''
        v._a8_refresh_job_log()
        self.assertEqual(v.synced, [])
        self.assertEqual(v._job_log_last_options, ())
        self.assertFalse(v.job_run_combo.blocked)

    def test_legacy_only_log_still_selectable(self):
        v = self.view
        v.legacy = 'saved log'
        v._a8_refresh_job_log()
        self.assertEqual(v.selected[-1], '__legacy__')


if __name__ == '__main__':
    unittest.main()
