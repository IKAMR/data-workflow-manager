"""QA-08: one existing assessment per exact scope; partial status is not approval."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from app.result_evidence_v018_a13 import WorkJob, WorkSnapshot, period_rows
from app.result_center_v018_a12 import ResultOverview
from app.depot_review_v019_a2 import build_depot_review_rows, record_part_decision
from app.combined_review_v031_a16 import can_follow
from noark5_workflow.analysis.depot_assessment import record_depot_assessment
from noark5_workflow.core.identity import UserIdentity
from noark5_workflow.reporting import period_assessment_a16 as period
from noark5_workflow.reporting.assessment_status_v031_a24 import read_status, partial_model, scope_text


class AssessmentIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name) / 'dwm' / 'a02'
        self.path = self.work / 'noark5_reports/depot_validation/JOB-003__run/depot_validation_report.json'
        self.path.parent.mkdir(parents=True)
        self.model = dict(report_type='noark5_depot_validation', run_id='run', summary={}, assessment={},
                          archive_parts=[{'archive_part': {'system_id': k, 'title': 'Same title'}} for k in ('A','B')],
                          period_reconciliation={'declared_period': {'start_year': 2000,'end_year': 2005}})
        self.path.write_text(json.dumps(self.model))
        self.job = WorkJob('JOB-003', 'Test', self.work, 'uid')
        self.user = UserIdentity('u','user','Expert','')
        self.rel = self.path.relative_to(self.work).as_posix()
        self.sha = hashlib.sha256(self.path.read_bytes()).hexdigest()

    def read(self):
        return read_status(self.work, self.rel, self.sha, self.job.job_id, self.job.job_uid)

    def shot(self):
        return WorkSnapshot(self.job, ResultOverview(self.work, (), self.model, self.path, ()))

    def test_custom_work_round_trip_shared_by_advanced_and_guided(self):
        path = period.save_part_assessment(self.job, self.model, 'A', status='godkjent',
                                           years=[2000,2005], comment='Reviewed A')
        self.assertEqual(path, self.work / 'noark5_reports/period_assessments/JOB-003.json')
        guided = self.read()
        self.assertIsNone(guided['extract']['period_assessment'])
        self.assertIsNone(guided['part:B']['period_assessment'])
        self.assertEqual(guided['part:A']['period_assessment']['text'], 'Reviewed A')
        advanced = {r['native_id']: r for r in period_rows([self.shot()])}
        self.assertEqual(advanced['A']['assessment']['comment'], 'Reviewed A')
        self.assertFalse(advanced['A']['assessment_error'])
        self.assertEqual(advanced['B']['assessment'], {})

    def test_legacy_nested_register_reused_but_conflict_is_explicit(self):
        path = period.save_assessment(self.job, self.model, status='godkjent', years=[2000,2005])
        old = self.work / 'dwm' / path.relative_to(self.work)
        old.parent.mkdir(parents=True)
        path.rename(old)
        self.assertEqual(period.assessment_path(self.job), old)
        self.assertEqual(self.read()['extract']['period_assessment']['status_code'], 'godkjent')
        path.write_bytes(old.read_bytes())
        self.assertTrue(self.read()['extract']['period_assessment']['blocked'])
        self.assertTrue(period_rows([self.shot()])[0]['assessment_error'])
        with self.assertRaises(ValueError):
            period.save_assessment(self.job, self.model, status='undersokes')

    def test_whole_save_does_not_rebind_old_part(self):
        period.save_part_assessment(self.job, self.model, 'A', status='godkjent', years=[2000,2005])
        new = dict(self.model, run_id='new-run')
        period.save_assessment(self.job, new, status='godkjent', years=[2000,2005])
        self.path.write_text(json.dumps(new))
        self.sha = hashlib.sha256(self.path.read_bytes()).hexdigest()
        status = self.read()
        self.assertFalse(status['extract']['period_assessment']['blocked'])
        self.assertTrue(status['part:A']['period_assessment']['blocked'])

    def test_missing_ks_and_corrupt_period_do_not_hide_depot(self):
        record_part_decision(self.path,'A',status='accepted_with_deviation', reason='A accepted',
                             user=self.user,job_uid='uid')
        path = period.assessment_path(self.job)
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text('{broken')
        s = self.read()
        self.assertEqual(s['part:A']['depot_assessment']['text'],'A accepted')
        self.assertTrue(s['part:A']['period_assessment']['blocked'])
        self.assertIsNone(s['part:B']['depot_assessment'])
        model = partial_model(self.work,self.rel,self.sha,'JOB-003','uid','Test','KS unavailable')
        self.assertFalse(model['complete'])
        b = next(x for x in model['scopes'] if x['scope_id']=='part:A')
        self.assertIsNone(b['finding_count'])
        self.assertIsNone(b['professional_record_count'])
        self.assertTrue(can_follow(b,'decision'))
        self.assertFalse(can_follow(b,'report'))
        self.assertFalse(can_follow(b,'new'))
        self.assertEqual(model['records'][0]['text'],'A accepted')

    def test_part_uid_mismatch_not_labeled_unreviewed(self):
        record_part_decision(self.path,'A',status='accepted', reason='A accepted',
                             user=self.user,job_uid='other')
        s=self.read()
        self.assertTrue(s['part:A']['depot_assessment']['blocked'])
        rows=build_depot_review_rows([self.shot()])
        self.assertEqual(rows[1].professional_status,'Historikk krever kontroll')

    def test_refresh_reloads_explicit_change(self):
        record_part_decision(self.path,'A',status='accepted', reason='First',user=self.user,job_uid='uid')
        one=self.read()
        record_part_decision(self.path,'A',status='requires_clarification',reason='Second',user=self.user,job_uid='uid')
        two=self.read()
        self.assertEqual(one['part:A']['depot_assessment']['text'],'First')
        self.assertEqual(two['part:A']['depot_assessment']['text'],'Second')
        self.assertIn('Krever avklaring',scope_text(two,'A'))
        self.assertEqual(two['part:A']['depot_assessment']['evidence']['history_count'],2)
        self.assertEqual(self.sha,hashlib.sha256(self.path.read_bytes()).hexdigest())

    def test_duplicate_part_ids_not_approved(self):
        self.model['archive_parts'].append(self.model['archive_parts'][0])
        with self.assertRaises(ValueError):
            period.save_part_assessment(self.job,self.model,'A',status='godkjent',years=[2000,2005])

    def test_actual_whole_writer_visible_without_inherited_part_status(self):
        record_depot_assessment(self.path,status='accepted',reason='Whole reviewed',
                                user=self.user,render_html=False)
        s=self.read()
        self.assertEqual(s['extract']['depot_assessment']['text'],'Whole reviewed')
        self.assertIsNone(s['part:A']['depot_assessment'])
        self.assertIn('Akseptert',build_depot_review_rows([self.shot()])[0].professional_status)
        self.assertEqual(self.sha,hashlib.sha256(self.path.read_bytes()).hexdigest())

    def test_manifest_identity_mismatch_blocks_partial_projection(self):
        self.path.with_name('artifact_manifest.json').write_text(
            json.dumps({'job_id':'JOB-003','job_uid':'some-other-job'}))
        with self.assertRaises(ValueError):
            self.read()

    def test_changed_original_report_rejected(self):
        self.path.write_text('{}')
        with self.assertRaises(ValueError):
            self.read()
