"""a9: stored Noark outcomes before optional A29 work."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app import control_coverage_v030_a21 as coverage
from app import document_workflow_v031_a7 as workflow
from app import document_index_v027_a29 as index


class SavedControlTests(unittest.TestCase):
    def test_normalized_rows_large_preview_and_absence(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve()
            file=root/'arkade.json'
            file.write_text(json.dumps(dict(format_version=2,source_system='Arkade 5',
                evidence_type='external_validation_report',tests=[
                dict(test_id='N5.32',source_status='ok',number_of_errors=0,results=[]),
                dict(test_id='N5.34',source_status='error',number_of_errors=12001,
                     results=[dict(result_type='Error')]*12001),
                dict(test_id='N5.30',source_status='not_run',number_of_errors=None,results=[]),
                dict(test_id='N5.28',source_status='partial',number_of_errors=None,results=[])])))
            ref=dict(work_relative_path=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest())
            rows=coverage.arkade_report_rows(root,'uid',ref,dict.fromkeys(workflow.REFERENCE_TESTS,{}))
            p={'observations':rows}
            display={r['test_id']:r for r in workflow.reference_control_rows(p)}
            self.assertEqual(display['N5.32']['errors'],'0')
            self.assertEqual(display['N5.34']['errors'],'12001')
            self.assertEqual(display['N5.34']['results'],'Error: 12001')
            self.assertIn('ikke kjørt',display['N5.30']['status'])
            self.assertIn('delvis',display['N5.28']['status'])
            self.assertIn('Ikke dokumentert',display['N5.33']['status'])
            self.assertTrue(all(r['errors']=='—' for r in workflow.reference_control_rows(p,'p1')))
            self.assertTrue(all('mangler' in r['status'] for r in workflow.reference_control_rows({})))
            file.write_bytes(file.read_bytes()+b' ')
            with self.assertRaises(ValueError):coverage.arkade_report_rows(root,'uid',ref,{})

    def test_bound_source_read_without_external_projection_or_build(self):
        with tempfile.TemporaryDirectory() as td:
            session=SimpleNamespace(snapshot=object(),canonical_sha='hash',choices=[],control_refs={})
            ctx=SimpleNamespace(work=td,uid='uid',anchors={coverage.BASE:'hash'})
            with patch.object(workflow.validation,'check_revision'), \
                 patch('app.individual_analysis_v027_a46.bind_context',return_value=ctx), \
                 patch.object(workflow.presentation,'verified_arkade_source',return_value=({'file':'x','sha256':'s'},None,None)), \
                 patch.object(coverage,'arkade_report_rows',return_value=[]) as read, \
                 patch.object(coverage,'build_projection',side_effect=AssertionError('unrelated projection')), \
                 patch.object(index,'build_document_index',side_effect=AssertionError('no build')):
                rows,issues=workflow.reference_controls(session,'')
                self.assertEqual(len(rows),5);self.assertFalse(issues)
                self.assertTrue(read.called)
                session.control_refs={'arkade_noark':('other','s')}
                rows,issues=workflow.reference_controls(session,'')
                self.assertTrue(issues)
                self.assertTrue(all('mangler' in r['status'] for r in rows))

    def test_cache_only_does_not_build_or_write(self):
        with tempfile.TemporaryDirectory() as td:
            run={'work':Path(td)}
            with patch.object(index.a6,'_run',return_value=run), \
                 patch.object(index,'_scope',return_value='DOKUMENTER'), \
                 patch.object(index,'_cached',return_value=None), \
                 patch.object(index.a6,'_registry_folder',side_effect=AssertionError('writes')):
                self.assertIsNone(index.build_document_index(object(),reuse_only=True))
                self.assertEqual(list(Path(td).iterdir()),[])

    def test_native_reference_dialog_has_window_controls_and_explicit_prepare(self):
        import importlib.util, os, subprocess, sys
        if importlib.util.find_spec('PySide6') is None:
            self.skipTest('native Qt required')
        code="""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication,QTabWidget
from gui_qt.document_references_v031_a3 import ReferenceDialog
app=QApplication([])
calls=[]
row=dict(test_id='N5.32',name='Eksistens',status='Rapportert: OK',errors='0',results='—',detail='test')
d=ReferenceDialog(None,None,'',None,None,controls=[row],prepare=lambda parent:calls.append(parent))
d.show();app.processEvents()
assert d.windowFlags() & Qt.WindowType.WindowMaximizeButtonHint
assert d.windowFlags() & Qt.WindowType.WindowMinimizeButtonHint
tabs=d.findChild(QTabWidget)
assert tabs.currentIndex()==0 and tabs.count()==2 and not calls
tabs.setCurrentIndex(1)
assert d.prepare_btn.isEnabled() and not calls
d.prepare_btn.click()
assert calls==[d]
d.close();app.processEvents()
"""
        p=subprocess.run([sys.executable,'-c',code],cwd=Path(__file__).resolve().parents[1],
            env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),capture_output=True,text=True,timeout=30)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)

    def test_current_normalizer_marker_accepted_by_a18(self):
        from tests.test_v023_a18_control_coverage import FakeIjson
        from noark5_workflow.reporting.qa_control_coverage_v023_a18 import _read_arkade
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'report.json'; original='a'*64
            p.write_text(json.dumps(dict(format_version=2,source_system='Arkade 5',
                evidence_type='external_validation_report',source={'sha256':original},
                tests=[{'test_id':'N5.32','source_status':'ok','number_of_errors':0}])))
            with patch.dict('sys.modules',{'ijson':FakeIjson}):
                _read_arkade(p,expected_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),expected_original_sha256=original)


if __name__=='__main__':unittest.main()
