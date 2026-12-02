"""Exact-scope status, independent counts and no automatic approval."""
from __future__ import annotations

import ast
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch

from app.analysis_annotations_v027_a4 import make_target
from app.analysis_workspace_v027_a2 import load_analysis
from app.collection_annotations_v027_a31 import MetadataPopulation
from noark5_workflow.analysis.depot_annotations import record_depot_annotation
from noark5_workflow.core.identity import UserIdentity
from noark5_workflow.reporting import professional_report_v027_a32 as report
from noark5_workflow.reporting import professional_status_v027_a33 as status

ROOT = Path(__file__).resolve().parents[1]


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def scope(model, key):
    return next(row for row in model['scopes'] if row['scope_id'] == key)


class StatusTests(unittest.TestCase):
    """Real SQLite and A31/A32 sidecar validation; isolated A12/checklist API boundary."""
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name).resolve() / 'Work'
        self.work.mkdir()
        self.uid = 'status-job-uid'
        self.user = UserIdentity('u', 'tester', 'Reviewer', '')
        self.rel = 'noark5_reports/depot_validation/JOB-001__run/depot_validation_report.json'
        self.depot = self.work / self.rel
        self.find_rel = self.rel.rsplit('/', 1)[0] + '/delivery-funn.jsonl'
        self.findings = self.work / self.find_rel
        self.db = self.work / 'fixture-index.sqlite'
        self.events = {}
        self.checklist = []
        self.checklist_version = 'initial'
        self.model = {'report_type': 'noark5_depot_validation', 'run_id': 'run',
                      'technical_validation': {'status': 'technical_with_deviations'},
                      'archive_parts': [{'archive_part': {'system_id': 'A', 'title': 'Same title'}, 'status': 'Avsluttet'},
                                        {'archive_part': {'system_id': 'B', 'title': 'Same title'}, 'status': 'Aktiv'}],
                      'delivery_validation': {'version': '5.0', 'finding_count': 15,
                         'rules': [{'metadata_id': 'M053', 'delivery_deviations': 15}]}}
        self.snapshot = {'work_identity': {'job_uid': self.uid, 'job_id': 'JOB-001', 'job_name': 'Fixture'},
                         'archive_parts': [{'system_id': 'A'}, {'system_id': 'B'}]}
        self.rows = []
        for n in range(15):
            self.rows.append({'source': 'DWM avleveringskontroll', 'test_id': 'DWM-AVLEVERING-M053',
                 'severity': 'ERROR', 'message': f'Avvik {n}', 'context': 'Kontekst', 'file': 'arkivstruktur.xml',
                 'lines': [n + 1], 'source_ref': self.find_rel, 'metadata_id': 'M053',
                 'finding_uid': f'{n+1:064x}', 'value': 'J' if n < 10 else 'U',
                 'archive_part_id': 'A' if n < 8 else 'B' if n < 13 else '' if n == 13 else 'foreign',
                 'object_id': f'reg-{n}', 'xpath': '/example'})
        self.rows += [dict(source='Arkade 5', test_id='N5.example', severity='WARNING', message='Eksternt funn',
                          context='', file='', source_ref='arkade.json', lines=[]),
                      dict(source='DWM XPath', test_id='x1', severity='REVIEW', message='Uttrekksfunn',
                          context='', file='', source_ref=self.rel, lines=[])]
        dump(self.work / 'job.json', {'file_type': 'dwm-work-job', 'job_uid': self.uid,
                                      'job': {'job_id': 'JOB-001'}})
        self.write_fixture()
        patches = [(report.complete, '_check_binding', self.binding),
                   (report.complete, 'load_review_events', lambda *a: dict(self.events)),
                   (report, '_checklist_rows', lambda *a: [r for r in self.checklist if r['fixed_recipients']]),
                   (status, '_checklist_snapshot', self.checklist_state)]
        for module, name, handler in patches:
            p = patch.object(module, name, side_effect=handler)
            p.start()
            self.addCleanup(p.stop)

    def write_fixture(self):
        dump(self.depot, self.model)
        dump(self.depot.with_name('artifact_manifest.json'), {'job_uid': self.uid, 'job_id': 'JOB-001'})
        self.findings.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in self.rows
                                  if r['source'] == 'DWM avleveringskontroll'), encoding='utf-8')
        self.db.unlink(missing_ok=True)
        with closing(sqlite3.connect(self.db)) as conn:
            conn.execute('CREATE TABLE findings(ordinal INTEGER PRIMARY KEY, finding_key TEXT UNIQUE, payload TEXT)')
            for i, r in enumerate(self.rows):
                key = report.complete.finding_key(r)
                r['finding_key'] = key
                conn.execute('INSERT INTO findings VALUES(?,?,?)', (i, key, json.dumps(r)))
            conn.commit()
        self.index = {'job_uid': self.uid, 'depot_report_relative': self.rel,
                      'depot_sha256': digest(self.depot), 'index_sha256': digest(self.db),
                      'finding_count': len(self.rows), 'severity_counts': dict(Counter(r['severity'] for r in self.rows)),
                      'source_counts': dict(Counter(r['source'] for r in self.rows)),
                      'source_files': [{'path': self.find_rel, 'sha256': digest(self.findings)}]}

    def binding(self, work, snapshot, index):
        if (Path(work) != self.work or snapshot['work_identity']['job_uid'] != self.uid
                or index['job_uid'] != self.uid or digest(self.depot) != index['depot_sha256']
                or digest(self.db) != index['index_sha256']):
            raise ValueError('wrong binding')
        for entry in index.get('source_files', ()):
            if digest(self.work / entry['path']) != entry['sha256']:
                raise ValueError('source changed')
        return self.work, self.db

    def checklist_state(self, *args):
        return list(self.checklist), self.checklist_version, 0, 49

    def build(self, **kwargs):
        return status.build_status(self.work, self.snapshot, self.index, **kwargs)

    def note(self, text='Merknad', **kwargs):
        return record_depot_annotation(self.depot, annotation_type=kwargs.pop('annotation_type', 'note'),
                                       text=text, user=self.user, view_id=kwargs.pop('view_id', 'analysis'), **kwargs)

    def metadata(self, mode='all', scope_id='extract', **kwargs):
        analysis = load_analysis(self.work, 'JOB-001', 'Fixture', self.uid)
        desc = MetadataPopulation(analysis, 'M053', scope_id).select(mode, **kwargs)
        target = make_target('collection', scope_id, 'Metadata og verdier', 'metadata:M053',
                             desc['selection'].get('value', ''), desc['collection_id'])
        return self.note('Felles merknad', target_type='analysis_collection', target_id=target.id,
                         target_label='M053 Journalstatus',
                         collection={**desc, 'review': 'note', 'dakm_sources': [],
                                     'source_file_sha256': digest(self.findings)})

    def review(self, row, code='context_documented', ks=True, depot=True):
        self.events[row['finding_key']] = {'status': code, 'include_in_ks': ks, 'include_in_depot': depot,
                    'finding_key': row['finding_key'], 'comment': 'Direkte', 'created_utc': '2026-12-02T10:00:00Z'}

    def decisions(self):
        whole = dict(assessment_id='whole', status='accepted', reason='Samlet beslutning',
                     user=self.user.as_dict(), assessed_at='2026-12-02T10:00:00+00:00')
        part = dict(assessment_id='part', status='requires_clarification', reason='Bare A',
                     user=self.user.as_dict(), assessed_at='2026-12-02T11:00:00+00:00')
        dump(self.depot.with_name('depot_assessment.json'), {'report': {'sha256': digest(self.depot)},
             'current': whole, 'history': [whole]})
        dump(self.depot.with_name('depot_assessment_parts.json'), {'format_version': 1,
             'report': {'filename': self.depot.name, 'sha256': digest(self.depot), 'job_uid': self.uid, 'run_id': 'run'},
             'parts': {'A': {'system_id': 'A', 'title': 'Same title', 'current': part, 'history': [part]}}})

    def test_exact_partition_and_same_title_never_merges_parts(self):
        model = self.build()
        self.assertEqual(scope(model, 'extract')['finding_count'], 17)
        self.assertEqual(scope(model, 'part:A')['finding_count'], 8)
        self.assertEqual(scope(model, 'part:B')['finding_count'], 5)
        self.assertEqual(scope(model, 'unassigned')['finding_count'], 4)
        self.assertEqual(scope(model, 'extract')['severity_counts'], {'ERROR': 15, 'REVIEW': 1, 'WARNING': 1})
        self.assertFalse(model['automatic_approval'])

    def test_overlapping_collections_and_direct_reviews_count_unique_findings(self):
        self.metadata()
        self.metadata('value', value='J')
        self.metadata('selected', ids=(self.rows[0]['finding_uid'], self.rows[1]['finding_uid']))
        self.review(self.rows[0], 'requires_clarification', ks=False)
        self.review(self.rows[1], 'acceptable_deviation')
        self.review(self.rows[15])
        model = self.build()
        whole = scope(model, 'extract')
        self.assertEqual((whole['finding_count'], whole['direct_reviewed_count'], whole['collection_linked_count'],
                          whole['direct_and_collection_count'], whole['linked_or_reviewed_count'],
                          whole['without_known_link_count'], whole['professional_record_count']), (17, 3, 15, 2, 16, 1, 3))
        self.assertEqual(whole['clarification_count'], 1)
        self.assertEqual(whole['direct_in_ks'], 2)
        a, b = scope(model, 'part:A'), scope(model, 'part:B')
        self.assertEqual((a['collection_linked_count'], b['collection_linked_count']), (8, 5))
        self.assertEqual(a['professional_record_count'], 0)  # extract records linked, never copied
        self.assertEqual(a['linked_collection_record_count'], 3)
        self.assertEqual(len(status.records_for_scope(model, 'part:A')), 3)
        self.assertEqual(len(status.records_for_scope(model, 'part:B')), 2)

    def test_part_collection_is_not_inherited_by_another_part(self):
        self.metadata(scope_id='part:B')
        model = self.build()
        self.assertEqual(scope(model, 'extract')['collection_linked_count'], 5)
        self.assertEqual(scope(model, 'part:A')['collection_linked_count'], 0)
        self.assertEqual(scope(model, 'part:B')['professional_record_count'], 1)
        self.assertFalse(status.records_for_scope(model, 'part:A'))

    def test_legacy_puid_note_is_not_a_ks_finding_or_approval(self):
        self.note('13 DWG files', target_id='analysis-a6:' + json.dumps(['a'*64, 'fmt/1']),
                  target_type='format_note', target_label='AutoCAD')
        model = self.build()
        whole = scope(model, 'extract')
        self.assertEqual(whole['finding_count'], 17)
        self.assertEqual(whole['collection_linked_count'], 0)
        self.assertEqual(whole['professional_record_count'], 1)
        self.assertIsNone(model['records'][0]['member_count'])
        self.assertFalse(status.records_for_scope(model, 'part:A'))

    def test_untracked_collection_source_does_not_create_coverage(self):
        note = self.metadata()
        self.index['source_files'] = []
        model = self.build()
        self.assertEqual(scope(model, 'extract')['collection_linked_count'], 0)
        self.assertEqual(model['unlinked_metadata_collections'], ['annotation:' + note['annotation_id']])
        self.assertTrue(model['records'][0]['collection_ks_binding_missing'])

    def test_missing_and_duplicate_native_ids_are_unknown_not_zero(self):
        self.model['archive_parts'].append({'archive_part': {'system_id': 'A', 'title': 'Duplicate'}})
        self.model['archive_parts'].append({'archive_part': {'title': 'Missing'}})
        self.write_fixture()
        model = self.build()
        for n in (1, 3, 4):
            unresolved = scope(model, 'unresolved-part:' + str(n))
            self.assertIsNone(unresolved['finding_count'])
            self.assertIsNone(unresolved['direct_reviewed_count'])
            self.assertFalse(unresolved['identity_verified'])
        self.assertEqual(scope(model, 'part:B')['finding_count'], 5)
        self.assertEqual(scope(model, 'unassigned')['finding_count'], 12)

    def test_depot_decisions_and_part_decisions_never_inherit(self):
        self.decisions()
        model = self.build()
        self.assertEqual(scope(model, 'extract')['depot_assessment']['status_code'], 'accepted')
        self.assertEqual(scope(model, 'part:A')['depot_assessment']['status_code'], 'requires_clarification')
        self.assertIsNone(scope(model, 'part:B')['depot_assessment'])
        self.assertFalse(model['automatic_approval'])
        cat = report.load_catalog(self.work, self.snapshot, self.index)
        selected = report.Selection(cat.revision, depot=('part-assessment:part',))
        self.assertEqual([r['id'] for r in report.select_rows(cat, selected, 'depot')], ['part-assessment:part'])
        self.assertFalse(report.select_rows(cat, selected, 'ks'))

    def test_part_decision_without_unique_id_is_blocked_and_not_exportable(self):
        self.model['archive_parts'].append({'archive_part': {'system_id': 'A', 'title': 'Duplicate'}})
        self.write_fixture()
        self.decisions()
        model = self.build()
        self.assertEqual(scope(model, 'extract')['blocked_record_count'], 1)
        self.assertIsNone(scope(model, 'unresolved-part:1')['depot_assessment'])
        cat = report.load_catalog(self.work, self.snapshot, self.index)
        with self.assertRaises(report.ProfessionalReportError):
            report.select_rows(cat, report.Selection(cat.revision, depot=('part-assessment:part',)), 'depot')

    def test_stale_period_review_does_not_set_verified_period(self):
        dump(self.work/'noark5_reports/period_assessments/JOB-001.json', {
             'schema_version': 1, 'job_id': 'JOB-001', 'source_report': 'old-run',
             'status': 'godkjent', 'comment': 'Old period', 'candidate': {}, 'selected_years': [2000, 2005]})
        model = self.build()
        p = scope(model, 'extract')['period_assessment']
        self.assertTrue(p['blocked'])
        self.assertIsNone(scope(model, 'part:A')['period_assessment'])
        self.assertEqual(scope(model, 'extract')['blocked_record_count'], 1)

    def test_foreign_part_decision_rejected(self):
        self.decisions()
        path = self.depot.with_name('depot_assessment_parts.json')
        data = json.loads(path.read_text('utf-8'))
        data['report']['job_uid'] = 'foreign'
        dump(path, data)
        with self.assertRaises(report.ProfessionalReportError):
            self.build()

    def test_internal_checklist_counts_all_responses_but_keeps_report_choices(self):
        def check(ident, loc, fixed, kind='control'):
            return report._row('checklist:' + ident, 'Depotets sjekkliste', ident, loc, 'Ja', 'Text',
                               self.user.as_dict(), '2026-12-02', 'event.json', 'a'*64,
                               fixed=fixed, status_code='yes' if kind == 'control' else 'note',
                               evidence={'kind': kind})
        self.checklist = [check('one', 'extract', ['depot']), check('two', 'part:A', []),
                          check('three', 'part:A', ['ks'], 'note')]
        model = self.build()
        whole, a = scope(model, 'extract'), scope(model, 'part:A')
        self.assertEqual(whole['checklist_control_count'], 2)
        self.assertEqual(whole['checklist_direct_control_count'], 1)
        self.assertEqual(whole['checklist_total'], 49)
        self.assertEqual(a['checklist_direct_control_count'], 1)
        self.assertEqual(a['checklist_note_count'], 1)
        self.assertEqual(len(model['records']), 3)
        cat = report.load_catalog(self.work, self.snapshot, self.index)
        self.assertNotIn('checklist:two', [r['id'] for r in cat.rows])

    def test_blocked_collection_is_visible_but_not_counted_as_coverage(self):
        self.metadata()
        rows = [json.loads(line) for line in self.findings.read_text('utf-8').splitlines()]
        rows[0]['value'] = 'changed'
        self.findings.write_text(''.join(json.dumps(r)+'\n' for r in rows), encoding='utf-8')
        self.index['source_files'][0]['sha256'] = digest(self.findings)
        model = self.build()
        self.assertEqual(scope(model, 'extract')['blocked_record_count'], 1)
        self.assertEqual(scope(model, 'extract')['collection_linked_count'], 0)
        self.assertTrue(model['records'][0]['blocked'])

    def test_new_note_during_build_rejected_and_original_kept(self):
        original = digest(self.depot)
        with self.assertRaises(status.StatusError):
            self.build(progress=lambda n: self.note('New while loading'))
        self.assertEqual(digest(self.depot), original)

    def test_changed_review_during_build_rejected(self):
        with self.assertRaises(status.StatusError):
            self.build(progress=lambda n: self.review(self.rows[0]))

    def test_changed_internal_checklist_during_build_rejected(self):
        def change(n):
            self.checklist_version = 'different'
        with self.assertRaises(status.StatusError):
            self.build(progress=change)

    def test_wrong_index_total_is_not_a_valid_snapshot(self):
        self.index['finding_count'] += 1
        with self.assertRaises(status.StatusError):
            self.build()

    def test_read_only_repeat_and_cancel(self):
        self.metadata()
        self.decisions()
        before = {p.relative_to(self.work): digest(p) for p in self.work.rglob('*') if p.is_file()}
        self.assertEqual(self.build()['scopes'], self.build()['scopes'])
        with self.assertRaises(ValueError):
            self.build(cancelled=lambda: True)
        after = {p.relative_to(self.work): digest(p) for p in self.work.rglob('*') if p.is_file()}
        self.assertEqual(before, after)

    def test_zero_findings_is_not_approval(self):
        self.rows = []
        self.model['delivery_validation']['finding_count'] = 0
        self.model['delivery_validation']['rules'][0]['delivery_deviations'] = 0
        self.write_fixture()
        model = self.build()
        self.assertEqual(scope(model, 'extract')['finding_count'], 0)
        self.assertIn('ikke godkjenning', scope(model, 'extract')['review_state'])
        self.assertFalse(model['automatic_approval'])


class ChecklistReaderTests(unittest.TestCase):
    def test_all_current_private_response_and_source_verification(self):
        # Isolate the old checklist event reader; A33 must still verify the
        # exact persisted event and preserve the existing recipient flags.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            module = ModuleType('noark5_workflow.reporting.qa_checklist_v021_a15')
            module.POINT_BY_ID = {'point': {'kind': 'control', 'label': 'Point', 'source_ref': 'ref'}}
            module.EVENT_DIR = 'checklist'
            module.STATUSES = {'yes': 'Ja'}
            event = {'event_id': 'entry', 'status': 'yes', 'comment': 'Internal', 'author': {},
                     'created_utc': '2026-12-02', 'catalog_sha256': 'a'*64,
                     'include_in_ks': False, 'include_in_depot': False}
            module._all_current = lambda *a: ({('arkivdel', 'A', 'point'): event}, 2)
            dump(root/'checklist/entry.json', event)
            with patch.dict(sys.modules, {module.__name__: module}):
                rows, rev, stale, controls = status._checklist_snapshot(root, {}, {'A'}, report._Sources(root))
                self.assertEqual((rows[0]['scope_id'], rows[0]['fixed_recipients'], stale, controls), ('part:A', [], 2, 1))
                self.assertEqual(rows[0]['text'], 'Internal')
                dump(root/'checklist/entry.json', {**event, 'comment': 'tampered'})
                with self.assertRaises(status.StatusError):
                    status._checklist_snapshot(root, {}, {'A'}, report._Sources(root))


class ExistingIndexIntegration(unittest.TestCase):
    def test_status_uses_real_complete_a12_index(self):
        # Full repository regression: actual A12/Arkade/delivery index and
        # original A13 review reader/destination test fixture. No native Qt.
        from test_v023_a13_complete_report import CompleteReportTests
        fixture = CompleteReportTests('test_603_findings_both_reports_and_all_html_pages')
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.snapshot = fixture.fixture.create(8, 4)
        from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index, review_page
        depot = fixture.fixture.depot
        raw = json.loads(depot.read_text('utf-8'))
        raw['archive_parts'] = [{'archive_part': {'system_id': 'AD-1', 'title': 'Arkivdel'}}]
        dump(depot, raw)
        fixture.snapshot['archive_parts'] = [{'system_id': 'AD-1', 'title': 'Arkivdel'}]
        fixture.snapshot['evidence_manifest'][0]['sha256'] = digest(depot)
        dump(depot.with_name('artifact_manifest.json'), {'operation_id': 'build_noark5_depot_report',
             'job_uid': fixture.fixture.uid, 'job_id': 'JOB-001'})
        fixture.index = build_paged_index(fixture.work, fixture.snapshot)
        analysis = load_analysis(fixture.work, 'JOB-001', 'Fixture', fixture.fixture.uid)
        desc = MetadataPopulation(analysis, 'M052').select('all')
        target = make_target('collection', 'extract', 'Metadata og verdier', 'metadata:M052', '', desc['collection_id'])
        record_depot_annotation(depot, annotation_type='note', text='Felles avvik',
            user=UserIdentity('u','test','Test',''), view_id='analysis', target_type='analysis_collection',
            target_id=target.id, target_label='M052', collection={**desc, 'review': 'note', 'dakm_sources': [],
                'source_file_sha256': digest(fixture.work / fixture.fixture.find_rel)})
        first = review_page(fixture.work, fixture.index, source='DWM avleveringskontroll')['rows'][0]
        fixture.events.append({'job_uid': fixture.fixture.uid, 'depot_report_sha256': fixture.index['depot_sha256'],
             'finding_key': first['finding_key'], 'status': 'requires_clarification', 'comment': 'Clarify',
             'include_in_ks': True, 'include_in_depot': False, 'author': {'display_name': 'Tester'}})
        with patch.object(report, '_checklist_rows', return_value=[]), \
             patch.object(status, '_checklist_snapshot', return_value=([], 'stable', 0, 49)):
            model = status.build_status(fixture.work, fixture.snapshot, fixture.index)
        whole = scope(model, 'extract')
        self.assertEqual(whole['finding_count'], fixture.index['finding_count'])
        self.assertEqual(whole['direct_reviewed_count'], 1)
        self.assertEqual(whole['clarification_count'], 1)
        self.assertEqual(scope(model, 'part:AD-1')['finding_count'], 8)
        self.assertEqual(scope(model, 'part:AD-1')['collection_linked_count'], 8)
        self.assertEqual(scope(model, 'unassigned')['finding_count'], 5)
        self.assertEqual(whole['collection_linked_count'], 8)
        self.assertEqual(whole['direct_and_collection_count'], 1)
        self.assertEqual(whole['linked_or_reviewed_count'], 8)
        self.assertFalse(model['automatic_approval'])


class WiringTests(unittest.TestCase):
    def test_version_and_additive_gui(self):
        import tomllib
        from version import VERSION
        main = (ROOT/'gui_qt/__main__.py').read_text('utf-8')
        ks = (ROOT/'gui_qt/main_v023_a4.py').read_text('utf-8')
        gui = (ROOT/'gui_qt/professional_status_v027_a33.py').read_text('utf-8')
        for text in (main, ks, gui):
            ast.parse(text)
        self.assertLess(main.index('install_analysis_workspace_v31(window)'), main.index('install_analysis_workspace_v33(window)'))
        self.assertIn('extend_ks_status(KsWorkshopDialog)', ks)
        self.assertIn('extend_ks_workshop(KsWorkshopDialog)', ks)
        self.assertIn('requestInterruption()', gui)
        self.assertIn('analysis=self.snapshot', gui)
        self.assertEqual(tomllib.loads((ROOT/'pyproject.toml').read_text('utf-8'))['project']['version'], VERSION.replace('-a','a'))


if __name__ == '__main__':
    unittest.main()
