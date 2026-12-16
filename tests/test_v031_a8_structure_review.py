import hashlib
import ast
from importlib.util import find_spec
from pathlib import Path
import unittest
from unittest.mock import patch
from app import structure_review_v031_a8 as model
from app.validation_workspace_v030_a1 import Session
from tests import test_v027_a5_noark_objects as fixture
from app.individual_analysis_v027_a46 import AnalysisCancelled
from noark5_workflow.core.identity import UserIdentity


class CatalogTests(unittest.TestCase):
    def test_versions_and_inheritance(self):
        for version in ('3.1','4.0','5.0'):
            for kind in model.validation.CODES[:8]:
                self.assertTrue(model.declarations(version,kind))
            rows=model.declarations(version,'registrering','journalpost')
            self.assertIn('systemID',{r['name'] for r in rows})
            self.assertIn('journalstatus',{r['name'] for r in rows})
        self.assertFalse(model.declarations('9','arkiv'))
        self.assertFalse(model.declarations('5.0','mappe','journalpost'))
        self.assertFalse(model.declarations('5.0','mappe','foreign:saksmappe'))
        self.assertTrue(any(r['choice'] for r in model.declarations('5.0','arkiv')))

    def test_projection_is_not_cardinality(self):
        obj={'kind':'arkiv','fields':{'systemID':'a'}}
        rows={r['key']:r for r in model.property_rows('5.0',obj)}
        self.assertIsNone(rows['systemID']['count'])
        self.assertEqual(rows['systemID']['result'],model.UNCHECKED)
        rows={r['key']:r for r in model.property_rows('5.0',obj,{'systemID':2})}
        self.assertEqual(rows['systemID']['result'],'Utenfor deklarert antall')
        self.assertEqual(rows['arkivdel']['result'],model.UNCHECKED)

    def test_content_independent_of_findings(self):
        from types import SimpleNamespace
        v=model.validation
        s=SimpleNamespace(snapshot=SimpleNamespace(report={'summary':{'archive_count':1},'archive_parts':[
            {'archive_part':{'system_id':'a','title':'Part A','document_medium':'Elektronisk arkiv'}},
            {'archive_part':{'system_id':'b','title':'Part B'}}]}),report_sha='sha',report_rel='report.json',inventory={})
        rows=model.content_from_report(s,'',1)
        self.assertEqual(rows[0].value,'1')
        self.assertTrue(any(r.group=='Leveranseidentitet' for r in rows))
        rows=model.content_from_report(s,'a',2)
        self.assertIn('Part A',{r.label for r in rows})
        self.assertNotIn('Part B',{r.label for r in rows})
        self.assertEqual(model.content_from_report(s,'a',1)[0].value,'—')
        from app.validation_findings_v031_a4 import GROUP
        content=v.Row('Typer','Mappe','12','Lagret')
        self.assertEqual(model.content_view_rows({5:[content,v.Row(GROUP,'Funn','0','Lagret'),
            v.Row('U1/U2-dekning','Dekning','0','Lagret')]},5),[content])


class SelectedTests(unittest.TestCase):
    def setUp(self):
        self.fixture=fixture.A5ObjectIndexTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        f=self.fixture
        self.session=Session(f.snapshot,f.report_path.relative_to(f.work).as_posix(),
               hashlib.sha256(f.report_path.read_bytes()).hexdigest(),'5.0',[],0,{'test':[1]})
        with f.source_stub():
            self.meta=model.objects.build_object_index(f.snapshot,expanded=True)
        self.obj=model.objects.object_page(f.snapshot,self.meta,parent_id=None,kind='mappe')['rows'][0]

    def test_selected_streams_exact_object(self):
        with self.fixture.source_stub():
            counts=model.selected_counts(self.session,self.meta,self.obj)
        self.assertEqual(counts['systemID'],1)
        self.assertEqual(counts['registrering'],2)
        self.assertEqual(counts['saksstatus'],1)
        self.assertNotIn('journalstatus',counts)
        with self.fixture.source_stub(), self.assertRaises((InterruptedError,AnalysisCancelled)):
            model.selected_counts(self.session,self.meta,self.obj,cancelled=lambda:True)

    def test_stale_xml_rejected(self):
        self.fixture.source.write_bytes(self.fixture.source.read_bytes()+b' ')
        with self.fixture.source_stub(),self.assertRaises(ValueError):
            model.selected_counts(self.session,self.meta,self.obj)

    def test_matrix_never_promotes_test_measurement_to_xsd(self):
        test={'engine':'dwm_xpath','test_id':'test','name':'Example','execution':'performed',
              'outcome':'measurement','evidence':{'sha256':'a'},'definition':{},'run':'run',
              'source_status':'ok','metadata_ids':[],'actual':{},'message':''}
        with patch('app.control_coverage_v030_a21.build_projection',return_value={'observations':[test],'issues':[]}):
            rows,_=model.matrix(self.session,1)
            self.assertTrue(all(r['result']==model.UNCHECKED for r in rows if r['kind']=='XSD'))
            self.assertEqual(next(r['result'] for r in rows if r['kind']=='Test'),'Lagret måling')
            rows,_=model.matrix(self.session,1,'part')
            self.assertEqual(next(r['result'] for r in rows if r['kind']=='Test'),'Ikke kontrollert i valgt arkivdel')

    def test_annotation_targets_isolated(self):
        self.assertNotEqual(model.target(self.meta,self.obj,'systemID'),model.target(self.meta,self.obj,'tittel'))
        self.assertNotEqual(model.target(self.meta,self.obj,''),model.target(self.meta,self.obj,'systemID'))

    def test_save_property_is_shared_report_bound_and_scoped(self):
        user=UserIdentity('u','user','Name','test@example.test')
        model.save(self.session,self.meta,self.obj,'tittel','question','Avklar tittel',user)
        notes=model.annotations(self.session,self.meta,self.obj)
        self.assertEqual(notes[model.target(self.meta,self.obj,'tittel')]['text'],'Avklar tittel')
        self.assertNotIn(model.target(self.meta,self.obj,''),notes)
        self.assertNotIn(model.target(self.meta,self.obj,'systemID'),notes)
        self.fixture.report_path.write_bytes(b'{}')
        with self.assertRaises(ValueError):
            model.save(self.session,self.meta,self.obj,'tittel','note','Old revision',user)

    def test_document_comparison_does_not_invent_format_or_hash(self):
        f=self.fixture
        folder=f.source_dir/'dokumenter';folder.mkdir()
        file=folder/'doc.txt';file.write_bytes(b'abc')
        digest=hashlib.sha256(b'abc').hexdigest()
        raw=f.source.read_text().replace('<dokumentbeskrivelse><systemID>doc-1</systemID></dokumentbeskrivelse>',
            '<dokumentbeskrivelse><systemID>doc-1</systemID><dokumentobjekt><systemID>obj-1</systemID>'
            '<referanseDokumentfil>dokumenter/doc.txt</referanseDokumentfil><filstoerrelse>3</filstoerrelse>'
            '<format>TXT</format><sjekksum>'+digest+'</sjekksum><sjekksumAlgoritme>SHA-256</sjekksumAlgoritme>'
            '</dokumentobjekt></dokumentbeskrivelse>')
        f.source.write_text(raw)
        f.report['delivery_validation']['source_sha256']=hashlib.sha256(f.source.read_bytes()).hexdigest();f._write_report()
        self.session.report_sha=hashlib.sha256(f.report_path.read_bytes()).hexdigest()
        with f.source_stub(),patch('app.validation_workspace_v030_a1.document_register_status',return_value=('missing_input',None,'')):
            meta=model.objects.build_object_index(f.snapshot,expanded=True)
            obj=model.objects.object_page(f.snapshot,meta,parent_id=None,kind='dokumentobjekt')['rows'][0]
            rows=model.document_evidence(self.session,meta,obj)
            self.assertEqual(rows[1][3],'Samsvar')
            self.assertEqual(rows[2][3],model.UNCHECKED)
            rows=model.document_evidence(self.session,meta,obj,verify_hash=True)
            self.assertEqual(rows[2][3],'Samsvar')
            self.assertIn('A29 mangler',rows[3][2])
            file.write_bytes(b'xyz')
            rows=model.document_evidence(self.session,meta,obj,verify_hash=True)
            self.assertEqual(rows[2][3],'Ulikt')
            # A29 format observations must use the exact document identity and path.
            import sqlite3
            from contextlib import closing
            db=f.work/'stub-a29.sqlite'
            with closing(sqlite3.connect(db)) as conn:
                conn.execute('CREATE TABLE files (rel,puid,fmt,version,ident_state,doc_id,xml_line)')
                conn.execute('INSERT INTO files VALUES (?,?,?,?,?,?,?)',
                             ('dokumenter/doc.txt','x-fmt/111','Text','','identified','obj-1',obj['line']))
                conn.commit()
            self.session.document_meta={'reconciliation':{'xml_sha256':meta['source_sha256']}}
            with patch('app.document_index_v027_a29.reference_database',return_value=db), \
                 patch('app.validation_workspace_v030_a1.document_register_status',return_value=('ready',self.session.document_meta,'')):
                rows=model.document_evidence(self.session,meta,obj)
                self.assertIn('x-fmt/111',rows[3][2])
                with closing(sqlite3.connect(db)) as conn:
                    conn.execute("UPDATE files SET rel='dokumenter/wrong.txt'");conn.commit()
                rows=model.document_evidence(self.session,meta,obj)
                self.assertNotIn('x-fmt/111',rows[3][2])

    @unittest.skipUnless(find_spec('PySide6') is not None,'PySide6 ikke installert')
    def test_qt_object_review(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QWidget
        from gui_qt.structure_review_v031_a8 import ObjectReview
        app=QApplication.instance() or QApplication([])
        host=QWidget()
        dialog=ObjectReview(host,self.session,self.meta,self.obj['id'],lambda:True)
        dialog.move(10,20)
        self.assertTrue(dialog.rows)
        dialog.next.click()
        self.assertNotEqual(dialog.t.selected()['key'],'')
        dialog.filter.setCurrentIndex(dialog.filter.findData('reviewed'))
        self.assertEqual(dialog.t.topLevelItemCount(),0)
        dialog.close()

    def test_qt_native_names_preserved(self):
        root=Path(__file__).resolve().parents[1]
        tree=ast.parse((root/'gui_qt/structure_review_v031_a8.py').read_text(encoding='utf-8'))
        reserved={'move','resize','geometry','size','result','parent','layout','finished','done'}
        for cls in (n for n in tree.body if isinstance(n,ast.ClassDef)):
            self.assertFalse({n.name for n in cls.body if isinstance(n,ast.FunctionDef)}&reserved)
            self.assertFalse({n.attr for n in ast.walk(cls) if isinstance(n,ast.Attribute)
                    and isinstance(n.ctx,ast.Store) and isinstance(n.value,ast.Name) and n.value.id=='self'}&reserved)
