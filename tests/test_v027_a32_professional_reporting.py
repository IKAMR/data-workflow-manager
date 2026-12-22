"""Recipient isolation, exact collection evidence and atomic complete reports."""
from __future__ import annotations

import ast
import csv
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from app.analysis_workspace_v027_a2 import load_analysis
from app.collection_annotations_v027_a31 import MetadataPopulation, _descriptor
from app.analysis_annotations_v027_a4 import make_target
from app.document_scope_v027_a29 import SCOPE_POLICY
from noark5_workflow.analysis.depot_annotations import record_depot_annotation
from noark5_workflow.core.identity import UserIdentity
from noark5_workflow.reporting import professional_report_v027_a32 as report

ROOT = Path(__file__).resolve().parents[1]


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False), encoding='utf-8')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


class ProjectionTests(unittest.TestCase):
    """Real new backend, existing A31 descriptors/ledger, synthetic old exporter boundary."""
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.work = self.root / 'Work'
        self.work.mkdir()
        self.target = self.root / 'REPORT'
        self.uid = 'job-uid-a32'
        self.user = UserIdentity('user-1', 'reviewer', 'Reviewer', '')
        self.model = {'report_type': 'noark5_depot_validation', 'run_id': 'original-run',
                      'archive_parts': [{'archive_part': {'system_id': 'part-A'}}],
                      'delivery_validation': {'version': '5.0', 'finding_count': 15,
                          'rules': [{'metadata_id': 'M053', 'delivery_deviations': 15}]}}
        self.depot = self.work / 'noark5_reports/depot_validation/JOB-001__run/depot_validation_report.json'
        dump(self.depot, self.model)
        dump(self.depot.with_name('artifact_manifest.json'), {'job_id': 'JOB-001', 'job_uid': self.uid})
        self.ledger = self.depot.with_name('depot_annotations.json')
        self.findings = self.depot.with_name('delivery-funn.jsonl')
        self.findings.write_text(''.join(json.dumps({'metadata_id': 'M053', 'value': 'J' if i < 8 else 'U',
            'archive_part_id': 'part-A', 'object_id': str(i), 'finding_uid': f'{i:064x}'}) + '\n'
            for i in range(15)), encoding='utf-8')
        self.index = {'job_uid': self.uid, 'depot_report_relative': self.depot.relative_to(self.work).as_posix(),
                      'depot_sha256': digest(self.depot), 'finding_count': 15, 'severity_counts': {'ERROR': 15}}
        self.snapshot = {'work_identity': {'job_uid': self.uid, 'job_id': 'JOB-001'}}
        self.events = {}
        self.checklist = []
        self.export_calls = 0
        self.export_hook = None
        for name, value in (('_check_binding', self.binding), ('load_review_events', lambda *a: self.events),
                            ('_safe_destination', self.destination), ('export_complete_reports', self.base_export),
                            ('_overview_page', self.overview)):
            p = patch.object(report.complete, name, side_effect=value)
            p.start(); self.addCleanup(p.stop)
        p = patch.object(report, '_checklist_rows', side_effect=lambda *a: list(self.checklist))
        p.start(); self.addCleanup(p.stop)

    def binding(self, work, snapshot, index):
        if Path(work) != self.work or snapshot['work_identity']['job_uid'] != self.uid or digest(self.depot) != index['depot_sha256']:
            raise ValueError('wrong binding')
        return self.work, self.work / 'index.sqlite'

    def destination(self, work, target):
        target = Path(target)
        if target.exists() or target.is_symlink():
            raise FileExistsError(str(target))
        if target.is_relative_to(self.work) or not target.parent.is_dir():
            raise ValueError('unsafe destination')
        return target

    def overview(self, scope, *args, **kwargs):
        return '<html><body>' + scope + ' – 15 tekniske funn</body></html>'

    def base_export(self, work, snapshot, index, target, **kwargs):
        self.export_calls += 1
        target.mkdir()
        for scope in report.SCOPES:
            (target / (scope + '-rapport-utkast.html')).write_text(self.overview(scope), encoding='utf-8')
            (target / (scope + '-funn.jsonl')).write_text(''.join(json.dumps({'id': i, 'severity': 'ERROR'})+'\n' for i in range(15)), encoding='utf-8')
        (target / 'index.html').write_text('<html><body>UTKAST</body></html>', encoding='utf-8')
        dump(target / 'rapportgrunnlag.json', {'finding_count': 15, 'reviewed_count': 0, 'automatic_approval': False})
        files = {p.name: {'sha256': digest(p), 'bytes': p.stat().st_size} for p in target.iterdir()}
        dump(target / 'evidensmanifest.json', {'complete': True, 'automatic_approval': False,
             'work_job_uid': self.uid, 'depot_report_sha256': index['depot_sha256'],
             'review_revision_sha256': report.complete._event_revision(self.events), 'published_files': files})
        if self.export_hook:
            self.export_hook()
        return {'directory': target, 'finding_count': 15, 'reviews_in_ks': 0, 'reviews_in_depot': 0}

    def note(self, text, **kwargs):
        return record_depot_annotation(self.depot, annotation_type=kwargs.pop('annotation_type', 'note'),
                text=text, user=self.user, view_id=kwargs.pop('view_id', 'total'), **kwargs)

    def metadata(self, text='Felles merknad', mode='all', **kwargs):
        snap = load_analysis(self.work, 'JOB-001', 'Fixture', self.uid)
        desc = MetadataPopulation(snap, 'M053').select(mode, **kwargs)
        target = make_target('collection', 'extract', 'Metadata og verdier', 'metadata:M053',
                             desc['selection'].get('value', ''), desc['collection_id'])
        return self.note(text, view_id='analysis', target_type='analysis_collection', target_id=target.id,
             target_label='M053 Journalstatus', collection={**desc, 'review': 'note', 'dakm_sources': ['DAKM: rev. 1/1'],
                                                             'source_file_sha256': digest(self.findings)})

    def file_collection(self, selected=False):
        path = self.work / 'noark5_evidence/document_formats_v027_a6' / ('a'*32 + '.sqlite')
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(path)
        try:
            conn.execute('CREATE TABLE files(id INTEGER PRIMARY KEY, rel TEXT, part_id TEXT, puid TEXT)')
            conn.executemany('INSERT INTO files VALUES(?,?,?,?)',
                 [(i, f'DOKUMENTER/{i}.dwg', 'part-A', 'fmt/1') for i in range(1, 14)])
            conn.commit()
        finally:
            conn.close()
        run = self.work / 'external_evidence/siegfried/20261202T000000Z-abc123'
        run.mkdir(parents=True)
        raw, inventory = run / 'siegfried_files.jsonl', run / 'file_inventory.jsonl'
        raw.write_text('raw\n', encoding='utf-8'); inventory.write_text('inventory\n', encoding='utf-8')
        evidence = {'run_id': run.name, 'run_raw_sha256': digest(raw), 'run_inventory_sha256': digest(inventory),
                    'index_sha256': digest(path), 'index_relative_path': path.relative_to(self.work).as_posix(),
                    'source_scope': 'DOKUMENTER', 'scope_policy': SCOPE_POLICY}
        dump(run / 'manifest.json', {'file_type': 'dwm-siegfried-run', 'run_id': run.name, 'job_uid': self.uid,
             'source_scope': 'DOKUMENTER', 'raw_file': raw.name, 'files_total': 13,
             'raw_sha256': digest(raw), 'inventory_sha256': digest(inventory)})
        dump(path.with_suffix('.json'), {**evidence, 'complete': True, 'model_id': 'dwm.noark5.document-formats.v027-a6.v1',
              'job_uid': self.uid, 'report_sha256': self.index['depot_sha256'], 'files_total': 13, 'by_puid': {'fmt/1': 13}})
        sel = {'mode': 'selected', 'members': [{'id': 1, 'path': 'DOKUMENTER/1.dwg', 'part_id': 'part-A'}]} if selected else {'mode': 'all'}
        desc = _descriptor('format', 'fmt/1', 'extract', evidence, sel, 1 if selected else 13)
        note = self.note('AutoCAD <&> privat', view_id='analysis', target_type='format_note',
                         target_id='analysis-a6:' + json.dumps([digest(raw), 'fmt/1']),
                         collection={**desc, 'review': 'note', 'dakm_sources': []}, target_label='AutoCAD')
        return note, raw

    def catalog(self):
        return report.load_catalog(self.work, self.snapshot, self.index)

    def select(self, cat, ks=(), depot=(), language='nb-NO'):
        return report.Selection(cat.revision, tuple('annotation:' + r['annotation_id'] for r in ks),
                                tuple('annotation:' + r['annotation_id'] for r in depot), language)

    def export(self, selection, **kwargs):
        return report.export_professional_reports(self.work, self.snapshot, self.index, self.target,
                                                   selection=selection, **kwargs)

    def test_empty_optional_register(self):
        cat = self.catalog()
        self.assertEqual(cat.rows, ())
        self.assertEqual(report.select_rows(cat, self.select(cat), 'ks'), ())
        self.assertFalse(self.ledger.exists())

    def test_15_findings_one_annotation_count_and_provenance(self):
        note = self.metadata('Felles tekst med DAKM')
        cat = self.catalog()
        self.assertEqual(len(cat.rows), 1)
        row, = report.select_rows(cat, self.select(cat, ks=(note,)), 'ks')
        self.assertEqual(row['member_count'], 15)
        self.assertEqual(row['text'], note['text'])
        self.assertEqual(row['evidence']['dakm_sources'], ['DAKM: rev. 1/1'])
        self.assertFalse(row['blocked'])

    def test_value_group_and_selected_subset_do_not_inflate_count(self):
        self.metadata(mode='value', value='J')
        self.metadata(mode='selected', ids=['0'*64, f'{14:064x}'])
        self.assertEqual(sorted(r['member_count'] for r in self.catalog().rows), [2, 8])

    def test_13_files_from_saved_index_no_source_scan(self):
        note, _ = self.file_collection()
        cat = self.catalog()
        self.assertEqual(cat.rows[0]['member_count'], 13)
        self.assertFalse(cat.rows[0]['blocked'])
        self.assertEqual(len(report.select_rows(cat, self.select(cat, depot=(note,)), 'depot')), 1)

    def test_selected_file_membership_and_changed_raw_blocks(self):
        note, raw = self.file_collection(selected=True)
        self.assertEqual(self.catalog().rows[0]['member_count'], 1)
        raw.write_text('changed', encoding='utf-8')
        cat = self.catalog()
        self.assertIsNone(cat.rows[0]['member_count'])
        self.assertTrue(cat.rows[0]['blocked'])
        with self.assertRaises(report.ProfessionalReportError):
            report.select_rows(cat, self.select(cat, ks=(note,)), 'ks')

    def test_changed_finding_source_blocks_collection(self):
        note = self.metadata()
        self.findings.write_text('{}\n', encoding='utf-8')
        cat = self.catalog()
        self.assertTrue(cat.rows[0]['blocked'])
        with self.assertRaises(report.ProfessionalReportError):
            report.select_rows(cat, self.select(cat, ks=(note,)), 'ks')

    def test_legacy_notes_unknown_count_and_closed_not_selected(self):
        self.note('old text', view_id='analysis', target_type='format_note',
                  target_id='analysis-a6:' + json.dumps(['a'*64, 'fmt/1']))
        self.note('closed', status='closed')
        cat = self.catalog()
        self.assertEqual(len(cat.rows), 1)
        self.assertIsNone(cat.rows[0]['member_count'])
        self.assertIn('Eldre PUID', cat.rows[0]['evidence']['note'])

    def test_existing_checklist_choices_locked_and_qa_counts_separate(self):
        self.events['a'*64] = {'include_in_ks': True, 'include_in_depot': False}
        self.checklist.append(report._row('checklist:one', 'Sjekkliste', 'Punkt', 'extract', 'Ja',
                'Intern sjekkliste', {}, '', 'event', None, fixed=['depot']))
        cat = self.catalog()
        self.assertEqual(cat.qa_counts, {'ks': 1, 'depot': 0, 'faglig': 1})
        selection = self.select(cat)
        self.assertEqual(report.select_rows(cat, selection, 'ks'), ())
        self.assertEqual(len(report.select_rows(cat, selection, 'depot')), 1)
        self.assertEqual(len(report.select_rows(cat, selection, report.REPORT_SCOPE)), 1)
        with self.assertRaises(report.ProfessionalReportError):
            report.select_rows(cat, report.Selection(cat.revision, ('checklist:one',)), 'ks')

    def test_depot_assessment_current_not_new_approval(self):
        dump(self.depot.with_name('depot_assessment.json'), {'report': {'sha256': self.index['depot_sha256']},
             'current': {'assessment_id': 'assess', 'status': 'accepted', 'reason': 'Tidligere vurdert',
                         'user': self.user.as_dict(), 'assessed_at': '2026-12-02T12:00:00+01:00'}, 'history': []})
        cat = self.catalog()
        self.assertEqual(cat.rows[0]['family'], 'Depotvurdering')
        self.assertIn('tidligere registrert', cat.rows[0]['status'])
        self.assertEqual(report.select_rows(cat, self.select(cat), 'ks'), ())

    def test_period_unmatched_run_is_blocked(self):
        from noark5_workflow.reporting.period_assessment_a16 import review_candidate
        dump(self.work / 'noark5_reports/period_assessments/JOB-001.json', {'schema_version': 1, 'job_id': 'JOB-001',
             'source_report': 'old-run', 'candidate': review_candidate(self.model), 'status': 'undersokes',
             'comment': 'old period'})
        self.assertTrue(self.catalog().rows[0]['blocked'])

    def test_preview_recipient_and_nynorsk_heading_no_translation(self):
        ks = self.note('Bare KS <script>bad</script>')
        depot = self.note('BARE DEPOT')
        cat = self.catalog()
        sel = self.select(cat, ks=(ks,), depot=(depot,), language='nn-NO')
        html = report.preview_professional_summary(self.work, self.snapshot, self.index, sel, scope='ks')
        self.assertIn('Faglege merknader og vurderingar', html)
        self.assertIn('Bare KS &lt;script&gt;', html)
        self.assertNotIn('BARE DEPOT', html)
        self.assertNotIn('<script>bad</script>', html)

    def test_complete_export_keeps_technical_counts_and_recipient_privacy(self):
        ks = self.metadata('KS only')
        depot = self.note('  =HYPERLINK("secret")')
        excluded = self.note('NEVER EXPORTED')
        original = self.ledger.read_bytes()
        cat = self.catalog()
        result = self.export(self.select(cat, ks=(ks,), depot=(depot,)))
        self.assertEqual(self.export_calls, 1)
        self.assertEqual(result['finding_count'], 15)
        self.assertEqual((result['professional_in_ks'], result['professional_in_depot']), (1, 1))
        self.assertEqual(self.ledger.read_bytes(), original)
        for scope in ('ks', 'depot'):
            self.assertEqual(len((self.target / (scope + '-funn.jsonl')).read_text(encoding='utf-8').splitlines()), 15)
            payload = [json.loads(line) for line in (self.target / (scope+'-faglige-vurderinger.jsonl')).read_text(encoding='utf-8').splitlines()]
            self.assertEqual(len(payload), 1)
            self.assertEqual(payload[0]['text'], ks['text'] if scope == 'ks' else depot['text'])
            self.assertNotIn('fixed_recipients', payload[0])
            self.assertNotIn('NEVER EXPORTED', json.dumps(payload))
        with (self.target / 'depot-faglige-vurderinger.csv').open(encoding='utf-8-sig', newline='') as fp:
            self.assertTrue(next(csv.DictReader(fp, delimiter=';'))['text'].startswith("'="))
        manifest = json.loads(result['manifest'].read_text(encoding='utf-8'))
        for rel, meta in manifest['published_files'].items():
            self.assertEqual(digest(self.target / rel), meta['sha256'])
        self.assertFalse(manifest['automatic_approval'])
        self.assertFalse(list(self.root.glob('.dwm-a32-*')))

    def test_stale_selection_and_new_note_during_export_do_not_publish(self):
        ks = self.note('KS')
        cat = self.catalog()
        self.note('new before export')
        with self.assertRaises(report.ProfessionalReportError):
            self.export(self.select(cat, ks=(ks,)))
        self.assertEqual(self.export_calls, 0)
        self.export_hook = lambda: self.note('new during export')
        with self.assertRaises(report.ProfessionalReportError):
            self.export(self.select(self.catalog(), ks=(ks,)))
        self.assertFalse(self.target.exists())
        self.assertFalse(list(self.root.glob('.dwm-a32-*')))

    def test_cancel_and_existing_target_leave_no_partial_report(self):
        selection = self.select(self.catalog())
        with self.assertRaises(ValueError):
            self.export(selection, cancelled=lambda: True)
        self.target.mkdir()
        (self.target / 'keep').write_text('keep')
        with self.assertRaises(FileExistsError):
            self.export(selection)
        self.assertEqual((self.target / 'keep').read_text(encoding='utf-8'), 'keep')
        self.assertFalse(list(self.root.glob('.dwm-a32-*')))

    def test_foreign_sidecar_report_hash_is_rejected(self):
        self.note('old')
        data = json.loads(self.ledger.read_text(encoding='utf-8'))
        data['report_sha256'] = '0'*64
        dump(self.ledger, data)
        with self.assertRaises(report.ProfessionalReportError):
            self.catalog()

    def test_duplicate_ids_rejected_not_double_counted(self):
        self.note('old')
        data = json.loads(self.ledger.read_text(encoding='utf-8'))
        data['annotations'].append(data['annotations'][0])
        dump(self.ledger, data)
        with self.assertRaises(report.ProfessionalReportError):
            self.catalog()


class ExistingReporterIntegration(unittest.TestCase):
    def test_a32_wraps_real_a13_complete_export(self):
        # Reuse the established A13 test fixture, which builds the real A12
        # SQLite index and real A13 complete HTML/CSV/JSONL package. Only its
        # existing review-reader/destination stubs and unrelated checklist
        # reader are isolated. Do not import TestCase at module scope.
        from test_v023_a13_complete_report import CompleteReportTests
        fixture = CompleteReportTests('test_603_findings_both_reports_and_all_html_pages')
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.prepare(5, 4)
        source = fixture.work / fixture.index['depot_report_relative']
        user = UserIdentity('test-user', 'tester', 'Test Reviewer', '')
        note = record_depot_annotation(source, annotation_type='note', text='KS-supplement',
                                       view_id='total', user=user)
        with patch.object(report, '_checklist_rows', return_value=[]):
            cat = report.load_catalog(fixture.work, fixture.snapshot, fixture.index)
            selection = report.Selection(cat.revision, ('annotation:' + note['annotation_id'],))
            result = report.export_professional_reports(fixture.work, fixture.snapshot, fixture.index,
                         fixture.target, selection=selection, page_rows=3)
        self.assertEqual(result['finding_count'], fixture.index['finding_count'])
        self.assertEqual(result['professional_in_ks'], 1)
        self.assertEqual(result['professional_in_depot'], 0)
        self.assertIn('KS-supplement', (fixture.target/'ks-faglige-vurderinger.html').read_text('utf-8'))
        self.assertNotIn('KS-supplement', (fixture.target/'depot-faglige-vurderinger.html').read_text('utf-8'))
        self.assertEqual(len((fixture.target/'ks-funn.jsonl').read_text('utf-8').splitlines()), fixture.index['finding_count'])


class WiringTests(unittest.TestCase):
    def test_additive_real_ks_path_and_version_consistency(self):
        import tomllib
        from version import VERSION
        main = (ROOT / 'gui_qt/main_v023_a4.py').read_text('utf-8')
        src = (ROOT / 'gui_qt/professional_workshop_v027_a32.py').read_text('utf-8')
        ast.parse(main); ast.parse(src)
        self.assertIn('extend_ks_workshop(KsWorkshopDialog)', main)
        self.assertIn('improve_ks_dialog(KsWorkshopDialog(work, self)).exec()', main)
        self.assertIn('export_professional_reports(', src)
        self.assertIn('preview_professional_summary(', src)
        self.assertIn('isInterruptionRequested', src)
        self.assertEqual(tomllib.loads((ROOT/'pyproject.toml').read_text('utf-8'))['project']['version'], VERSION.replace('-a','a'))


if __name__ == '__main__':
    unittest.main()
