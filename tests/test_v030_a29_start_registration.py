"""The actual shared-start wrapper must not invalidate its own Save As."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import patch
import ast
import json

from app import run_planning_v027_a58 as p, resource_survey_v027_a59 as survey
from app.work_registration_v030_a26 import (
    Candidate, establish_registration, selected_work_row, verified_saved_registration)
from gui_qt import run_planning_v027_a58 as planner
from gui_qt import start_registration_v030_a29 as start
from gui_qt.detail_integration_v027_a48 import extend_main


class StartTests(TestCase):
    def setUp(self):
        self.events = []
        self.target = p.Target('JOB-001', 'uid-1', 'Synthetic', 'source', 'work',
                               'Klar', 0, 0., ('metadata_inventory', p.A270))
        self.path = None
        self.rows = (self.target,)
        self.warnings = []
        test = self

        class Base:
            def _a11_open_operation_results(self, *a, **kw): pass
            def _start_worker(self, jobs, **kw):
                if self._review_preflight(tuple(j[0] for j in jobs)) is not None:
                    test.events.append(('worker', tuple(jobs)))
            def _review_preflight(self, jobs, **kw):
                test.events.append(('preflight', jobs))
                return set() if getattr(self, 'preflight_ok', True) else None
        self.w = extend_main(Base)()
        self.w._a58_installed = True
        self.w._basic_active = True
        self.w._active_id = 'JOB-001'
        self.w.api = NS(settings={}, planning_targets=lambda:(self.path,self.rows),
                        workspace=lambda:NS(job_list_path=self.path), running=False)
        self.jobs = [('JOB-001',False,False)]

    def planner(self, window, jobs):
        self.events.append(('survey', self.path))
        shot = survey.scope(window.api)
        window._a58_approved = (shot.path, shot.targets, shot.limits, shot.policy)
        return True

    def execute(self, save, approve=None):
        with patch.object(start, 'choose_joblist', side_effect=save), \
             patch.object(planner, 'before_start', side_effect=approve or self.planner), \
             patch.object(start, 'offer_reinspection', return_value=False), \
             patch.object(planner, '_warning', side_effect=lambda w, e:self.warnings.append(str(e))):
            self.w._start_worker(self.jobs)
        self.assertFalse(self.w._a29_save_checked)
        self.assertFalse(self.w._a3_run_without_joblist)
        self.assertFalse(self.w._a59_start_pending)
        self.assertIsNone(self.w._a58_approved)

    def test_first_save_precedes_survey_and_preflight(self):
        def save(w):
            self.events.append('save')
            self.path = 'new.n5jobs'
            return True
        self.execute(save)
        self.assertEqual(self.events, ['save', ('survey','new.n5jobs'),
            ('preflight',('JOB-001',)), ('worker',tuple(self.jobs))])
        self.assertEqual(self.warnings, [])

    def test_no_save_runs_once_unsaved(self):
        def save(w):
            w._a3_run_without_joblist = True
            return True
        self.execute(save)
        self.assertEqual(self.events[-1], ('worker',tuple(self.jobs)))

    def test_cancel_save_and_cancel_plan(self):
        self.execute(lambda w:False)
        self.assertEqual(self.events, [])
        self.execute(lambda w:True, approve=lambda w, j:False)
        self.assertEqual(self.events, [])

    def test_existing_list_and_batch_keeps_exact_targets(self):
        self.path = 'existing.n5jobs'
        self.rows += (replace(self.target,job_id='JOB-002',uid='uid-2',work='work2'),)
        self.jobs.append(('JOB-002',False,False))
        self.execute(lambda w:True)
        self.assertEqual(self.events[-1], ('worker',tuple(self.jobs)))

    def test_changed_source_work_plan_identity_or_selection_blocks(self):
        for field,value,expected in (
            ('source','other','Source-sti'), ('work','other','Work-sti'),
            ('operations',('other',),'kjøreplan'), ('uid','other','jobbidentiteten')):
            with self.subTest(field=field):
                self.path = None
                self.rows = (self.target,)
                self.warnings.clear()
                def save(w):
                    self.path = 'new.n5jobs'
                    self.rows = (replace(self.target, **{field:value}),)
                    return True
                self.execute(save)
                self.assertIn(expected, self.warnings[0])
                self.assertEqual(self.events, [])
        self.path = None
        self.rows = (self.target,)
        def switch(w):
            w._active_id = 'JOB-002'
            return True
        self.execute(switch)
        self.assertIn('Aktiv jobb',self.warnings[-1])

    def test_preflight_still_mandatory_and_changed_work_explained(self):
        self.w.preflight_ok = False
        self.execute(lambda w:True)
        self.assertFalse(any(e[0]=='worker' for e in self.events))
        self.w.preflight_ok = True
        def changed(w,jobs):
            self.planner(w,jobs)
            self.rows = (replace(self.target,work='new-work'),)
            return True
        self.execute(lambda w:True,approve=changed)
        self.assertIn('Work-sti', self.warnings[-1])
        self.assertNotIn('Source-sti', self.warnings[-1])
        self.assertFalse(any(e[0]=='worker' for e in self.events))

    def test_retry_after_changed_work_requires_new_approval_and_preflight(self):
        self.path = 'existing.n5jobs'
        calls=[]
        def plan(w, jobs):
            self.planner(w,jobs)
            calls.append(1)
            if len(calls)==1:
                self.rows=(replace(self.target,work='other-work'),)
            return True
        with patch.object(start,'choose_joblist',return_value=True), \
             patch.object(start,'offer_reinspection',return_value=True), \
             patch.object(planner,'before_start',side_effect=plan):
            self.w._start_worker(self.jobs)
        self.assertEqual(len(calls),2)
        self.assertEqual(sum(e[0]=='preflight' for e in self.events),2)
        self.assertEqual(sum(e[0]=='worker' for e in self.events),1)

    def test_nested_start_during_save_is_ignored(self):
        def save(w):
            w._start_worker(self.jobs)
            return True
        self.execute(save)
        self.assertEqual(sum(e[0]=='worker' for e in self.events),1)

    def test_draft_binding_requires_the_original_object_and_work_reference(self):
        job = NS(job_uid='uid-1')
        before = replace(self.target,uid=f'draft:{id(job)}')
        self.w._a58_approved = (None,(before,),planner.from_settings({}),survey.auto_policy({}))
        self.w.api._require_job = lambda jid:job
        self.w.api._work_references = {'JOB-001':Path('work/job.json')}
        self.assertTrue(planner.still_approved(self.w))
        self.w.api._require_job = lambda jid:NS(job_uid='uid-1')
        self.assertFalse(planner.still_approved(self.w))

    def test_quick_metadata_plan_is_permitted_but_missing_or_blocked_not(self):
        src = Path(planner.__file__).read_text(encoding='utf-8')
        fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n,ast.FunctionDef) and n.name=='permitted')
        ns = {'START_DIRECT':survey.START_DIRECT}
        exec(compile(ast.Module(body=[fn],type_ignores=[]),'<permitted>','exec'),ns)
        dlg = NS(selected=lambda:(self.target,), confirming=False, pending=None,
                 candidate=lambda action:{'JOB-001':self.target.operations},
                 phase='', missing=lambda ids:(), cap=lambda ids:NS(blocked=()),
                 start_mode=survey.START_REVIEW, starting=True, survey_complete=False,
                 worker=None)
        self.assertTrue(ns['permitted'](dlg,'with'))
        dlg.missing=lambda ids:('A280',)
        self.assertFalse(ns['permitted'](dlg,'with'))
        dlg.missing=lambda ids:()
        dlg.cap=lambda ids:NS(blocked=('disk',))
        self.assertFalse(ns['permitted'](dlg,'with'))


class WorkTests(TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.source=self.root/'source';self.source.mkdir()
        self.work=self.root/'a02';self.work.mkdir()
        self.original=self.root/'info.xml';self.original.write_text('<synthetic/>',encoding='utf-8')
        self.t=p.Target('JOB-001','draft:1','Synthetic',str(self.source),str(self.work),'Klar',0,0.,('metadata_inventory',))
        self.rows=(Candidate(self.root/'a01','Annen Source','Velg annen Work'),
                   Candidate(self.work,'Eksisterende, uverifisert jobbgrunnlag','Undersøk jobbliste'),
                   Candidate(self.root/'a03','Neste ledige','Opprett og velg'))

    def test_active_registration_keeps_a02_not_a03(self):
        args=(self.rows,self.source,self.work,(self.t,),self.t.job_id)
        rows,selected=selected_work_row(*args,(str(self.source),str(self.work),'same_job'))
        self.assertEqual(selected,1)
        self.assertIn('registrering pågår',rows[1].status)
        self.assertEqual(rows[1].action,'Allerede valgt')
        self.assertEqual(rows[0],self.rows[0]);self.assertEqual(rows[2],self.rows[2])
        self.assertEqual(selected_work_row(*args)[0],self.rows)
        foreign=replace(self.rows[1],action='Velg annen Work')
        self.assertEqual(selected_work_row((self.rows[0],foreign),*args[1:],
            (str(self.source),str(self.work),'same_job'))[0][1],foreign)

    def test_saved_metadata_registration_proof_and_manifest(self):
        import hashlib
        establish_registration(self.source,self.work,self.original)
        folder=self.work/'metadata'/'source_evidence'/'info-0123456789abcdef'
        copy=folder/'source'/'info.xml';copy.parent.mkdir(parents=True)
        copy.write_bytes(self.original.read_bytes())
        sha=hashlib.sha256(copy.read_bytes()).hexdigest()
        (folder/'manifest.json').write_text(json.dumps(dict(job_id='JOB-001',
            preservation_status='preserved', evidence_import_id=folder.name,
            original_path=str(self.original), sha256=sha,
            preserved_file=str(copy.relative_to(self.work)))),encoding='utf-8')
        (self.work/'metadata'/'depot_metadata.json').write_text(json.dumps(
            {'source_imports':[{'sha256':sha,'path':str(self.original)}]}),encoding='utf-8')
        (self.work/'jobblister').mkdir()
        (self.work/'jobblister'/'test.n5jobs').write_text('{}')
        self.assertTrue(verified_saved_registration(self.work,self.source,'JOB-001'))
        self.assertFalse(verified_saved_registration(self.work,self.source,'JOB-002'))
        # Model a Windows short/long path discrepancy independently of the
        # actual host's temporary path spelling.
        manifest_file = folder/'manifest.json'
        stored_file = self.work/'metadata'/'depot_metadata.json'
        manifest, stored = json.loads(manifest_file.read_text(encoding='utf-8')), json.loads(stored_file.read_text(encoding='utf-8'))
        alias = self.root/'INFO~1.XML'
        canonical = self.original.resolve(strict=True)
        resolve = type(alias).resolve
        def alias_resolve(path, *args, **kwargs):
            return canonical if path == alias else resolve(path,*args,**kwargs)
        manifest['original_path'] = stored['source_imports'][0]['path'] = str(alias)
        manifest_file.write_text(json.dumps(manifest), encoding='utf-8')
        stored_file.write_text(json.dumps(stored), encoding='utf-8')
        with patch.object(type(alias), 'resolve', alias_resolve):
            self.assertTrue(verified_saved_registration(self.work,self.source,'JOB-001'))
            foreign = self.root/'foreign.xml'
            foreign.write_bytes(self.original.read_bytes())
            manifest['original_path'] = str(foreign)
            manifest_file.write_text(json.dumps(manifest), encoding='utf-8')
            self.assertFalse(verified_saved_registration(self.work,self.source,'JOB-001'))
        manifest['original_path'] = stored['source_imports'][0]['path'] = str(self.original)
        manifest_file.write_text(json.dumps(manifest), encoding='utf-8')
        stored_file.write_text(json.dumps(stored), encoding='utf-8')
        (self.work/'reports').mkdir()
        self.assertFalse(verified_saved_registration(self.work,self.source,'JOB-001'))
        (self.work/'reports').rmdir()
        copy.write_bytes(b'changed')
        self.assertFalse(verified_saved_registration(self.work,self.source,'JOB-001'))


class RootProofTests(TestCase):
    def test_unrelated_root_change_is_not_changed_xml_or_documents(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)/'source';root.mkdir()
            work=Path(tmp)/'work';work.mkdir()
            (root/'arkivstruktur.xml').write_text('<xml/>')
            (root/'DOKUMENTER').mkdir()
            (root/'DOKUMENTER'/'test.txt').write_text('test')
            t=p.Target('JOB-001','uid','Synthetic',str(root),str(work),'Klar',0,0.,(p.A270,p.A280))
            metadata=[]; docs=[]
            inv=p.inspect_metadata(t,observe=lambda rel,sig:metadata.append((rel,sig)))
            self.assertFalse(inv.metadata_error,inv.metadata_error)
            inv=p.inspect_documents(inv,observe=lambda rel,sig:docs.append((rel,sig)))
            self.assertFalse(inv.document_error,inv.document_error)
            (root/'unrelated').mkdir()
            self.assertTrue(survey.verify_proof(t,tuple(metadata)))
            self.assertTrue(survey.verify_proof(t,tuple(docs)))
            (root/'loependejournal.xml').write_text('<new/>')
            self.assertFalse(survey.verify_proof(t,tuple(metadata)))
            self.assertTrue(survey.verify_proof(t,tuple(docs)))
            (root/'DOKUMENTER'/'added.txt').write_text('new')
            self.assertFalse(survey.verify_proof(t,tuple(docs)))
