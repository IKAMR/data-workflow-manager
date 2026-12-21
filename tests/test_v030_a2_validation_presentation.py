"""A2: additive presentation, exact external bindings and bounded KS grouping."""
from __future__ import annotations

from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__' and str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))

from app import validation_workspace_v030_a1 as v
from app import validation_presentation_v030_a2 as p


class PresentationTests(unittest.TestCase):
    def test_c15_counts_are_document_descriptions_not_journalposts(self):
        self.assertEqual(p.metric_label('kdrs.c15','main_document_count','old'),
                         'Dokumentbeskrivelser tilknyttet som hoveddokument')
        self.assertEqual(p.metric_label('kdrs.c15','non_main_document_count','old'),
                         'Dokumentbeskrivelser ikke tilknyttet som hoveddokument')
        self.assertEqual(p.metric_label('other','main_document_count','old'),'old')

    def test_values_and_status_are_not_lost(self):
        self.assertEqual(p.short_distribution({'A':2,'B':0},'2 grupper'),'A: 2 | B: 0')
        self.assertIn('utdrag',p.short_distribution({'A':2},'1 gruppe',True))
        self.assertEqual(p.short_distribution({},'Tomt objekt'),'Tomt objekt')
        self.assertEqual(p.readable(None),'Ukjent (null)')
        self.assertEqual(p.readable(False),'Nei')
        self.assertEqual(p.readable(0),'0')
        self.assertIn('B: 0',p.readable({'A':{'B':0}}))
        self.assertEqual(p.display_status('outside_scope'),'Utenfor kartlagt omfang')

    def test_overview_keeps_positive_negative_and_missing_distinct(self):
        coverage={'dwm_xpath':{'available':True,'by_state':dict.fromkeys((k for k,_,_ in v.CONTROL_STATES),0)},
                  'arkade_noark':{'available':True,'by_state':dict.fromkeys((k for k,_,_ in v.CONTROL_STATES),0)}}
        coverage['dwm_xpath']['by_state']['executed_ok']=5
        coverage['arkade_noark']['by_state']['executed_ok']=4
        coverage['arkade_noark']['by_state']['reported_error']=1
        allrows=v.control_rows(coverage,'r','a'*64)
        allrows.append(v.Row('Hovedtall','Filer','Ukjent','Mangler','missing'))
        compact=p.overview_rows(allrows,0)
        self.assertEqual([(x.group,x.value,x.category) for x in compact],
            [('DWM XPath','5 / 5','ok'),('Arkade 5 Noark','4 / 5','error'),('Hovedtall','Ukjent','missing')])
        self.assertEqual(len(allrows),17)  # original rows remain accessible

    def test_scope_requires_explicit_system_id_not_title_or_substring(self):
        a={'source':'Arkade 5','context':'Arkivdel (systemID, tittel): id-A, Lik tittel'}
        known={'id-A','id-AB'}
        self.assertEqual(p.scope_binding(a,known),('id-A','arkade_context'))
        self.assertEqual(p.scope_binding(dict(a,archive_part_id='id-AB'),known),('id-AB','direct'))
        self.assertEqual(p.scope_binding(dict(a,archive_part_id='unknown'),known),('','unassigned'))
        for context in ('Lik tittel','id-A','Arkivdel (systemID, tittel): id-Ax, Lik tittel',
                        'Arkivdel (systemID, tittel): id-A, T / Arkivdel (systemID, tittel): id-AB, T',
                        'Arkivdel (systemID, tittel): id-A, T / noe annet'):
            self.assertEqual(p.scope_binding(dict(a,context=context),known),('','unassigned'))
        self.assertEqual(p.scope_binding(dict(a,source='Annen'),known),('','unassigned'))
        self.assertNotIn('archive_part_id',a)

    def test_group_and_scope_totals_are_full_population_not_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/'index.sqlite'
            with closing(sqlite3.connect(db)) as conn,conn:
                conn.execute('CREATE TABLE findings (ordinal INTEGER, finding_key TEXT, severity TEXT, priority INTEGER, payload TEXT)')
                rows=[dict(source='DWM avleveringskontroll',test_id='DWM-AVLEVERING-M053',metadata_id='M053',value='Journalført',severity='ERROR',archive_part_id='p1') for _ in range(5)]
                rows += [dict(rows[0],archive_part_id='p2'),dict(rows[0],value='Arkivert'),
                    dict(source='Arkade 5',test_id='N5.22',severity='ERROR',message='Journalstatus',context='Arkivdel (systemID, tittel): p1, Synthetic'),
                    dict(source='Arkade 5',test_id='N5.22',severity='ERROR',message='Journalstatus',context='Synthetic'),
                    dict(source='Manuell',test_id='manual',severity='NOTE',archive_part_id='p1')]
                for i,row in enumerate(rows):conn.execute('INSERT INTO findings VALUES(?,?,?,?,?)',(i,str(i),row['severity'],i,json.dumps(row)))
            result=p.scoped_db(db,'p1','error',{'p1','p2'},page_size=2,reviews={'7':{'status':'requires_clarification'}})
            self.assertEqual(result['total'],7)
            self.assertEqual(result['group_total'],3)
            self.assertEqual(result['bindings'],{'direct':6,'arkade_context':1})
            self.assertEqual(result['reviewed'],1)
            self.assertEqual(len(result['rows']),2)
            group=p.finding_group(rows[0]); group_result=p.scoped_db(db,'p1','error',{'p1','p2'},group=group,page=1,page_size=2)
            self.assertEqual(group_result['total'],5)
            self.assertEqual([k for k,_ in group_result['rows']],['2','3'])
            self.assertEqual(p.scoped_db(db,'','all',{'p1','p2'})['bindings']['unassigned'],1)
            self.assertEqual(p.scoped_db(db,'p1','note',{'p1','p2'})['total'],1)
            self.assertEqual(p.scoped_db(db,'p1','ok',{'p1','p2'})['total'],0)

    def test_known_delivery_targets_and_no_arkade_guess(self):
        for mid,n in (('M051',2),('M052',5),('M053',6),('M054',7)):
            row={'source':'DWM avleveringskontroll','metadata_id':mid,'test_id':'DWM-AVLEVERING-'+mid}
            for version in ('3.1','4.0','5.0'):self.assertEqual(p.finding_target(row,version),n)
            self.assertIsNone(p.finding_target(dict(row,source='Arkade 5'),'5.0'))
            self.assertIsNone(p.finding_target(dict(row,test_id='other'),'5.0'))
            self.assertIsNone(p.finding_target(row,'unknown'))

    def test_readable_findings_keep_original_codes_and_existing_review(self):
        row={'source':'Arkade 5','test_id':'N5.synthetic','severity':'ERROR','message':'Test',
             'review_status':'requires_clarification','review_comment':'Synthetic comment','lines':[2,5]}
        detail=p.finding_detail(row,{'requires_clarification':'Krever avklaring'})
        for part in ('ERROR','Krever avklaring','Synthetic comment','2, 5','N5.synthetic'): self.assertIn(part,detail)


@unittest.skipUnless((ROOT/'app/individual_analysis_v027_a46.py').is_file(),'Requires complete repository')
class ExistingSourceTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name).resolve()
        self.ctx=SimpleNamespace(work=self.root,uid='uid',job_id='JOB-001',anchors={},entries={'kdrs.c01':{'test_id':'kdrs.c01','status':'ok'}},
                report={'technical_validation':{'tests':[{'test_id':'kdrs.c01','status':'ok'}]},'summary':{},'archive_parts':[]})
        self.refs={}
        self.put('job.json',{'job':{'job_id':'JOB-001','job_uid':'uid','source_extraction':'C:/synthetic/source'}},anchor=True)
    def put(self,rel,obj,anchor=False):
        path=self.root/rel;path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(obj if isinstance(obj,bytes) else json.dumps(obj,ensure_ascii=False).encode('utf-8'))
        digest=sha256(path.read_bytes()).hexdigest()
        if anchor:self.ctx.anchors[rel]=digest
        return digest
    def bind(self,kind,file,manifest):
        self.refs[kind]={'file':file,'sha256':sha256((self.root/file).read_bytes()).hexdigest(),
                         'manifest':manifest,'manifest_sha256':sha256((self.root/manifest).read_bytes()).hexdigest()}
        self.put('noark5_evidence/canonical-results.json',{'a7_evidence_sources':self.refs},anchor=True)
    def test_arkade_exact_canonical_import_not_pronom(self):
        try:import ijson
        except ImportError:self.skipTest('ijson missing')
        base='external_evidence/arkade5/import-synthetic'; rel=base+'/normalized/arkade5_results.json'; man=base+'/manifest.json'
        original=base+'/original.xml'; h=self.put(original,b'<synthetic/>')
        self.put(rel,{'format_version':2,'evidence_type':'arkade5_normalized_results','source_system':'Arkade 5','source':{'sha256':h},
                      'summary':{'number_of_tests_run':'2 av 2'},'tests':[{'test_id':'A','source_status':'ok','number_of_errors':0},{'test_id':'B','source_status':'error','number_of_errors':1}]})
        self.put(man,{'format_version':2,'import_id':'import-synthetic','imported_by':{'job_id':'JOB-001','job_uid':'uid'},'normalized_file':rel,'source':{'sha256':h,'preserved_file':original}})
        self.bind('arkade_noark',rel,man)
        self.ctx.report['external_validation']={'arkade5':{'imports':[{'normalized_file':rel,'source_sha256':h}]}}
        coverage,ref=p.arkade_coverage(self.ctx)
        self.assertEqual(ref[0],rel)
        self.assertEqual(coverage['arkade_noark']['by_state']['executed_ok'],1)
        self.assertEqual(coverage['arkade_noark']['by_state']['reported_error'],1)
        self.put(original,b'<changed/>')
        with self.assertRaises(ValueError):p.arkade_coverage(self.ctx)
    def test_siegfried_bound_summary_without_an_index(self):
        base='external_evidence/siegfried/run-synthetic';rel=base+'/pronom_statistics.json';man=base+'/manifest.json'
        stat={'evidence_type':'dwm_siegfried_pronom_identification','source_system':'DWM / Siegfried','format_version':1,
              'run_id':'run-synthetic','source_scope':'DOKUMENT','files_total':2,'identified':2,'unidentified':0,'ambiguous':0,
              'format_groups':[{'puid':'fmt/1','format':'Synthetic','version':'','count':2}]}
        self.put(rel,stat)
        manifest={'file_type':'dwm-siegfried-run','run_id':'run-synthetic','job_id':'JOB-001','job_uid':'uid','source_root':'C:/synthetic/source','source_scope':'DOKUMENT','files_total':2}
        self.put(man,manifest);self.bind('siegfried_pronom',rel,man)
        self.assertEqual(p.saved_inventory(self.ctx)['files'],2)
        self.put(rel,dict(stat,files_total=3))
        with self.assertRaises(ValueError):p.saved_inventory(self.ctx)
        self.put(rel,stat);self.put(man,dict(manifest,job_uid='another'));self.bind('siegfried_pronom',rel,man)
        with self.assertRaises(ValueError):p.saved_inventory(self.ctx)
    def test_versioned_schema_reference_ids_against_original_xsd(self):
        from app.metadata_reference_v027_a49 import schema_reference, _qualify
        for version in ('3.1','4.0','5.0'):
            ref=schema_reference(version)
            for path,kind,mid in [(('saksstatus',),'mappe','M052'),(('journalstatus',),'registrering','M053'),
                                  (('skjerming','skjermingMetadata'),'registrering','M502'),
                                  (('skjerming','skjermingDokument'),'registrering','M503')]:
                self.assertEqual(ref.lookup(kind,_qualify(path)).identifier,mid,(version,path))


class NativeTests(unittest.TestCase):
    def test_native_a2_navigation_details_and_groups(self):
        result=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--native'],cwd=ROOT,
            env=dict(os.environ,QT_QPA_PLATFORM='offscreen',PYTHONFAULTHANDLER='1'),capture_output=True,timeout=90)
        output=(result.stdout+result.stderr).decode('utf-8',errors='replace')
        if result.returncode==77:self.skipTest('Native PySide6 is not installed')
        self.assertEqual(result.returncode,0,output);self.assertIn('A2_NATIVE_OK',output)


def native():
    try:
        from PySide6.QtWidgets import QApplication,QDialog
    except ModuleNotFoundError as exc:
        if exc.name=='PySide6':return 77
        raise
    import time
    from gui_qt.validation_workspace_v030_a1 import ValidationDialog
    app=QApplication([]);app.setQuitOnLastWindowClosed(False);errors=[]
    sys.excepthook=lambda typ,val,tb:(errors.append(str(val)),sys.__excepthook__(typ,val,tb))
    def until(pred):
        deadline=time.monotonic()+20
        while not pred():
            app.processEvents();assert not errors,errors
            if time.monotonic()>deadline:raise AssertionError('Timeout')
            time.sleep(.005)
        app.processEvents();assert not errors,errors
    session=v.Session(SimpleNamespace(work='.',job_id='JOB-001',job_uid='uid',report={},metadata={}),'report.json','a'*64,'5.0',[('p1','Synthetic part')],0,{})
    row={'source':'DWM avleveringskontroll','test_id':'DWM-AVLEVERING-M053','metadata_id':'M053','severity':'ERROR','value':'Synthetic','message':'Synthetic finding','finding_key':'key','review_status':'requires_clarification'}
    group=list(p.finding_group(row))
    def scope(*args,**kwargs):return {0:[v.Row('Hovedtall','Arkiv','1','Rapportert antall')],6:[v.Row('Journalstatus','Fordeling','A: 2','Lagret verdi')]}
    def findings(*args,**kwargs):
        return {'total':1,'rows':[{'_validation_group':group,'count':1}] if kwargs.get('grouped') else [row],
                'page':0,'page_size':100,'grouped':kwargs.get('grouped',False),'finding_total':1}
    with patch.object(v,'load_session',return_value=session),patch.object(v,'load_scope',side_effect=scope),patch.object(v,'check_revision'),patch.object(v.Session,'refresh_assessments',return_value={}),patch.object(v,'finding_page',side_effect=findings):
        d=ValidationDialog('.','JOB-001','Synthetic','uid');d.show()
        try:
            until(lambda:d.worker is None)
            assert d.tabs.currentIndex()==2 and d.table.topLevelItemCount()==1
            assert all(d.phases.isTabEnabled(i) for i in range(6))
            d.tabs.setCurrentIndex(1);until(lambda:d.worker is None)
            assert 'Synthetic finding' in d.detail.toPlainText()
            d.raw_toggle.setChecked(True);assert '"test_id"' in d.detail.toPlainText();d.raw_toggle.setChecked(False)
            d.find_mode.setCurrentIndex(1);until(lambda:d.worker is None)
            assert d.findings.topLevelItem(0).text(3)=='1'
            d.group_open.click();until(lambda:d.worker is None)
            assert d._group==group and d.find_mode.currentData()=='rows'
            d.target_button.click();assert d.level()==6 and d.tabs.currentIndex()==0
            assert callable(d.done)
            d.reject();assert d.result()==QDialog.DialogCode.Rejected
        finally:
            if d.worker is not None:d.worker.requestInterruption();d.worker.wait();app.processEvents()
            d.reject()
    print('A2_NATIVE_OK');return 0

if __name__=='__main__':
    if '--native' in sys.argv:
        sys.path.insert(0,str(ROOT));sys.exit(native())
    unittest.main()
