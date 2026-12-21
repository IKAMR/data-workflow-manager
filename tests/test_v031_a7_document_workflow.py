import hashlib
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app import document_workflow_v031_a7 as model
from app.validation_workspace_v030_a1 import Session
from app.format_assessment_v0111_a2 import FORMAT_SOURCE_NASJONALARKIVET
from app.document_scope_v027_a29 import REFERENCE_MODEL
from noark5_workflow.reporting.qa_format_profile_v031_a5 import apply_profile
from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index
from noark5_workflow.reporting.qa_review_v021_a13 import finding_key


class DocumentWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.work=Path(self.tmp.name).resolve()
        self.report=self.work/'report.json';self.report.write_text('{}')
        self.sha=hashlib.sha256(self.report.read_bytes()).hexdigest()
        self.session=Session(SimpleNamespace(work=self.work,report={'summary':{'document_description_count':5,'document_object_count':4}}),
                             'report.json',self.sha,'5.0',[('p1','First'),('p2','Second')],0,{})
        (self.work/'job.json').write_text(json.dumps({'file_type':'dwm-work-job','job_uid':'test'}))

    def test_profile_table_uses_active_index_and_shared_review_key(self):
        rel='external_evidence/arkade5/IM/normalized/pronom_statistics.json'
        p=self.work/rel;p.parent.mkdir(parents=True)
        p.write_text(json.dumps({'evidence_type':'arkade5_pronom_format_statistics','csv':{'rows':[
            {'Format-ID':'fmt/16','Antall':'12','RAF-220301':'Ikke gyldig','Filtype':'PDF','Formatversjon':'1.2'},
            {'Format-ID':'fmt/999999','Antall':'3','RAF-220301':'Gyldig','Filtype':'Synthetic'},
            {'Format-ID':'FMT/999999','Antall':'4','RAF-220301':'Ikke gyldig','Filtype':'Synthetic'},
            {'Format-ID':'UNKNOWN','Antall':'2','RAF-220301':'Ikke gyldig'}]}}))
        raw=p.read_bytes()
        snap={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1','work_identity':{'job_uid':'test'},
              'dwm_report_source':'report.json','arkade':{'source':'external_evidence/arkade5/IM/normalized/results.json'},
              'evidence_manifest':[{'kind':'external','path':rel,'sha256':hashlib.sha256(raw).hexdigest()},
                  {'kind':'dwm_depot','path':'report.json','sha256':self.sha}],
              'findings':[],'full_finding_count':0,'findings_complete':True}
        projected=apply_profile(self.work,snap,FORMAT_SOURCE_NASJONALARKIVET)
        self.session.qa_index=build_paged_index(self.work,projected)
        rows={r['puid']:r for r in model.format_table(self.session)}
        self.assertEqual(sum(r['count'] for r in rows.values()),21)
        self.assertEqual(rows['fmt/16']['profile_status'],'accepted')
        self.assertEqual(rows['fmt/16']['review_status'],'not_required')
        self.assertFalse(rows['fmt/16']['key'])
        self.assertEqual(rows['fmt/16']['name'],'PDF')
        self.assertEqual(rows['fmt/16']['version'],'1.2')
        self.assertEqual(rows['fmt/999999']['count'],7)
        self.assertEqual(rows['fmt/999999']['review_status'],'')
        self.assertEqual(rows['unknown']['profile_status'],'unidentified')
        target=next(r for r in projected['findings'] if r['test_id'].endswith(':fmt/999999'))
        self.assertEqual(rows['fmt/999999']['key'],finding_key(target))
        self.assertTrue(rows['fmt/999999']['group'])
        with patch.object(model,'load_review_events',return_value={finding_key(target):{'status':'context_documented','comment':'Synthetic explanation'}}):
            rows={r['puid']:r for r in model.format_table(self.session)}
        self.assertEqual(rows['fmt/999999']['review_status'],'context_documented')
        self.assertEqual(p.read_bytes(),raw)
        p.write_bytes(raw+b' ')
        with self.assertRaises(ValueError):model.format_table(self.session)

    def test_absent_or_historical_profile_never_uses_current_policy(self):
        with self.assertRaises(ValueError):model.format_table(self.session)
        self.session.qa_index={'format_assessment':{'source':'arkade_raf220301','available':True}}
        with self.assertRaises(ValueError):model.format_table(self.session)

    def test_reference_counts_scoped_and_unavailable_distinct(self):
        db=self.work/'ref.sqlite'
        with closing(sqlite3.connect(db)) as conn:
            conn.execute('CREATE TABLE reference_diagnostics (part_id TEXT, category TEXT)')
            conn.executemany('INSERT INTO reference_diagnostics VALUES (?,?)',
                             [('p1','absolute'),('p1','missing_file'),('p1','missing_file'),('p2','shared')])
            conn.commit()
        meta={'reference_model':REFERENCE_MODEL,'reconciliation':{'state':'work_sha256_verified'}}
        with patch.object(model.validation,'document_register_status',return_value=('ready',meta,'')), \
             patch('app.document_index_v027_a29.reference_database',return_value=db):
            counts=model.reference_summary(self.session,'p1')[2]
            self.assertEqual(counts['absolute'],1)
            self.assertEqual(counts['missing_file'],2)
            self.assertEqual(counts['shared'],0)
            self.assertEqual(model.reference_summary(self.session,'')[2]['shared'],1)
            with self.assertRaises(ValueError):model.reference_summary(self.session,'other')
        with patch.object(model.validation,'document_register_status',return_value=('missing_input',None,'Mangler')):
            self.assertIsNone(model.reference_summary(self.session,'p1'))
        self.assertIn('manglende',model.reference_note({'counts':None}))
        self.assertIn('1 absolutte',model.reference_note({'counts':counts}))

    def test_coverage_distinguishes_empty_filter_and_absence(self):
        self.assertIn('Mangler',model.coverage_summary(self.session))
        self.assertIn('Ingen lagrede KS-funn',model.coverage_summary(self.session,dict(scope_total=0,total=0)))
        self.assertIn('Lagrede funn finnes',model.coverage_summary(self.session,dict(scope_total=2,total=0)))
        self.assertIn('ikke dokumentert',model.coverage_summary(self.session))
        self.session.inventory={'files':20}
        self.assertIn('20',model.chain_summary(self.session,''))
        self.assertIn('Dokumentbeskrivelser: 5',model.chain_summary(self.session,''))
        self.assertIn('Dokumentobjekter: 4',model.chain_summary(self.session,''))
        # Part counts never reuse whole-extraction inventory.
        self.session.snapshot.report={'summary':{},'archive_parts':[{'id':'p1'}]}
        with patch.object(model.validation,'count_rows',return_value=[]):
            self.assertNotIn('20',model.chain_summary(self.session,'p1'))


class GuidedPuidRouteTests(unittest.TestCase):
    def test_step_six_reuses_specialist_not_parallel_table(self):
        source=(Path(__file__).resolve().parents[1]/'gui_qt/professional_review_v031_a6.py').read_text(encoding='utf-8')
        self.assertNotIn('def show_formats(',source)
        self.assertIn('d=Noark5ControlWorkspaceV46(session.snapshot,self.settings,self,initial_part=part)',source)
        self.assertIn('d.attach_guided_ks(',source)
        self.assertIn('values=review_values(d,finding)',source)
        self.assertIn('values=review_values(self,row)',source)

    def test_native_puid_integration_min_max_and_scope(self):
        import importlib.util, os, subprocess, sys
        if importlib.util.find_spec('PySide6') is None:self.skipTest('native Qt required')
        with tempfile.TemporaryDirectory() as root:
            proc=subprocess.run([sys.executable,'-c',"""
import sys
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import patch
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
from gui_qt.puid_export_v030_a4 import _install_specialised_workbench
from gui_qt.puid_layout_v030_a5 import _install_puid_layout
from gui_qt import individual_analysis_v027_a46 as ui
app=QApplication([])
QSettings.setDefaultFormat(QSettings.Format.IniFormat)
QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,sys.argv[1])
_install_specialised_workbench()
_install_puid_layout()
cls=ui.Noark5ControlWorkspaceV46
s=S(job_id='JOB-001',parts=[{'archive_part':{'system_id':'p1','title':'Synthetic'}}],
    work=Path(sys.argv[1]),report={},report_path=Path(sys.argv[1])/'report.json')
with patch.object(cls,'_start_index'),patch.object(cls,'_show_details'),patch.object(cls,'_refresh_groups'):
    d=cls(s)
    d.configure_guided_entry()
    d.show();app.processEvents()
    assert d.level.currentData()=='dokumentfil' and not d.level.isEnabled()
    assert d.level_up.isHidden() and d.level_down.isHidden()
    assert d.close_button.text()=='Tilbake til faglig gjennomgang'
    assert d._a4_restored_workbench and d._a5_puid_layout
    d.meta={'files_total':10}
    d._a7_groups=({'puid':'fmt/16','group':'PDF','mime':'application/pdf','format':'PDF','version':'1.2',
                   'files':10,'copy_events':0,'copy_exports':0},)
    d._a8_choices={'fmt/16':True}
    d.status_filter.setCurrentIndex(d.status_filter.findData('all'))
    rows=[dict(puid='fmt/16',count=12,review_status='',key='k',group='g',explanation='Synthetic',review_comment='')]
    edited=[]
    def edit(row):
        edited.append(row['key'])
        return [dict(row,review_status='context_documented',review_comment='Synthetic reason')]
    d.attach_guided_ks(rows,'',editor=edit)
    col=d._guided_ks_column
    assert col==d.group_table.columnCount()-1
    assert d.group_table.horizontalHeaderItem(col).text()=='KS-status (hele uttrekket)'
    assert d.group_table.item(0,col).text()=='Ikke vurdert'
    assert '12 filobservasjoner' in d.group_table.item(0,col).toolTip()
    assert d.group_table.item(0,5).text()=='10'
    d._set_compact(False,persist=False);assert not d.splitter.widget(0).isHidden()
    d._set_compact(True,persist=False);assert d.splitter.widget(0).isHidden()
    assert d._guided_ks_button.isEnabled()
    d._guided_ks_button.click();assert edited==['k']
    assert 'Synthetic reason' in d.group_table.item(0,col).toolTip()
    d._guided_ks_filter.setCurrentIndex(d._guided_ks_filter.findData('new'))
    assert d.group_table.rowCount()==0 and not d._selected_formats()
    d._guided_ks_filter.setCurrentIndex(0)
    d.scope.setCurrentIndex(d.scope.findData('p1'));d._show_groups()
    assert d.group_table.item(0,col).text()=='Utenfor KS-omfang'
    assert not d._guided_ks_button.isEnabled()
    d.scope.setCurrentIndex(0)
    d.authority.setCurrentIndex(1);d._show_groups()
    assert not d._guided_ks_button.isEnabled()
    d.reject()
""",root],cwd=Path(__file__).resolve().parents[1],
                env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),capture_output=True,text=True,timeout=45)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
