"""A61: exact marked-job scopes, cached resources and live Qt wiring."""
from __future__ import annotations

import ast
from dataclasses import replace
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from gui_qt import advanced_planning_v027_a61 as ui
from gui_qt import run_planning_v027_a58 as planner
from gui_qt import index_windows_v030_a17 as index_windows
from app import run_planning_v027_a58 as plan
from app import resource_survey_v027_a59 as survey
from app.index_policy_v027_a54 import DEFAULT, MIB
from app.run_profiles_v022_a8 import builtin_profiles


def targets():
    return tuple(plan.Target(f'JOB-{i:03d}',f'uid-{i}',f'Syntetisk {i}',
        f'/source/{i}',f'/work/{i}','Klar',0,0.,builtin_profiles()[-1].operation_ids)
        for i in range(1,4))


class MarkTests(unittest.TestCase):
    def setUp(self):
        self.rows=targets(); self.batch=object(); self.marks=ui.JobMarks()
        self.marks.sync('synthetic.n5jobs',self.batch,self.rows)

    def test_marking_all_does_not_change_active_or_targets(self):
        self.marks.mark_visible(t.job_id for t in self.rows)
        self.assertEqual(self.marks.ids(),tuple(t.job_id for t in self.rows))
        self.assertEqual(self.rows,targets())
        self.assertEqual(ui.planner_ids(self.rows,'JOB-003',self.marks.ids()),self.marks.ids())

    def test_redraw_and_rename_preserve_marks_and_new_order(self):
        self.marks.set('JOB-001',True);self.marks.set('JOB-003',True)
        changed=(replace(self.rows[2],name='Nytt navn'),self.rows[1],self.rows[0])
        self.marks.sync('synthetic.n5jobs',self.batch,changed)
        self.assertEqual(self.marks.ids(),('JOB-003','JOB-001'))

    def test_filter_marks_visible_without_losing_hidden(self):
        self.marks.set('JOB-001',True);self.marks.mark_visible(('JOB-003',))
        self.assertEqual(self.marks.ids(),('JOB-001','JOB-003'))
        self.marks.clear();self.assertEqual(self.marks.ids(),())

    def test_same_display_id_new_identity_cannot_inherit_mark(self):
        self.marks.mark_visible(t.job_id for t in self.rows)
        self.marks.sync('synthetic.n5jobs',self.batch,(replace(self.rows[0],uid='other'),*self.rows[1:]))
        self.assertEqual(self.marks.ids(),('JOB-002','JOB-003'))

    def test_source_or_work_reassignment_invalidates_mark(self):
        self.marks.mark_visible(t.job_id for t in self.rows)
        self.marks.sync('synthetic.n5jobs',self.batch,(replace(self.rows[0],source='/other'),replace(self.rows[1],work='/other'),self.rows[2]))
        self.assertEqual(self.marks.ids(),('JOB-003',))

    def test_reopening_same_path_does_not_reuse_marks(self):
        self.marks.mark_visible(t.job_id for t in self.rows)
        self.marks.sync('synthetic.n5jobs',object(),self.rows)
        self.assertEqual(self.marks.ids(),())

    def test_save_as_clears_marks_and_noark_scope(self):
        self.marks.mark_visible(t.job_id for t in self.rows)
        self.marks.sync('new.n5jobs',self.batch,(self.rows[0],replace(self.rows[1],profile='other'),self.rows[2]))
        self.marks.mark_visible(t.job_id for t in self.rows)
        self.assertEqual(self.marks.ids(),('JOB-001','JOB-003'))

    def test_removed_rows_and_unknown_marks_are_ignored(self):
        self.marks.set('JOB-003',True); self.marks.set('JOB-999',True)
        self.marks.sync('synthetic.n5jobs',self.batch,self.rows[:2])
        self.assertEqual(self.marks.ids(),())

    def test_plan_or_run_status_change_does_not_change_identity(self):
        self.marks.set('JOB-002',True)
        self.marks.sync('synthetic.n5jobs',self.batch,(self.rows[0],replace(self.rows[1],status='Ferdig',cursor=17,progress=1),self.rows[2]))
        self.assertEqual(self.marks.ids(),('JOB-002',))

    def test_explicit_empty_or_unknown_cannot_broaden_to_active(self):
        for ids in ((),('JOB-999',),('JOB-001','JOB-999')):
            with self.subTest(ids=ids),self.assertRaises(ValueError):ui.planner_ids(self.rows,'JOB-003',ids)
        self.assertEqual(ui.planner_ids(self.rows,'JOB-003'),('JOB-003',))
        self.assertEqual(ui.planner_ids(self.rows,None),())


class ProjectionTests(unittest.TestCase):
    def test_column_preferences_cannot_hide_identifiers(self):
        defaults={'mark':True,'job':True,'name':True,'metadata_status':False,'metadata_plan':True}
        raw=json.dumps({'visible':{'mark':False,'name':False,'metadata_status':True,'metadata_plan':False,'unknown':True},'widths':{'metadata_status':220,'metadata_plan':-1,'unknown':200}})
        visible,widths=ui.column_preferences(raw,defaults,{'mark','job','name'})
        self.assertTrue(visible['mark']);self.assertTrue(visible['name']);self.assertTrue(visible['metadata_status'])
        self.assertFalse(visible['metadata_plan']);self.assertNotIn('unknown',visible)
        self.assertEqual(widths,{'metadata_status':220})

    def test_invalid_column_settings_use_safe_defaults(self):
        defaults={'job':True,'extra':False}
        for raw in ('[1]', 'invalid', None, '{"visible": [], "widths": 5}', '{"visible":{"extra":"false"},"widths":{"extra":true}}'):
            with self.subTest(raw=raw):self.assertEqual(ui.column_preferences(raw,defaults,{'job'}),(defaults,{}))

    def test_resource_not_inspected_or_partial_is_never_zero(self):
        t=targets()[0]; estimate=NS(seconds=(10,20),extra_bytes=(MIB,2*MIB))
        inv=plan.Inventory(t,metadata=estimate,metadata_checked='metadata checked',document_error='Avbrutt')
        self.assertEqual(ui.resource_row(None,plan.A280),('Ikke undersøkt','–','–',''))
        self.assertEqual(ui.resource_row(inv,plan.A280),('Avbrutt','–','–',''))
        self.assertEqual(ui.resource_row(inv,plan.A270),('Anslag','10.0 s–20.0 s','1.00 MiB–2.00 MiB','metadata checked'))

    def test_error_overrides_partial_estimate(self):
        inv=plan.Inventory(targets()[0],documents=NS(seconds=(0,0),extra_bytes=(0,0)),document_error='Ikke komplett')
        self.assertEqual(ui.resource_row(inv,plan.A280)[0:3],('Ikke komplett','–','–'))

    def test_legacy_window_without_widgets_is_ignored(self):
        self.assertFalse(ui.install(NS()))
        self.assertFalse(ui.install(NS(_a58_installed=True)))

    def test_install_after_a58_and_refresh_in_active_chain(self):
        source=(ROOT/'gui_qt/detail_integration_v027_a48.py').read_text(encoding='utf-8')
        node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='install')
        segment=ast.get_source_segment(source,node)
        self.assertLess(segment.index('install_run_planning(window)'),segment.index('install_advanced_planning(window)'))
        self.assertIn('refresh_advanced_planning(self)',source)


class PlannerRouteTests(unittest.TestCase):
    def setUp(self):
        self.rows=targets();self.scope=survey.Scope('list.n5jobs',self.rows,0,DEFAULT,survey.CONDITIONAL)
        self.controller=NS(marked_ids=Mock(return_value=('JOB-001','JOB-002')),refresh=Mock())
        self.window=NS(api=object(),_basic_active=False,_a61_advanced=self.controller)
        self.dialog=Mock()
        # These route tests exercise selection, never a real Qt event loop.
        # The a17 helper owns the non-modal lifecycle; do not mock/expect exec().
        self.open_dialog=Mock()
        patcher=patch.object(index_windows,'open_dialog',self.open_dialog)
        patcher.start();self.addCleanup(patcher.stop)
        for name,value in (('_snapshot',Mock(return_value=(self.scope.path,self.rows))),('_selected',Mock(return_value='JOB-003')),('_dialog',Mock(return_value=self.dialog)),('refresh',Mock()),('_warning',Mock())):
            patcher=patch.object(planner,name,value);patcher.start();self.addCleanup(patcher.stop)
        patcher=patch.object(survey,'scope',return_value=self.scope);patcher.start();self.addCleanup(patcher.stop)

    def test_menu_uses_marks_not_active(self):
        planner.open_planner(self.window)
        self.assertEqual(planner._dialog.call_args.kwargs['selected_ids'],('JOB-001','JOB-002'))
        self.open_dialog.assert_called_once_with(self.dialog,started=None)
        self.dialog.exec.assert_not_called();self.controller.refresh.assert_called_once()

    def test_active_button_ignores_other_marks(self):
        planner.open_planner(self.window,selected_ids=('JOB-003',))
        self.assertEqual(planner._dialog.call_args.kwargs['selected_ids'],('JOB-003',))
        self.controller.marked_ids.assert_not_called()
        self.open_dialog.assert_called_once_with(self.dialog,started=None)

    def test_basic_does_not_inherit_advanced_marks(self):
        self.window._basic_active=True
        planner.open_planner(self.window)
        self.assertEqual(planner._dialog.call_args.kwargs['selected_ids'],('JOB-003',))
        self.controller.marked_ids.assert_not_called()
        self.open_dialog.assert_called_once_with(self.dialog,started=None)

    def test_explicit_empty_stale_selection_does_not_open(self):
        for ids in ((),('JOB-999',)):
            planner.open_planner(self.window,selected_ids=ids)
        planner._dialog.assert_not_called();self.open_dialog.assert_not_called()
        self.assertEqual(planner._warning.call_count,2)

    def test_no_mark_uses_active_and_no_start(self):
        self.controller.marked_ids.return_value=()
        planner.open_planner(self.window)
        self.assertEqual(planner._dialog.call_args.kwargs['selected_ids'],('JOB-003',))
        self.open_dialog.assert_called_once_with(self.dialog,started=None)
        self.dialog.exec.assert_not_called()

    def test_inspect_delegates_start_to_reserved_nonmodal_dialog(self):
        planner.open_planner(self.window,selected_ids=('JOB-003',),inspect=True)
        self.assertEqual(planner._dialog.call_args.kwargs['selected_ids'],('JOB-003',))
        self.open_dialog.assert_called_once_with(self.dialog,started=self.dialog.inspect)
        self.dialog.inspect.assert_not_called()
        self.dialog.exec.assert_not_called()

    def test_changed_snapshot_blocks_before_dialog(self):
        planner._snapshot.return_value=('old.n5jobs',self.rows)
        planner.open_planner(self.window)
        planner._dialog.assert_not_called();self.open_dialog.assert_not_called()
        planner._warning.assert_called_once()


class NativeTests(unittest.TestCase):
    def test_native_advanced_panel_and_marking(self):
        if importlib.util.find_spec('PySide6') is None:
            self.skipTest('PySide6 mangler')
        proc=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--native'],cwd=ROOT,
            env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},capture_output=True,text=True,timeout=45)
        output=proc.stdout+'\n'+proc.stderr
        self.assertEqual(proc.returncode,0,output);self.assertIn('A61_NATIVE_OK',output)


def native():
    from PySide6.QtCore import Qt, QSettings, QTimer, QEvent
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QLabel,
        QTreeWidget,QTreeWidgetItem,QDockWidget,QLineEdit,QAbstractItemView)
    from PySide6.QtTest import QTest
    import tempfile
    app=QApplication.instance() or QApplication([])
    rows=targets()
    with tempfile.TemporaryDirectory() as tmp:
        window=QMainWindow();window.config=QSettings(str(Path(tmp)/'ui.ini'),QSettings.Format.IniFormat)
        window.api=NS(_batch=object(),running=False,settings={},planning_targets=lambda:('synthetic.n5jobs',rows))
        window._worker=None;window._job_controls_running=False;window._basic_active=False;window._active_id='JOB-003'
        window._a58_installed=True;window._a55_columns=(5,6);window._a58_columns=(7,8,9);window._a58_estimates={}
        dock=QDockWidget('Jobber',window);host=QWidget(dock);left=QVBoxLayout(host);dock.setWidget(host)
        window.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea,dock)
        window.job_search=QLineEdit(host);left.addWidget(window.job_search)
        tree=QTreeWidget(host);window.jobs_tree=tree;left.addWidget(tree)
        tree.setHeaderLabels(['Jobb','Navn / uttrekk','Status','Work','%','A270 sist kontrollert','A280 sist kontrollert','A270 plan','A280 plan','Indeksanslag'])
        tree.setRootIsDecorated(False);tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        def rebuild():
            with __import__('PySide6.QtCore',fromlist=['QSignalBlocker']).QSignalBlocker(tree):
                tree.clear()
                for t in rows:
                    item=QTreeWidgetItem([t.job_id,t.name,'Klar','Utkast','0%','Ikke undersøkt','Ikke undersøkt'])
                    item.setData(0,Qt.ItemDataRole.UserRole,t.job_id);tree.addTopLevelItem(item)
                tree.setCurrentItem(tree.topLevelItem(2))
        rebuild()
        page=QWidget(window);v=QVBoxLayout(page);v.addWidget(QLabel('Oversikt over aktiv jobb'))
        window.overview_storage=QLabel('Source / Work',page);v.addWidget(window.overview_storage);v.addStretch(1);window.setCentralWidget(page)
        window._toolbar=window.addToolBar('Kjør');window.save_as_action=QAction('Lagre jobbliste som…',window)
        window.new_job_action=QAction('Ny jobb',window);window._toolbar.addAction(window.new_job_action)
        calls=[];window.save_as_action.triggered.connect(lambda:calls.append('saved'))
        assert ui.install(window);controller=window._a61_advanced
        assert ui.install(window) and window._a61_advanced is controller
        window.resize(1250,800);window.show();app.processEvents()
        assert controller.panel is not None and controller.panel.parentWidget() is page
        assert window.save_as_action in window._toolbar.actions();window.save_as_action.trigger();assert calls==['saved']
        assert tree.header().visualIndex(controller.marker)==0
        assert tree.currentItem().data(0,Qt.ItemDataRole.UserRole)=='JOB-003'
        item=tree.topLevelItem(0); rect=tree.visualItemRect(item)
        pos=__import__('PySide6.QtCore',fromlist=['QPoint']).QPoint(tree.columnViewportPosition(controller.marker)+10,rect.center().y())
        QTest.mouseClick(tree.viewport(),Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,pos)
        assert controller.marks.ids()==('JOB-001',),controller.marks.ids()
        assert tree.currentItem().data(0,Qt.ItemDataRole.UserRole)=='JOB-003'
        controller.mark_all.click();assert len(controller.marks.ids())==3
        tree.topLevelItem(1).setHidden(True);controller.refresh_marks();assert '1 skjult' in controller.count_label.text()
        with patch.object(planner,'open_planner') as opened:
            controller.bulk.click();assert opened.call_args.kwargs['selected_ids']==('JOB-001','JOB-002','JOB-003')
            controller.inspect_button.click();assert opened.call_args.kwargs=={'selected_ids':('JOB-003',),'inspect':True}
        rebuild();controller.refresh();assert all(tree.topLevelItem(i).checkState(controller.marker)==Qt.CheckState.Checked for i in range(3))
        col=window._a55_columns[0]; assert tree.isColumnHidden(col)
        controller.change_column('metadata_status',col,True);assert not tree.isColumnHidden(col)
        assert json.loads(window.config.value(ui.COLUMN_SETTINGS))['visible']['metadata_status'] is True
        window.api.running=True;controller.refresh();assert not controller.bulk.isEnabled() and not controller.index_checks[0].isEnabled()
        assert controller.marks.ids()==('JOB-001','JOB-002','JOB-003')
        window.api.running=False;controller.refresh()
        # UI sends a precise proposal through the existing shared API path.
        with patch.object(planner,'apply') as applied:
            # The fixture's profile may include A270 already. A click toggles
            # its actual state; it must not always be expected to add A270.
            before=controller.index_checks[0].isChecked()
            documents=controller.index_checks[1].isChecked()
            assert before==(plan.A270 in rows[2].operations)
            assert documents==(plan.A280 in rows[2].operations)
            controller.index_checks[0].click();args=applied.call_args.args
            expected=plan.index_choices(rows[2].operations,metadata=not before,documents=documents)
            assert args[2]==(rows[2],) and args[3]=={'JOB-003':expected}
        # Actual event-loop shutdown followed by explicit native deletion.
        from shiboken6 import delete
        errors=[]
        old_hook=sys.excepthook
        sys.excepthook=lambda *args:errors.append(args[1])
        try:
            QTimer.singleShot(0,window.close)
            QTimer.singleShot(100,app.quit)
            app.exec()
            assert controller._stopped
            controller.dispose()
            assert controller.eventFilter(tree,QEvent(QEvent.Type.Destroy)) is False
            delete(tree)
            assert controller.eventFilter(window,QEvent(QEvent.Type.Destroy)) is False
            delete(window)
            app.processEvents()
            assert not errors,errors
        finally:sys.excepthook=old_hook
    print('A61_NATIVE_OK')


if __name__=='__main__':
    if '--native' in sys.argv: native()
    else: unittest.main()
