"""A36: exact A250 ownership, migration, and selection with retained history."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from app import depot_binding_v027_a36 as binding
from noark5_workflow.reporting.qa_decision_v021_a12 import _find_depot, ReportInputError

A140 = 'siegfried_pronom_identification'
A240, A250, A260 = binding.A240, binding.A250, binding.A260
OLD = '20261126T074654Z-246dfb5a'
SF = '20261202T223706Z-64a2e17c'
VIEW = '20261202T223709Z-c51164d2'
REPORT = '20261202T223709Z-87392396'
OTHER = '20261202T223710Z-12345678'
UID = 'd9b6d264-f500-4b16-a84b-c48c0d5c256b'
JID = 'JOB-001'
SOURCE = 'I:/test/Source'


class DepotBindingTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.state = dict(source_operation=A140, source_run_id=SF, source_completed=True,
                          status='blocked', done=[A240, A250], pending=[A260])
        self.save_state()
        self.add_report(OLD, OLD, main=True)
        self.add_run(A140, SF, {})
        self.add_view(VIEW)
        self.add_report(REPORT, VIEW)

    def put(self, rel, data):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding='utf-8')
        return path

    def save_state(self):
        self.put('job.json', {'file_type': 'dwm-work-job', 'job_uid': UID,
                 'job': {'job_id': JID, 'job_uid': UID, 'source_extraction': SOURCE,
                         'operation_params': {binding.STATE: self.state}}})

    def add_run(self, op, rid, data, *, ok=True, main=False):
        p = self.root / binding.RAW
        p.parent.mkdir(parents=True, exist_ok=True)
        row = dict(schema_version=2, job_uid=UID, job_id=JID, source_root=SOURCE,
                   run_id=rid, operation_id=op, ok=ok, result_id=rid+'-'+op, data=data)
        with p.open('a', encoding='utf-8') as f:
            f.write(json.dumps(row)+'\n')
        stem = f'run_logs/{JID}/{rid}'
        self.put(stem+'.json', dict(job_uid=UID, job_id=JID, run_id=rid,
                 operation_id=op, run_kind='workflow' if main else 'subjob',
                 status='finished' if ok else 'failed', started_at='2026-12-02T22:37:09+00:00',
                 completed_at='2026-12-02T22:37:09+00:00'))
        (self.root / (stem+'.log')).write_text('finished', encoding='utf-8')

    def artifact(self, folder, op, rid):
        return self.put(folder+'/artifact_manifest.json', dict(schema_version=2, job_uid=UID,
                        job_id=JID, source_extraction=SOURCE, operation_id=op, run_id=rid))

    def add_view(self, rid):
        folder = f'noark5_views/{JID}__{rid}'
        self.artifact(folder, A240, rid)
        self.put(folder+'/presentations/depot.json', {'test': rid})
        self.add_run(A240, rid, {'artifact_manifest': 'I:/test/Work/'+folder+'/artifact_manifest.json'})

    def report_rel(self, rid):
        return f'noark5_reports/depot_validation/{JID}__{rid}/depot_validation_report.json'

    def add_report(self, rid, view, *, main=False):
        rel = self.report_rel(rid)
        folder = rel.rsplit('/', 1)[0]
        presentation = f'I:/test/Work/noark5_views/{JID}__{view}/presentations/depot.json'
        self.artifact(folder, A250, rid)
        self.put(rel, {'report_type': 'noark5_depot_validation', 'evidence': {'source_presentation_file': presentation}})
        self.add_run(A250, rid, {'report_model': 'I:/test/Work/'+rel,
                     'artifact_manifest': 'I:/test/Work/'+folder+'/artifact_manifest.json',
                     'source_presentation': presentation}, main=main)

    def pin(self):
        self.state[binding.PIN] = binding.ensure_binding(self.root, self.state)
        self.save_state()
        return self.state[binding.PIN]

    def test_a35_unique_chain_recovers_exact_a250_with_two_reports(self):
        old = (self.root/self.report_rel(OLD)).read_bytes()
        with self.assertRaises(ReportInputError):
            _find_depot(self.root, None)
        pin = self.pin()
        self.assertEqual(pin['run_id'], REPORT)
        self.assertEqual(pin['view_run_id'], VIEW)
        self.assertEqual(_find_depot(self.root, None)[1], self.report_rel(REPORT))
        self.assertEqual(_find_depot(self.root, self.report_rel(OLD))[1], self.report_rel(OLD))
        self.assertEqual((self.root/self.report_rel(OLD)).read_bytes(), old)

    def test_pin_rejects_changed_report_even_when_only_one_candidate_remains(self):
        self.pin()
        (self.root/self.report_rel(OLD)).unlink()
        p = self.root/self.report_rel(REPORT)
        p.write_bytes(p.read_bytes()+b'\n')
        with self.assertRaises(ReportInputError):
            _find_depot(self.root, None)

    def test_legacy_migration_refuses_two_successful_a250(self):
        self.add_report(OTHER, VIEW)
        with self.assertRaises(binding.DepotBindingError):
            binding.ensure_binding(self.root, self.state)

    def test_existing_pin_refuses_later_a250(self):
        self.pin()
        self.add_report(OTHER, VIEW)
        with self.assertRaises(ReportInputError):
            _find_depot(self.root, None)

    def test_wrong_job_manifest_rejected(self):
        p = (self.root/self.report_rel(REPORT)).with_name('artifact_manifest.json')
        doc = json.loads(p.read_text()); doc['job_uid'] = 'wrong'
        p.write_text(json.dumps(doc))
        with self.assertRaises(binding.DepotBindingError):
            self.pin()

    def test_changed_view_rejects_pin(self):
        self.pin()
        p = self.root/f'noark5_views/{JID}__{VIEW}/presentations/depot.json'
        p.write_text('{}')
        with self.assertRaises(ReportInputError):
            _find_depot(self.root, None)

    def test_report_using_other_view_rejected(self):
        self.add_view(OTHER)
        p = self.root/self.report_rel(REPORT)
        doc = json.loads(p.read_text()); doc['evidence']['source_presentation_file'] = 'wrong'
        p.write_text(json.dumps(doc))
        with self.assertRaises(binding.DepotBindingError):
            self.pin()

    def test_draft_verification_binds_report_and_exports(self):
        pin = self.pin()
        audit = self.put('noark5_evidence/evidence-audit.json', {'test': 'audit'})
        export = 'noark5_evidence/a260_exports_v023_a6/test'
        files = {}
        for name in ('funn.csv', 'funn.jsonl'):
            path = self.root/export/name; path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'test\n')
            files[name] = {'bytes': path.stat().st_size, 'sha256': binding.digest(path)}
        self.put(export+'/manifest.json', {'job_uid': UID, 'automatic_approval': False,
                 'depot_report': pin['relative'], 'depot_report_sha256': pin['sha256'],
                 'evidence_audit_sha256': binding.digest(audit), 'files': files})
        draft = {'job_uid': UID, 'status': 'UTKAST', 'automatic_approval': False,
                 'depot_approval': None, 'depot_report_source': self.report_rel(OLD),
                 'export_manifest': export+'/manifest.json', 'evidence_audit_sha256': binding.digest(audit)}
        self.put('noark5_evidence/qa-basis-draft.json', draft)
        with self.assertRaises(binding.DepotBindingError):
            binding.verify_draft(self.root, pin)
        draft['depot_report_source'] = pin['relative']
        self.put('noark5_evidence/qa-basis-draft.json', draft)
        (self.root/'noark5_evidence/qa-basis-draft.html').write_text('UTKAST')
        self.assertIn('draft_sha256', binding.verify_draft(self.root, pin))
        (self.root/export/'funn.csv').write_text('changed')
        with self.assertRaises(binding.DepotBindingError):
            binding.verify_draft(self.root, pin)

    def test_direct_a250_binding(self):
        self.state.update(source_operation=A250, source_run_id=REPORT, done=[], pending=[A260])
        self.save_state()
        pin = self.pin()
        self.assertEqual(pin['run_id'], REPORT)
        self.assertEqual(_find_depot(self.root, None)[1], self.report_rel(REPORT))


if __name__ == '__main__':
    unittest.main()
