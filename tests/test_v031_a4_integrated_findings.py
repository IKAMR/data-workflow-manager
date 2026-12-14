import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from hashlib import sha256

from app.validation_findings_v031_a4 import (
    ARKADE_ROUTES, XPATH_SOURCE, MANUAL_SOURCE, levels, context, summarize, summary_rows, save_existing)
from app.validation_presentation_v030_a2 import scoped_db
from app.validation_workspace_v030_a1 import Session, finding_page
from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index, load_review_events, finding_key


def row(source, test_id, severity='ERROR', **kw):
    return dict(source=source,test_id=test_id,severity=severity,message=kw.pop('message','Synthetic observation'),
                context=kw.pop('context',''),file='arkivstruktur.xml',lines=[3],source_ref='report.json',**kw)


class IntegratedFindingsTests(unittest.TestCase):
    def test_catalog_routes_and_namespace(self):
        root=Path(__file__).resolve().parents[1]
        catalog=json.loads((root/'config/noark5/external/arkade5_test_catalog.json').read_text(encoding='utf8'))
        self.assertEqual(set(ARKADE_ROUTES),{x['arkade_test_id'] for x in catalog['tests']})
        self.assertEqual(levels(row('Arkade 5','N5.32'),{},'5.0'),(8,9))
        self.assertEqual(levels(row('Arkade 5','N5.unknown'),{},'5.0'),(0,))
        self.assertEqual(levels(row('Other','N5.32'),{},'5.0'),(0,))
        self.assertEqual(levels(row(XPATH_SOURCE,'kdrs.c24'),{'kdrs.c24':[8]},'5.0'),(8,))
        self.assertEqual(levels(row('DWM avleveringskontroll','DWM-AVLEVERING-M052',metadata_id='M052'),{},'4.0'),(5,))
        self.assertEqual(levels(row('DWM avleveringskontroll','DWM-AVLEVERING-M052',metadata_id='M052'),{},''),(0,))

    def test_context_does_not_invent_source_mid_or_object(self):
        original=row('Arkade 5','N5.32')
        for version in ('3.1','4.0','5.0'):
            ctx=context(original,version,{})
            self.assertEqual(ctx['field_metadata_id'],'M218')
            self.assertIn('/v'+version+'/',ctx['schema_path'])
            self.assertEqual(ctx['source_metadata_id'],'')
        self.assertEqual(context(original,'',{})['field_metadata_id'],'')
        self.assertNotIn('object_id',original)
        self.assertNotIn('metadata_id',original)

    def test_counts_and_filtered_pages_same_scope(self):
        with tempfile.TemporaryDirectory() as td:
            db=Path(td)/'index.sqlite'
            rows=[row('Arkade 5','N5.32',archive_part_id='p1'),
                  row('Arkade 5','N5.32','WARNING',archive_part_id='p2'),
                  row(XPATH_SOURCE,'kdrs.c24',archive_part_id='p1'),
                  row(MANUAL_SOURCE,'MAN-synthetic','NOTE',archive_part_id='p1'),
                  row('Arkade 5','N5.63',archive_part_id='p1')]
            with closing(sqlite3.connect(db)) as conn,conn:
                conn.execute('CREATE TABLE findings (ordinal INTEGER,finding_key TEXT,severity TEXT,priority INTEGER,payload TEXT)')
                for i,r in enumerate(rows):conn.execute('INSERT INTO findings VALUES(?,?,?,?,?)',(i,str(i),r['severity'],i,json.dumps(r)))
            mapping={'kdrs.c24':[8]}
            reviews={'0':{'status':'requires_clarification'},'2':{'status':'context_documented'}}
            counts=summarize(db,'',{'p1','p2'},mapping,'5.0',reviews)
            self.assertEqual(counts[0]['total'],5)
            self.assertEqual(counts[8]['total'],3)
            self.assertEqual(counts[9]['total'],2)
            self.assertEqual(counts[0]['unrouted'],2)
            self.assertEqual(counts[8]['unresolved'],2)
            self.assertEqual(summarize(db,'p1',{'p1','p2'},mapping,'5.0',reviews)[8]['total'],2)
            page=scoped_db(db,'p1','all',{'p1','p2'},level=8,mapping=mapping,version='5.0',page_size=1)
            self.assertEqual(page['total'],2);self.assertEqual(len(page['rows']),1)
            self.assertEqual(scoped_db(db,'','warning',{'p1','p2'},level=9,mapping=mapping,version='5.0')['total'],1)
            self.assertEqual(len([r for r in summary_rows(counts)[0] if r.target==8]),1)

    def test_existing_paged_ledger_and_no_duplicate_finding(self):
        with tempfile.TemporaryDirectory() as td:
            work=Path(td)
            (work/'job.json').write_text(json.dumps({'file_type':'dwm-work-job','job_uid':'synthetic-id'}))
            report=work/'report.json';report.write_text('{}')
            digest=sha256(report.read_bytes()).hexdigest()
            original=row('Arkade 5','N5.32')
            snapshot={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1',
                'work_identity':{'job_uid':'synthetic-id'},'evidence_manifest':[{'kind':'dwm_depot','path':'report.json','sha256':digest}],
                'findings':[original],'findings_complete':True,'full_finding_count':1}
            meta=build_paged_index(work,snapshot)
            session=Session(SimpleNamespace(work=work),'report.json',digest,'5.0',[],0,{},qa_index=meta)
            page=finding_page(session,level=8)
            self.assertEqual(page['total'],1)
            self.assertEqual(finding_page(session,level=7)['total'],0)
            selected=page['rows'][0]
            user=SimpleNamespace(user_id='test',as_dict=lambda:{'user_id':'test'})
            event=save_existing(session,selected,status='requires_clarification',comment='Synthetic comment',
                                user=user,include_in_ks=True,include_in_depot=False)
            self.assertEqual(event['finding_key'],finding_key(original))
            self.assertEqual(finding_page(session,level=9)['rows'][0]['review_comment'],'Synthetic comment')
            self.assertEqual(len(load_review_events(work,meta)),1)
            self.assertEqual(meta['finding_count'],1)
            with self.assertRaises(ValueError):
                save_existing(session,dict(selected,message='changed'),status='requires_clarification',comment='Changed',
                              user=user,include_in_ks=True,include_in_depot=True)

    def test_native_level_filter_and_direct_review(self):
        import os, subprocess, sys
        try:
            import PySide6
        except ImportError:
            self.skipTest('PySide6 not installed')
        result=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--native'],
            cwd=Path(__file__).resolve().parents[1],
            env=dict(os.environ,QT_QPA_PLATFORM='offscreen',PYTHONFAULTHANDLER='1'),
            capture_output=True,timeout=60)
        self.assertEqual(result.returncode,0,result.stdout.decode(errors='replace')+result.stderr.decode(errors='replace'))


def native():
    import time
    from unittest.mock import patch
    from PySide6.QtWidgets import QApplication, QDialogButtonBox, QComboBox, QPlainTextEdit
    from PySide6.QtCore import QTimer
    from gui_qt.validation_workspace_v030_a1 import ValidationDialog
    from app import validation_workspace_v030_a1 as data
    app=QApplication([]);app.setQuitOnLastWindowClosed(False)
    with tempfile.TemporaryDirectory() as td:
        work=Path(td)
        (work/'job.json').write_text(json.dumps({'file_type':'dwm-work-job','job_uid':'synthetic-id'}))
        report=work/'report.json';report.write_text('{}')
        digest=sha256(report.read_bytes()).hexdigest()
        shot={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1',
              'work_identity':{'job_uid':'synthetic-id'},'evidence_manifest':[{'kind':'dwm_depot','path':'report.json','sha256':digest}],
              'findings':[row('Arkade 5','N5.32'),row('Arkade 5','N5.04')],
              'findings_complete':True,'full_finding_count':2}
        meta=build_paged_index(work,shot)
        session=Session(SimpleNamespace(work=work,report={},metadata={},parts=[],job_id='synthetic',job_name='synthetic'),
                        'report.json',digest,'5.0',[],0,{},qa_index=meta)
        def scope(*args,**kwargs):
            reviews=load_review_events(work,meta)
            return summary_rows(summarize(work/meta['index_relative_path'],'',set(),{},'5.0',reviews))
        def until(pred):
            deadline=time.monotonic()+15
            while not pred():
                app.processEvents()
                if time.monotonic()>deadline:raise AssertionError('Timeout')
                time.sleep(.005)
            app.processEvents()
        profile=SimpleNamespace(is_complete=True,user_id='test',name='Synthetic',username='test',email='test@example.invalid')
        with patch.object(data,'load_session',return_value=session),patch.object(data,'load_scope',side_effect=scope),patch('app.user_profile.load_user_profile',return_value=profile):
            d=ValidationDialog(work,'JOB-SYNTHETIC','Synthetic','synthetic-id');d.show()
            try:
                until(lambda:d.worker is None)
                d.levels.setCurrentRow(8);d.tabs.setCurrentIndex(1)
                until(lambda:d.worker is None)
                assert d.findings.topLevelItemCount()==1,d.status.text()
                d.findings.setCurrentItem(d.findings.topLevelItem(0))
                assert 'N5.32' in d.detail.toPlainText() and 'M218' in d.detail.toPlainText()
                assert d.review_finding_button.isEnabled()
                def fill_dialog():
                    modal=app.activeModalWidget()
                    if modal is None:raise AssertionError('No review dialog')
                    combo=modal.findChild(QComboBox)
                    combo.setCurrentIndex(combo.findData('context_documented'))
                    [comment]=[x for x in modal.findChildren(QPlainTextEdit) if not x.isReadOnly()]
                    comment.setPlainText('Synthetic confirmation')
                    modal.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Save).click()
                QTimer.singleShot(0,fill_dialog);d.review_finding_button.click()
                until(lambda:d.worker is None)
                assert len(load_review_events(work,meta))==1,d.status.text()
                d.levels.setCurrentRow(9);d.tabs.setCurrentIndex(1)
                until(lambda:d.worker is None)
                assert d.findings.topLevelItemCount()==1
                assert d.findings.topLevelItem(0).text(3)=='Kontekst dokumentert'
                d.find_all_levels.setChecked(True);until(lambda:d.worker is None)
                assert d.findings.topLevelItemCount()==2
            finally:
                if d.worker is not None:d.worker.wait();app.processEvents()
                d.reject()
    return 0


if __name__=='__main__':
    import sys
    if '--native' in sys.argv:
        sys.exit(native())
