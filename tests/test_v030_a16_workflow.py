"""a16: new retry, profile output, survey and history contracts."""
from pathlib import Path
from unittest.mock import patch
import importlib
import json
import unittest

from app import noark5_document_workbench_v027_a6 as engine
from app.noark5_format_overview_v027_a7 import copy_with_history, copy_totals, operation_history
from app.output_location_v030_a10 import propose_output, prepare_proposed_output
from app import resource_survey_v027_a59 as survey
from app import run_planning_v027_a58 as planning


class RetryTests(unittest.TestCase):
    def setUp(self):
        prior = importlib.import_module('test_v027_a6_document_workbench')
        self.write_run = prior.DocumentTest.write_run.__get__(self)
        prior.DocumentTest.setUp(self)
        self.meta = engine.build_document_index(self.snapshot)
        self.args = dict(selected_puids=['fmt/14'], destination=self.output,
                         continue_on_error=True)

    def test_retry_only_failed_after_two_attempts(self):
        real = engine._stream_copy
        attempts = []
        def locked(src, dst, **kwargs):
            attempts.append(src.name)
            if src.name == 'a.pdf':
                raise PermissionError('synthetic lock')
            return real(src, dst, **kwargs)
        with patch.object(engine, '_stream_copy', side_effect=locked):
            first = copy_with_history(self.snapshot, self.meta, **self.args)
        self.assertEqual(attempts.count('a.pdf'), 2)
        self.assertEqual(first['files_failed'], 1)
        self.assertEqual(first['failure_preview'][0]['source_relative'], 'DOKUMENT/sub/a.pdf')
        with patch.object(engine, '_stream_copy', wraps=real) as copied:
            second = copy_with_history(self.snapshot, self.meta, **self.args, retry_from=first['path'])
        self.assertEqual(second['files_requested'], 1)
        self.assertEqual(second['files_copied'], 1)
        self.assertEqual(copied.call_count, 1)
        self.assertEqual(copied.call_args.args[0].name, 'a.pdf')
        self.assertEqual(copy_totals(self.snapshot,self.meta)['fmt/14']['copies'], 2)
        self.assertEqual(len(operation_history(self.snapshot,self.meta)), 2)
        self.assertTrue(Path(first['failures']).is_file())

    def test_changed_file_still_fails_retry(self):
        (self.source/'DOKUMENT/sub/a.pdf').write_bytes(b'changed')
        first = copy_with_history(self.snapshot,self.meta, **self.args)
        second = copy_with_history(self.snapshot,self.meta, **self.args, retry_from=first['path'])
        self.assertEqual((second['files_requested'], second['files_copied'], second['files_failed']), (1,0,1))
        self.assertEqual(copy_totals(self.snapshot,self.meta)['fmt/14']['copies'], 1)
        self.assertIn('failed', {r['status'] for r in operation_history(self.snapshot,self.meta)})

    def test_tampered_failure_list_is_rejected(self):
        (self.source/'DOKUMENT/sub/a.pdf').unlink()
        first = copy_with_history(self.snapshot,self.meta, **self.args)
        Path(first['failures']).write_text('{}\n', encoding='utf-8')
        with self.assertRaises(engine.DocumentWorkbenchError):
            copy_with_history(self.snapshot,self.meta, **self.args, retry_from=first['path'])


class RetryGuiTests(unittest.TestCase):
    def test_retry_choice_survives_worker_finishing_during_dialog(self):
        from types import SimpleNamespace as NS
        from test_v030_a7_run_ui import method
        original = NS(copy_args={'destination':'out'})
        for finished in (False,True):
            with self.subTest(finished=finished):
                scheduled=[]
                obj=NS(_worker=original,_close_later=False,
                       _schedule_retry=scheduled.append)
                def choose(parent,value):
                    if finished:
                        parent._worker=None
                    return True
                request=method('noark5_document_workbench_v027_a6.py',
                               '_request_copy_retry',{'show_copy_result':choose})
                request(obj,{'path':'previous'})
                expected={'destination':'out','retry_from':'previous'}
                if finished:
                    self.assertEqual(scheduled,[expected])
                else:
                    self.assertEqual(obj._a16_retry_args,expected)
                    self.assertEqual(scheduled,[])


class ProfileTests(unittest.TestCase):
    def setUp(self):
        prior = importlib.import_module('test_v030_a10_output_location')
        self.write_job = prior.OutputLocationTests.write_job.__get__(self)
        prior.OutputLocationTests.setUp(self)
        self.settings = {'storage_layout_profile':'ikamr_standard','storage_layout_profile_selected':True}

    def test_ikamr_profile(self):
        target = self.root/'content/dokument_kopi'
        self.assertEqual(propose_output(self.snapshot,self.settings),target)
        self.assertFalse(target.exists())
        self.assertEqual(prepare_proposed_output(self.snapshot,target,self.settings),target)

    def test_flat_content_and_disabled_profile(self):
        self.write_job(self.root/'content')
        self.assertIsNone(propose_output(self.snapshot,self.settings))
        self.assertIsNone(propose_output(self.snapshot,{'storage_layout_profile':'none','storage_layout_profile_selected':True}))


class SurveyTests(unittest.TestCase):
    def test_metadata_only_does_not_scan_documents(self):
        import tempfile
        prior = importlib.import_module('test_v027_a59_resource_survey')
        with tempfile.TemporaryDirectory() as tmp:
            targets = prior.targets(Path(tmp), n=1, documents=False)
            scope = survey.Scope(None,targets,0,prior.Limits(),survey.CONDITIONAL)
            with patch.object(planning,'inspect_documents',side_effect=AssertionError('unexpected scan')):
                result = survey.survey(scope,targets,manual=True,require_documents=False)
            self.assertTrue(result.records[0].metadata_complete)
            self.assertFalse(result.records[0].documents_complete)

    def test_mixed_jobs_scan_documents_only_for_selected_job(self):
        import tempfile
        prior = importlib.import_module('test_v027_a59_resource_survey')
        with tempfile.TemporaryDirectory() as tmp:
            targets = prior.targets(Path(tmp), n=2)
            scope = survey.Scope(None,targets,0,prior.Limits(),survey.CONDITIONAL)
            with patch.object(planning,'inspect_documents', wraps=planning.inspect_documents) as scan:
                result = survey.survey(scope,targets,manual=True,
                                       document_job_ids={targets[1].job_id})
            self.assertEqual(scan.call_count,1)
            self.assertTrue(all(r.metadata_complete for r in result.records))
            self.assertFalse(result.records[0].documents_complete)
            self.assertTrue(result.records[1].documents_complete)

    def test_modes_are_distinct(self):
        self.assertEqual(tuple(key for key,_ in survey.START_CHOICES),
                         (survey.START_REVIEW,survey.START_AUTO,survey.START_DIRECT))


if __name__ == '__main__':
    unittest.main()
