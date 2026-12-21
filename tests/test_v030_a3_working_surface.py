"""Working-surface preferences and native Qt index-worker lifecycle regression."""
from __future__ import annotations

import ast
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':sys.path.insert(0,str(ROOT))
from app import validation_workspace_v030_a1 as v
from app import validation_presentation_v030_a2 as presentation
from gui_qt import working_surface_layout_v030_a3 as layout


class PresentationTests(unittest.TestCase):
    def test_explicit_orientation_overrides_and_auto_hysteresis(self):
        self.assertEqual(layout.orientation('follow','right',850,900),'right')
        self.assertEqual(layout.orientation('below','right',5000,1000),'below')
        self.assertEqual(layout.orientation('auto','below',1800,800),'right')
        self.assertEqual(layout.orientation('auto','auto',900,800),'below')
        self.assertEqual(layout.orientation('auto','auto',1300,900,'right'),'right')
        self.assertEqual(layout.orientation('auto','auto',1300,900,'below'),'below')

    def test_auto_fit_preserves_both_panes_and_allocates_by_content(self):
        for total in (2,100,400,1000,2200):
            for content in (0,100,1000,100000):
                sizes=layout.fit_sizes(total,content)
                self.assertEqual(sum(sizes),total)
                self.assertGreater(min(sizes),0)
        self.assertLess(layout.fit_sizes(1000,180)[0],layout.fit_sizes(1000,900)[0])
        self.assertGreaterEqual(layout.fit_sizes(1000,900)[1],240)

    def test_invalid_preferences_never_crash(self):
        for bad in ('bad',None,[],[0,200],[-1,200],['NaN',1],[1,2,3]):
            self.assertIsNone(layout.positive_sizes(bad))
        self.assertEqual(layout.positive_sizes(['120','300']),[120,300])
        self.assertEqual(layout.font_percent('bad'),100)
        self.assertEqual(layout.font_percent(400),160)
        self.assertEqual(layout.font_percent(-5),75)

    def test_scoped_puid_projection_only_uses_recorded_values(self):
        rows=[{'puid':'fmt/123','count':2},{'puid':'fmt/456','count':1},{'puid':'','count':1}]
        self.assertEqual(presentation.puid_preview_rows(rows),(('fmt/123',2),('fmt/456',1),('',1)))
        for bad in (None,{},[{'puid':'fmt/123','count':True}],[{'puid':'fmt/123','count':-1}],rows+rows):
            self.assertEqual(presentation.puid_preview_rows(bad),())
        self.assertEqual(len(rows),3)

    def test_overview_keeps_register_state_and_format_rows(self):
        rows=[v.Row('Hovedtall','Fysiske dokumentfiler','3','Inventar'),
              v.Row('Dokumentregister (A29)','Registerstatus','Ikke tilgjengelig','Mangler','missing'),
              v.Row('Siegfried – PUID-fordeling (A29)','fmt/123','2','Lagret PUID-gruppe'),
              v.Row('Siegfried – PUID-fordeling','fmt/456','1','Lagret identifikasjon'),
              v.Row('Måleverdi','Historisk verdi','2','Lagret')]
        self.assertEqual(presentation.overview_rows(rows,9),rows[:4])
        self.assertEqual(len(rows),5)

    def test_native_signal_name_not_shadowed(self):
        tree=ast.parse((ROOT/'gui_qt/index_batch_v027_a54.py').read_text(encoding='utf-8'))
        dialog=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='IndexBatchDialog')
        methods={n.name for n in dialog.body if isinstance(n,ast.FunctionDef)}
        self.assertNotIn('finished',methods)
        self.assertNotIn('done',methods)
        self.assertIn('on_worker_finished',methods)
        calls=[n for n in ast.walk(dialog) if isinstance(n,ast.Call)]
        self.assertTrue(any(isinstance(n.func,ast.Attribute) and n.func.attr=='connect' and
                            n.args and ast.unparse(n.args[0])=='self.on_worker_finished' for n in calls))


class NativeTests(unittest.TestCase):
    def test_native_index_start_cancel_failure_and_layout(self):
        result=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--native'],cwd=ROOT,
            env=dict(os.environ,QT_QPA_PLATFORM='offscreen',PYTHONFAULTHANDLER='1'),capture_output=True,timeout=90)
        output=(result.stdout+result.stderr).decode('utf-8',errors='replace')
        if result.returncode==77:self.skipTest('Native PySide6 is not installed')
        self.assertEqual(result.returncode,0,output)
        self.assertIn('A3_NATIVE_OK',output)


def native():
    try:
        from PySide6.QtCore import Qt,QSettings,QItemSelectionModel
        from PySide6.QtWidgets import QApplication,QWidget,QMessageBox,QDialog
    except ModuleNotFoundError as exc:
        if exc.name=='PySide6':return 77
        raise
    import time
    from gui_qt import index_batch_v027_a54 as ib
    from gui_qt import detail_viewer_v027_a48 as detail
    from gui_qt.validation_workspace_v030_a1 import ValidationDialog
    from gui_qt import insight_preparation_v027_a52 as prep
    from app import document_index_v027_a29 as document_index
    app=QApplication([]);app.setQuitOnLastWindowClosed(False)
    errors=[];sys.excepthook=lambda typ,val,tb:(errors.append(str(val)),sys.__excepthook__(typ,val,tb))
    def until(pred):
        deadline=time.monotonic()+15
        while not pred():
            app.processEvents();assert not errors,errors
            if time.monotonic()>deadline:raise AssertionError('Qt timeout')
            time.sleep(.005)
        app.processEvents();assert not errors,errors
    with tempfile.TemporaryDirectory() as tmp:
        prefs=QSettings(str(Path(tmp)/'gui.ini'),QSettings.Format.IniFormat)
        with patch.object(ib,'settings',return_value=prefs),patch.object(detail,'settings',return_value=prefs), \
             patch.object(ib,'confirm',return_value=True),patch.object(prep,'_idle',return_value=True), \
             patch.object(QMessageBox,'warning'):
            window=QWidget()
            view=NS(job_id='JOB-001',name='Synthetic',job_uid='uid',effective_work_operations='Work')
            window.api=NS(workspace=lambda:NS(jobs=(view,)),settings={},planning_targets=lambda:(None,()))
            request=NS(metadata=True,documents=True,selection=NS(job_id=view.job_id))
            approved=((request,NS(blocked=())),)
            d=ib.IndexBatchDialog(window);d.show()
            window._a17_index_windows=[d]
            d.mode.setCurrentIndex(d.mode.findData(ib.START_REVIEW))
            d.table.item(0,1).setCheckState(Qt.CheckState.Checked)
            d.table.item(0,2).setCheckState(Qt.CheckState.Checked)
            def successful(approved,**kwargs):
                kwargs['on_status']('JOB-001',ib.A270,ib.status_data.Observation('Klargjort','Synthetic metadata',ib.status_data.now()))
                kwargs['on_status']('JOB-001',ib.A280,ib.status_data.Observation('Klargjort','Synthetic documents',ib.status_data.now()))
                return (('JOB-001',ib.A270,True),('JOB-001',ib.A280,True))
            try:
                d.saved_details['JOB-001']='Synthetic preflight'
                d.table.setCurrentCell(0,1,QItemSelectionModel.SelectionFlag.NoUpdate)
                d.table.clearSelection();d.detail_for_row()
                assert not d.details.toPlainText()
                d.table.setCurrentCell(0,1,QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows)
                d.detail_for_row()
                assert 'Synthetic preflight' in d.details.toPlainText()
                with patch.object(ib.batch,'run_logged_batch',side_effect=successful) as run:
                    d.approved=approved;d.start_jobs();until(lambda:d.worker is None)
                    run.assert_called_once();assert '2 av 2' in d.status.text(),d.status.text()
                    assert d.close_btn.isEnabled() and not d.stop.isEnabled()
                    assert 'Synthetic documents' in d.details.toPlainText()
                class StartFailure(ib.Worker):
                    def start(self,*args):raise RuntimeError('Synthetic start failure')
                with patch.object(ib,'Worker',StartFailure):
                    d.approved=approved;d.start_jobs();app.processEvents()
                    assert d.worker is None and d.start.isEnabled() and d.close_btn.isEnabled() and not d.stop.isEnabled()
                    assert 'Synthetic start failure' in d.status.text()
                def cancelled(approved,**kwargs):
                    while not kwargs['cancelled']():time.sleep(.005)
                    return ()
                with patch.object(ib.batch,'run_logged_batch',side_effect=cancelled):
                    d.approved=approved;d.start_jobs();until(lambda:d.worker is not None and d.worker.isRunning())
                    d.pause();until(lambda:d.worker is None)
                    assert 'Avbrutt' in d.status.text()
                finished=[];d.finished.connect(finished.append);d.reject()
                assert finished and callable(d.done) and not errors,errors
            finally:
                if d.worker is not None:d.worker.requestInterruption();d.worker.wait();app.processEvents()
                d.reject();d.deleteLater()
            # Fake only stored read data, not the actual Qt layout or worker.
            session=v.Session(NS(work='.',job_id='JOB-001',job_uid='uid',report={},metadata={}),'report.json','a'*64,'5.0',[('p1','Synthetic part')],0,{})
            session.inventory={'files':3}
            def scope(s,*args,**kwargs):
                valid=bool(s.document_meta)
                return {0:[v.Row('Hovedtall','Arkiv','1','Lagret')],
                    9:[v.Row('Dokumentregister (A29)','Registerstatus','Tilgjengelig' if valid else 'Ikke tilgjengelig','Lagret'),
                       v.Row('Siegfried – PUID-fordeling (A29)','fmt/123','3','Lagret PUID-gruppe')]}
            def build(*args,**kwargs):
                kwargs['progress'](3)
                return {'files_total':3,'linked_files':2,'complete':True}
            with patch.object(v,'load_session',return_value=session),patch.object(v,'load_scope',side_effect=scope), \
                 patch.object(v,'check_revision'),patch.object(v.Session,'refresh_assessments',return_value={}),patch.object(document_index,'build_document_index',side_effect=build):
                val=ValidationDialog('.','JOB-001','Synthetic','uid');val.show()
                try:
                    until(lambda:val.worker is None and val.surface_layout.ready)
                    surface=val.surface_layout
                    val.tabs.setCurrentIndex(3)
                    val.levels.setCurrentRow(9);assert val.tabs.currentIndex()==2
                    val.tabs.setCurrentIndex(4);assert val.doc_table.topLevelItemCount()==1
                    surface.combo.setCurrentIndex(surface.combo.findData('right'));surface.apply(force=True)
                    assert surface.detail.orientation()==Qt.Orientation.Horizontal
                    surface.combo.setCurrentIndex(surface.combo.findData('below'));surface.apply(force=True)
                    assert surface.detail.orientation()==Qt.Orientation.Vertical
                    assert surface.year.orientation()==Qt.Orientation.Vertical
                    prior=surface.scale;surface.change_font(5);assert surface.scale==prior+5
                    val.prepare_documents();until(lambda:val.worker is None)
                    assert 'Ferdig / verifisert' in val.doc_status.text(),val.doc_status.text()
                    assert '3 filer, 2' in val.doc_status.text() and not val.doc_progress.isVisible()
                    val.reject();assert callable(val.done)
                    assert prefs.value(layout.LOCAL+'geometry','')
                    val2=ValidationDialog('.','JOB-001','Synthetic','uid');val2.show()
                    try:
                        until(lambda:val2.worker is None and val2.surface_layout.ready)
                        assert val2.surface_layout.combo.currentData()=='below'
                        assert val2.surface_layout.scale==prior+5
                    finally:
                        if val2.worker is not None:val2.worker.requestInterruption();val2.worker.wait();app.processEvents()
                        val2.reject();val2.deleteLater()
                finally:
                    if val.worker is not None:val.worker.requestInterruption();val.worker.wait();app.processEvents()
                    val.reject();val.deleteLater()
            window.close();app.processEvents();assert not errors,errors
        prefs.sync()
        del prefs
    print('A3_NATIVE_OK');return 0


if __name__=='__main__':
    if '--native' in sys.argv:sys.exit(native())
    unittest.main()
