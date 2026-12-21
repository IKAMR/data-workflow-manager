import hashlib
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app.document_index_v027_a29 import (map_attested_xml, match_inventory_ref,
    finish_reconciliation, reference_page, reference_counts, observation_fields)
from app.document_scope_v027_a29 import reference_key, reference_issue


class ReferenceDiagnosticsTests(unittest.TestCase):
    def test_classification(self):
        for value,count,category in [
            (r'C:\mappeområde\dokumenter\a.pdf',1,'absolute'),
            (r'\\server\documents\a.pdf',1,'absolute'),
            ('/dokumenter/a.pdf',1,'absolute'),
            ('C:dokumenter/a.pdf',1,'drive_relative'),
            ('dokumenter/../a.pdf',1,'traversal'),
            ('a.pdf',1,'outside_scope'),('',0,'missing'),
            ('dokumenter/a.pdf',2,'multiple'),('dokumenter//a.pdf',1,'invalid'),
            ('./dokumenter/a.pdf',1,'')]:
            with self.subTest(value=value,count=count):
                self.assertEqual(reference_issue(value,count),category)

    def test_details_and_scope(self):
        with tempfile.TemporaryDirectory() as td:
            xml,db=Path(td)/'arkivstruktur.xml',Path(td)/'data.sqlite'
            xml.write_text('''<arkiv><arkivdel><systemID>p1</systemID><dokumentbeskrivelse><systemID>b1</systemID>
<dokumentobjekt><systemID>d1</systemID><referanseDokumentfil>C:\\test\\dokumenter\\a.pdf</referanseDokumentfil></dokumentobjekt>
<dokumentobjekt><systemID>d2</systemID><referanseDokumentfil>dokumenter/missing.pdf</referanseDokumentfil></dokumentobjekt>
<dokumentobjekt><systemID>d3</systemID><referanseDokumentfil>dokumenter/missing.pdf</referanseDokumentfil></dokumentobjekt>
<dokumentobjekt><systemID>d4</systemID><referanseDokumentfil>dokumenter/found.pdf</referanseDokumentfil></dokumentobjekt>
<dokumentobjekt><systemID>d5</systemID><referanseDokumentfil>dokumenter/found.pdf</referanseDokumentfil></dokumentobjekt>
<dokumentobjekt><systemID>d6</systemID><referanseDokumentfil>dokumenter/ok.pdf</referanseDokumentfil></dokumentobjekt>
</dokumentbeskrivelse></arkivdel><arkivdel><systemID>p2</systemID><dokumentbeskrivelse><systemID>b2</systemID>
<dokumentobjekt><systemID>d7</systemID></dokumentobjekt>
</dokumentbeskrivelse></arkivdel></arkiv>''',encoding='utf-8')
            digest=hashlib.sha256(xml.read_bytes()).hexdigest()
            with closing(sqlite3.connect(db)) as conn:
                mapping=map_attested_xml(conn,xml,digest)
                match_inventory_ref(conn,reference_key('dokumenter/found.pdf'))
                match_inventory_ref(conn,reference_key('dokumenter/ok.pdf'))
                result=finish_reconciliation(conn,mapping,2)
                conn.commit()
            self.assertEqual(result['missing_references'],1)
            self.assertEqual(result['reference_counts'],{'absolute':1,'missing_file':2,'shared':2,'missing':1})
            self.assertEqual(reference_counts(db,'p2'),{'missing':1})
            total,rows=reference_page(db,'p1','missing_file',0,1)
            self.assertEqual(total,2);self.assertEqual(rows[0]['object_id'],'d2')
            self.assertEqual(reference_page(db,'p1','missing_file',1,1)[1][0]['object_id'],'d3')
            total,rows=reference_page(db,'p1','absolute')
            self.assertEqual(total,1);self.assertEqual(rows[0]['description_id'],'b1')
            self.assertEqual(rows[0]['line'],2)
            message,context=observation_fields(rows[0],{'index_sha256':'a'*64})
            self.assertIn('Absolutt',message);self.assertIn('d1',context);self.assertIn('b1',context)
            self.assertEqual(hashlib.sha256(xml.read_bytes()).hexdigest(),digest)

    def test_overview_keeps_observations_and_zero_counts(self):
        from app.validation_presentation_v030_a2 import overview_rows
        from app.validation_workspace_v030_a1 import Row
        rows=[Row('Dokumentreferanser (A29)','Hardkodet sti','1','Lagret','review'),
              Row('Dokumentreferanser (A29)','Ubrukbar','0','Lagret','ok')]
        for level in (0,8,9):
            self.assertEqual(overview_rows(rows,level),rows)

    def test_existing_manual_ledger(self):
        import json
        from app.ks_workshop_v022_a12 import save_observation
        from noark5_workflow.reporting.qa_workflow_v022_a3 import manual_findings
        from app.ks_workshop_v022_a12 import ReviewActor
        with tempfile.TemporaryDirectory() as td:
            work=Path(td)
            (work/'job.json').write_text(json.dumps({'job_uid':'synthetic-uid'}))
            (work/'noark5_evidence').mkdir()
            report=work/'report.json';report.write_text('{}')
            sha=hashlib.sha256(report.read_bytes()).hexdigest()
            snapshot={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1','work_identity':{'job_uid':'synthetic-uid'},'dwm_report_source':'report.json',
                      'evidence_manifest':[{'kind':'dwm_depot','path':'report.json','sha256':sha}]}
            row={'id':1,'category':'absolute','reference':'C:/test/dokumenter/a.pdf','truncated':0,
                 'line':5,'part_id':'p1','description_id':'b1','object_id':'d1'}
            msg,ctx=observation_fields(row,{'index_sha256':'a'*64})
            save_observation(work,snapshot,severity='NOTE',message=msg+'Testkommentar',context=ctx,
                             file='arkivstruktur.xml',user=ReviewActor('u','Test','test','test@example.invalid'))
            found=manual_findings(work,snapshot)
            self.assertEqual(len(found),1)
            self.assertIn('Testkommentar',found[0]['message'])
            self.assertIn('d1',found[0]['context'])
            self.assertEqual(report.read_text(),'{}')

    def test_native_dialog_filters_and_selection(self):
        import os, subprocess, sys
        code = """
import sqlite3,tempfile
from pathlib import Path
from PySide6.QtWidgets import QApplication
from gui_qt.document_references_v031_a3 import ReferenceDialog
app=QApplication([])
with tempfile.TemporaryDirectory() as td:
    db=Path(td)/'ref.sqlite'
    from contextlib import closing
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute('CREATE TABLE reference_diagnostics (id INTEGER PRIMARY KEY, part_id TEXT, object_id TEXT, description_id TEXT, line INTEGER, reference TEXT, reference_count INTEGER, truncated INTEGER, rel TEXT, category TEXT)')
        conn.execute("INSERT INTO reference_diagnostics VALUES (1,'p','d','b',8,'C:/test/a.pdf',1,0,'','absolute')")
    dialog=ReferenceDialog(None,None,'p',{},db)
    dialog.show();app.processEvents()
    assert dialog.table.topLevelItemCount()==1
    assert dialog.register.isEnabled()
    assert 'Dokumentobjekt: d' in dialog.detail.toPlainText()
    dialog.category.setCurrentIndex(dialog.category.findData('missing'))
    assert not dialog.register.isEnabled()
    assert dialog.table.topLevelItemCount()==0
    dialog.close();app.processEvents()
"""
        try:
            import PySide6
        except ImportError:
            self.skipTest('PySide6 not installed')
        result=subprocess.run([sys.executable,'-c',code],cwd=Path(__file__).resolve().parents[1],
                              env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),capture_output=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
