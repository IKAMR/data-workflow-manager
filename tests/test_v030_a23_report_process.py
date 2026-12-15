"""Synthetic A23 integration: frozen recipient files, history and explicit decisions."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json

from noark5_workflow.reporting import report_process_v030_a23 as process
from noark5_workflow.reporting import professional_report_v027_a32 as professional
from noark5_workflow.reporting.qa_paged_review_v023_a12 import review_page
from noark5_workflow.analysis.depot_annotations import record_depot_annotation, load_depot_annotations
from noark5_workflow.core import atomic_publish_v030_a26 as atomic
from test_v030_a26_atomic_publish import windows_error
from noark5_workflow.analysis.depot_assessment import record_depot_assessment,load_depot_assessment
from noark5_workflow.core.identity import UserIdentity

class ProcessTests(TestCase):
    def setUp(self):
        from test_v023_a13_complete_report import CompleteReportTests
        fixture=CompleteReportTests('test_603_findings_both_reports_and_all_html_pages')
        fixture.setUp();self.addCleanup(fixture.doCleanups)
        fixture.prepare(5,4);self.f=fixture
        self.work,self.snapshot,self.index=fixture.work,fixture.snapshot,fixture.index
        self.report=self.work/self.index['depot_report_relative']
        self.user=UserIdentity('test-user','tester','Test reviewer','')
        p=patch.object(professional,'_checklist_rows',return_value=[]);p.start();self.addCleanup(p.stop)
    def prepare(self,scope='ks',ks=(),depot=(),**kwargs):
        cat=professional.load_catalog(self.work,self.snapshot,self.index)
        p=process.prepare_report(self.work,self.snapshot,self.index,self.f.target,
            selection=professional.Selection(cat.revision,ks,depot),recipient=scope,page_rows=3,**kwargs)
        self.addCleanup(lambda: p.close() if p.stage.exists() else None)
        return p
    def note(self,text):
        return record_depot_annotation(self.report,annotation_type='note',text=text,user=self.user,view_id='total')
    def test_preview_exact_bytes_and_recipient_isolation(self):
        rows=review_page(self.work,self.index)['rows']
        for row,scope,comment in ((rows[0],'ks','KS-N5.15-<safe>'),(rows[1],'depot','PRIVATE-DEPOT')):
            self.f.events.append({'job_uid':self.index['job_uid'],'depot_report_sha256':self.index['depot_sha256'],
            'finding_key':row['finding_key'],'status':'requires_clarification','comment':comment,
            'include_in_ks':scope=='ks','include_in_depot':scope=='depot','author':{'display_name':'Test'},
            'created_utc':'2026-12-12T00:00:00Z'})
        ks=self.note('KS-OBJEKTMERKNAD');dep=self.note('PRIVATE-DEPOT-NOTE')
        p=self.prepare(ks=('annotation:'+ks['annotation_id'],),depot=('annotation:'+dep['annotation_id'],),depot_name='Test depot <1>')
        self.assertFalse(p.target.exists())
        self.assertGreater(len(list(p.folder.glob('ks-detaljer/*.html'))),1)
        self.assertFalse(any(s.startswith('depot-') for s in p.files))
        self.assertNotIn('rapportgrunnlag.json',p.files)
        all_text=''.join((p.folder/s).read_text(encoding='utf-8-sig') for s in p.files)
        self.assertIn('KS-N5.15-&lt;safe&gt;',all_text)
        self.assertIn('KS-OBJEKTMERKNAD',all_text)
        self.assertNotIn('PRIVATE-DEPOT',all_text)
        self.assertIn('Test depot &lt;1&gt;',all_text)
        before={s:(p.folder/s).read_bytes() for s in p.files}
        target=p.publish()
        self.assertEqual(before,{s:(target/s).read_bytes() for s in p.files})
        self.assertFalse(json.loads((target/'evidensmanifest.json').read_text())['automatic_approval'])
    def test_stale_ledger_rejected_after_preview(self):
        p=self.prepare();self.note('new')
        with self.assertRaises(ValueError):p.publish()
        self.assertFalse(p.target.exists())
    def test_modified_preview_rejected(self):
        p=self.prepare();(p.folder/p.entry).write_text('modified')
        with self.assertRaises(ValueError):p.publish()
        self.assertFalse(p.target.exists())
    def test_full_internal_preserved_and_recipient_explicit(self):
        p=self.prepare('internal')
        self.assertIn('index.html',p.files)
        self.assertIn('ks-rapport-utkast.html',p.files)
        self.assertIn('depot-rapport-utkast.html',p.files)
        self.assertIn('rapportgrunnlag.json',p.files)
        p.publish()
    def test_annotation_replace_retries_without_duplicate(self):
        first=self.note('first')
        path=self.report.with_name('depot_annotations.json')
        original=path.read_bytes()
        replace=Path.replace
        attempts=[]
        def transient(source,target):
            if source.name.startswith('.depot-annotations-'):
                attempts.append(source)
                self.assertEqual(path.read_bytes(),original)
                if len(attempts)<=2:
                    raise windows_error(5)
            return replace(source,target)
        with patch.object(Path,'replace',transient):
            second=self.note('second')
        self.assertGreaterEqual(len(attempts),3)
        self.assertLessEqual(len(attempts),len(atomic._RETRY_DELAYS)+1)
        self.assertEqual([r['annotation_id'] for r in load_depot_annotations(self.report)['annotations']],
                         [first['annotation_id'],second['annotation_id']])
        self.assertFalse(list(path.parent.glob('.depot-annotations-*.tmp')))

    def test_annotation_permanent_lock_preserves_ledger(self):
        self.note('first')
        path=self.report.with_name('depot_annotations.json')
        original=path.read_bytes()
        with patch.object(Path,'replace',side_effect=windows_error(5)) as replace, patch.object(atomic,'sleep'):
            with self.assertRaises(PermissionError):
                self.note('second')
        self.assertEqual(replace.call_count,len(atomic._RETRY_DELAYS)+1)
        self.assertEqual(path.read_bytes(),original)
        self.assertFalse(list(path.parent.glob('.depot-annotations-*.tmp')))

    def test_annotation_retry_refuses_changed_ledger(self):
        self.note('first')
        path=self.report.with_name('depot_annotations.json')
        concurrent=json.loads(path.read_text(encoding='utf-8'))
        concurrent['annotations'][0]['text']='competing edit'
        def change(_):
            path.write_text(json.dumps(concurrent),encoding='utf-8')
        with patch.object(Path,'replace',side_effect=windows_error(5)) as replace, patch.object(atomic,'sleep',side_effect=change):
            with self.assertRaisesRegex(ValueError,'endret under lagring'):
                self.note('second')
        self.assertEqual(replace.call_count,1)
        self.assertEqual(load_depot_annotations(self.report),concurrent)
        self.assertFalse(list(path.parent.glob('.depot-annotations-*.tmp')))

    def test_large_professional_register_paginates_without_omission(self):
        ids=tuple('annotation:'+self.note('synthetic row '+str(i))['annotation_id'] for i in range(102))
        p=self.prepare(ks=ids)
        pages=sorted(p.folder.glob('ks-faglige-sider/*.html'))
        self.assertEqual(len(pages),2)
        data=(p.folder/'ks-faglige-vurderinger.jsonl').read_text(encoding='utf-8').splitlines()
        self.assertEqual(len(data),102)
        self.assertEqual({json.loads(row)['id'] for row in data},set(ids))
        self.assertTrue(all(page.relative_to(p.folder).as_posix() in p.files for page in pages))
        self.assertFalse(any(k.startswith('depot-') for k in p.files))
        p.publish()
    def test_cancel_no_stage(self):
        with self.assertRaises(ValueError):self.prepare(cancelled=lambda:True)
        self.assertFalse(list(self.f.parent.glob('.dwm-a23-private-*')))
    def test_existing_target_no_overwrite(self):
        p=self.prepare();p.target.mkdir();(p.target/'keep').write_text('keep')
        with self.assertRaises(FileExistsError):p.publish()
        self.assertEqual((p.target/'keep').read_text(),'keep')
    def test_both_publications_retry_transient_windows_lock(self):
        rename=Path.rename
        attempts={'a32':0,'a23':0}
        def transient(source,target):
            if source.name=='complete' and source.parent.name.startswith('.dwm-a32-'):
                key='a32'
            elif source.parent.name.startswith('.dwm-a23-private-'):
                key='a23'
            else:
                return rename(source,target)
            attempts[key]+=1
            if attempts[key]<=2:
                raise windows_error(5 if attempts[key]==1 else 32)
            return rename(source,target)
        with patch.object(Path,'rename',transient):
            p=self.prepare()
            before={s:(p.folder/s).read_bytes() for s in p.files}
            target=p.publish()
        self.assertTrue(all(3<=n<=len(atomic._RETRY_DELAYS)+1 for n in attempts.values()))
        self.assertEqual(before,{s:(target/s).read_bytes() for s in p.files})
        self.assertTrue(p.published)
        self.assertFalse(list(p.stage.glob('.dwm-a32-*')))

    def test_a32_retry_rechecks_cancel(self):
        rename=Path.rename
        attempts=[]
        def transient(source,target):
            if source.name=='complete' and source.parent.name.startswith('.dwm-a32-'):
                attempts.append(source)
                raise windows_error(5)
            return rename(source,target)
        with patch.object(Path,'rename',transient), patch.object(atomic,'sleep'):
            with self.assertRaisesRegex(ValueError,'avbrutt'):
                self.prepare(cancelled=lambda: bool(attempts))
        self.assertEqual(len(attempts),1)
        self.assertFalse(self.f.target.exists())
        self.assertFalse(list(self.f.parent.glob('.dwm-a23-private-*')))

    def test_a32_retry_rechecks_catalog_revision(self):
        rename=Path.rename
        attempts=[]
        def transient(source,target):
            if source.name=='complete' and source.parent.name.startswith('.dwm-a32-'):
                attempts.append(source)
                raise windows_error(5)
            return rename(source,target)
        with patch.object(Path,'rename',transient), patch.object(atomic,'sleep',
                side_effect=lambda _: self.note('new during retry')):
            with self.assertRaisesRegex(professional.ProfessionalReportError,'endret'):
                self.prepare()
        self.assertEqual(len(attempts),1)
        self.assertFalse(self.f.target.exists())
        self.assertFalse(list(self.f.parent.glob('.dwm-a23-private-*')))

    def test_a23_retry_preserves_target_created_during_wait(self):
        p=self.prepare()
        def competing_target(_):
            p.target.mkdir()
            (p.target/'keep').write_text('keep')
        with patch.object(Path,'rename',side_effect=windows_error(5)) as rename, \
             patch.object(atomic,'sleep',side_effect=competing_target):
            with self.assertRaises(FileExistsError):
                p.publish()
        self.assertEqual(rename.call_count,1)
        self.assertFalse(p.published)
        self.assertEqual((p.target/'keep').read_text(),'keep')
        self.assertTrue(p.folder.is_dir())

    def test_a23_retry_rechecks_preview_and_cancel(self):
        p=self.prepare()
        with patch.object(Path,'rename',side_effect=windows_error(5)) as rename, \
             patch.object(atomic,'sleep',side_effect=lambda _: (p.folder/p.entry).write_text('changed')):
            with self.assertRaisesRegex(ValueError,'endret'):
                p.publish()
        self.assertEqual(rename.call_count,1)
        self.assertFalse(p.published)
        self.assertFalse(p.target.exists())
        p2=self.prepare()
        with patch.object(Path,'rename',side_effect=windows_error(5)) as rename, \
             patch.object(atomic,'sleep'):
            with self.assertRaisesRegex(ValueError,'avbrutt'):
                p2.publish(cancelled=lambda: bool(rename.call_count))
        self.assertEqual(rename.call_count,1)
        self.assertFalse(p2.published)
        self.assertFalse(p2.target.exists())

    def test_a23_permanent_lock_preserves_preview(self):
        p=self.prepare()
        with patch.object(Path,'rename',side_effect=windows_error(5)) as rename, \
             patch.object(atomic,'sleep'):
            with self.assertRaises(PermissionError):
                p.publish()
        self.assertEqual(rename.call_count,len(atomic._RETRY_DELAYS)+1)
        self.assertFalse(p.published)
        self.assertFalse(p.target.exists())
        self.assertEqual(process._inventory(p.folder),p.files)

    def test_owner_exchange_is_report_bound_and_no_approval(self):
        args=dict(party='Test archive owner',journal_reference='TEST-1',document_date='2026-12-12',user=self.user)
        with self.assertRaises(ValueError):
            process.record_owner_exchange(self.work,self.snapshot,self.index,kind='answer',text='Svar',question_id='unknown',**args)
        question=process.record_owner_exchange(self.work,self.snapshot,self.index,kind='question',text='Testspørsmål',**args)
        answer=process.record_owner_exchange(self.work,self.snapshot,self.index,kind='answer',text='Mottatt svar',question_id=question['annotation_id'],**args)
        self.assertEqual(len(process.owner_questions(self.work,self.snapshot,self.index)),1)
        cat=professional.load_catalog(self.work,self.snapshot,self.index)
        row=next(r for r in cat.rows if r['id']=='annotation:'+answer['annotation_id'])
        self.assertEqual(row['family'],'Arkiveiers innholdskontroll')
        self.assertEqual(row['evidence']['owner_exchange']['question_id'],question['annotation_id'])
        self.assertFalse(self.report.with_name('depot_assessment.json').exists())

class DecisionTests(TestCase):
    def test_formal_decision_and_history_without_technical_change(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'depot_validation_report.json'
            path.write_text(json.dumps({'report_type':'noark5_depot_validation','assessment':{},'technical_validation':{'status':'ok'}}))
            digest=professional.complete._hash_file(path)
            user=UserIdentity('test-user','tester','Tester','')
            args=dict(report_path=path,status='accepted_with_deviation',reason='Begrunnelse',user=user,render_html=False,
                      expected_report_sha256=digest)
            formal=dict(outcome='conditional',authority='Testmyndighet',journal_reference='TEST-2',conditions='')
            with self.assertRaises(ValueError):record_depot_assessment(**args,formal_decision=formal)
            self.assertIsNone(load_depot_assessment(path))
            formal['conditions']='Testvilkår'
            result=record_depot_assessment(**args,formal_decision=formal)
            self.assertEqual(result['assessment']['formal_decision'],formal)
            record_depot_assessment(**args)
            saved=load_depot_assessment(path)
            self.assertEqual(len(saved['history']),2)
            self.assertEqual(saved['history'][0]['formal_decision'],formal)
            self.assertNotIn('formal_decision',saved['current'])
            self.assertEqual(professional.complete._hash_file(path),digest)
            with self.assertRaises(ValueError):record_depot_assessment(**{**args,'expected_report_sha256':'0'*64},formal_decision=formal)
    def test_target_suggestion(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);work=root/'Work';work.mkdir();reports=root/'Reports';reports.mkdir()
            # Windows may expose the same directory via an 8.3 alias in TMP.
            # Compare actual filesystem identity, not the path spelling.
            self.assertTrue(process.report_target_suggestion(work).samefile(reports))
