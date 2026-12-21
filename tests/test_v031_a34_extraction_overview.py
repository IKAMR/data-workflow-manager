"""Saved-year aggregation and no-index start regressions."""
import unittest
from importlib.util import find_spec
from types import SimpleNamespace as NS, ModuleType
from unittest.mock import patch
import sys
from app.extraction_home_v031_a5 import annual_overview,panel_layout,proportional_sizes,part_count_values,PART_COUNT_COLUMNS
from test_v030_a7_run_ui import method

class OverviewTests(unittest.TestCase):
    def test_compact_top_only_on_review_surfaces(self):
        from gui_qt.extraction_navigation_v031_a5 import compact_control_top
        defaults=dict(basic=True,visible=True,maximized=True,requested=True)
        for step in ('source','work','run'):
            self.assertFalse(compact_control_top(step,**defaults))
        for step in ('overview','extraction','review','combined'):
            self.assertTrue(compact_control_top(step,**defaults))
        self.assertFalse(compact_control_top('overview',**{**defaults,'maximized':False}))
        self.assertFalse(compact_control_top('extraction',**{**defaults,'requested':False}))
        self.assertTrue(compact_control_top('extraction',**{**defaults,'maximized':False}))
        for key in ('basic','visible','has_jobs'):
            self.assertFalse(compact_control_top('extraction',**{**defaults,key:False}))
        self.assertFalse(compact_control_top('extraction',**defaults,busy=True))

    def test_part_table_contains_all_four_saved_counts(self):
        from app.extraction_home_v031_a5 import project
        from test_v031_a5_extraction_home import snapshot
        snap=snapshot()
        snap.report['archive_parts'][0].update(folder_count=0,document_description_count=3)
        model=project(snap,'5.0')
        self.assertEqual(tuple(k for _,k in PART_COUNT_COLUMNS),('folders','registrations','descriptions','objects'))
        self.assertEqual(part_count_values(model['parts'][0]),(0,2,3,4))
        self.assertEqual(part_count_values(model['parts'][1]),(None,5,None,None))

    def test_preset_topology_and_geometry(self):
        self.assertEqual(panel_layout('parts')[:4],('side','vertical',('structure','years'),'parts'))
        self.assertEqual(panel_layout('years')[3],'years')
        self.assertGreater(panel_layout('years')[-1][0],60)
        self.assertEqual(panel_layout('tables')[-1],(100,0))
        self.assertEqual(panel_layout('balanced')[-1],(48,52))
        self.assertEqual(panel_layout('parts',True)[0],'stack')
        self.assertEqual(proportional_sizes((46,54),1800),[828,972])
        self.assertEqual(proportional_sizes((500,1000),900),[300,600])

    def part(self, values, total):
        return {'folders':total,'years':[{'key':'folder','counts':values}]}

    def test_disjoint_complete_years_aggregate_without_inventing_missing_data(self):
        rows, remaining=annual_overview([self.part({'2020':3},3),self.part({'2021':6},6)])
        self.assertEqual([r['folder'] for r in rows],[3,6])
        self.assertNotIn('folder',rows[0]['partial'])
        self.assertIsNone(rows[0]['registration'])
        self.assertEqual(remaining['folder'],0)

    def test_partial_series_preserves_subtotal_and_unknown(self):
        rows, remaining=annual_overview([self.part({'2020':3},5),self.part({'2021':6},10)])
        self.assertEqual([r['folder'] for r in rows],[3,6])
        self.assertIn('folder',rows[0]['partial'])
        self.assertEqual(remaining['folder'],6)
        rows, remaining=annual_overview([self.part({'2020':3},5),self.part(None,8)])
        self.assertEqual(rows[0]['folder'],3)
        self.assertIn('folder',rows[0]['partial'])
        self.assertIsNone(remaining['folder'])

    def test_no_index_skips_dialog_for_single_and_batch_but_binds_approval(self):
        for n in (1,3):
            targets=tuple(NS(job_id=f'JOB-{i}',profile='noark5',operations=('A265',)) for i in range(n))
            snapshot=NS(path='jobs',targets=targets,limits='limits',policy='policy')
            widgets=ModuleType('PySide6.QtWidgets');widgets.QDialog=object()
            guard=ModuleType('gui_qt.index_windows_v030_a17');guard.blocked=lambda w:False
            guard.wait_dialog=lambda d:self.fail('unexpected planner')
            before=method('run_planning_v027_a58.py','before_start',
                {'_busy':lambda w:False,'survey':NS(scope=lambda api:snapshot),
                 'plan':NS(A270='A270',A280='A280'),
                 '_dialog':lambda *a,**k:self.fail('unexpected planner')})
            with patch.dict(sys.modules,{'PySide6':ModuleType('PySide6'),
                 'PySide6.QtWidgets':widgets,'gui_qt.index_windows_v030_a17':guard}):
                w=NS(api=object())
                self.assertTrue(before(w,[(t.job_id,False,False) for t in targets]))
                self.assertEqual(w._a58_approved,('jobs',targets,'limits','policy'))

class NativeOverviewTests(unittest.TestCase):
    @unittest.skipUnless(find_spec('PySide6'), 'PySide6 ikke installert')
    def test_compact_top_reuses_selector_and_restores_controls(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QMainWindow,QWidget,QGroupBox,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox
        from gui_qt.extraction_navigation_v031_a5 import CompactControlTop
        app=QApplication.instance() or QApplication([])
        w=QMainWindow()
        bar=w.addToolBar('Navigasjon');host=QWidget(bar);toolbar=QHBoxLayout(host);bar.addWidget(host)
        for attr,label in (('v020_home_button','Startside'),('a52_insight_button','Innsyn'),
                           ('v020_profile_label','Profil'),('v020_section_label','Kontroll')):
            button=QPushButton(label,host);setattr(w,attr,button);toolbar.addWidget(button)
        toolbar.addStretch(1)
        setup=QPushButton('Setup',host);toolbar.addWidget(setup)
        mode=QPushButton('Avansert modus',host);toolbar.addWidget(mode)
        content=QWidget(w);body=QVBoxLayout(content);w.setCentralWidget(content)
        group=QGroupBox('Uttrekk');body.addWidget(group);w.v022_selector_group=group
        outer=QVBoxLayout(group);row=QHBoxLayout();outer.addLayout(row)
        w.v022_selector_caption=QLabel('Bytt uttrekk:',group);row.addWidget(w.v022_selector_caption)
        current=QLabel('Aktiv',group);row.addWidget(current,1)
        combo=QComboBox(group);w.v022_job_selector=combo
        combo.addItem('JOB-001 · A','JOB-001');combo.addItem('JOB-002 · B','JOB-002')
        row.addWidget(combo,1)
        add=QPushButton('Legg til uttrekk',group);row.addWidget(add)
        save=QPushButton('Lagre',group);w.v022_save_job_button=save;row.addWidget(save)
        row.addWidget(QPushButton('Lagre som',group))
        w.v022_registration_status=QLabel('Status: ferdig',group);outer.addWidget(w.v022_registration_status)
        w.v022_joblist_status=QLabel('Lagret',group);outer.addWidget(w.v022_joblist_status)
        state=NS(job_list_path='jobs.n5jobs');w.api=NS(workspace=lambda:state)
        w._v022_refresh_selector=lambda **_:group.show()
        calls=[];combo.currentIndexChanged.connect(calls.append)
        w.show();app.processEvents();top=CompactControlTop(w)
        self.assertTrue(top.available)
        top.set_active(True)
        self.assertIs(combo.parentWidget(),host)
        self.assertTrue(group.isHidden());self.assertTrue(w.v020_home_button.isHidden())
        self.assertTrue(w.a52_insight_button.isHidden());self.assertFalse(setup.isHidden());self.assertFalse(mode.isHidden())
        self.assertTrue(save.isHidden())
        combo.setCurrentIndex(1)
        self.assertEqual(calls,[1]);self.assertEqual(combo.currentData(),'JOB-002')
        w._v022_refresh_selector(force=True)
        self.assertTrue(group.isHidden())
        w._v022_save_failed=True;top.refresh();self.assertFalse(save.isHidden());self.assertEqual(save.text(),'Lagre på nytt')
        w._v022_save_failed=False;state.job_list_path='';top.refresh();self.assertFalse(save.isHidden())
        top.set_active(False)
        self.assertIs(combo.parentWidget(),group);self.assertEqual(row.indexOf(combo),2)
        self.assertFalse(group.isHidden());self.assertFalse(w.v020_home_button.isHidden())
        self.assertEqual(combo.currentData(),'JOB-002');self.assertEqual(save.text(),'Lagre')
        self.assertEqual(w.v022_selector_caption.text(),'Bytt uttrekk:')
        top.set_active(True);top.set_active(False)
        w.close()

    @unittest.skipUnless(find_spec('PySide6'), 'PySide6 ikke installert')
    def test_fit_and_navigation_remain_outside_scroll(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from tempfile import TemporaryDirectory
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication
        from gui_qt.extraction_home_v031_a5 import ExtractionHomePanel
        from app.extraction_home_v031_a5 import project
        from test_v031_a5_extraction_home import snapshot
        app=QApplication.instance() or QApplication([])
        with TemporaryDirectory() as tmp:
            fmt=QSettings.Format.IniFormat
            with patch('gui_qt.extraction_home_v031_a5.QSettings', side_effect=lambda *a:QSettings(tmp+'/local.ini',fmt)), \
                 patch('PySide6.QtCore.QSettings', side_effect=lambda *a:QSettings(tmp+'/local.ini',fmt)):
                panel=ExtractionHomePanel()
                panel.resize(1800,650)
                panel.close_button.show()
                panel.resume_review.show()
                panel.show()
                model=project(snapshot(),'5.0',{'files':30,'scope':'DOKUMENTER'},10000,'Synthetic')
                model['parts'][0]['title']='En lengre arkivdeltittel til kolonneprøving'
                model['parts'][0]['folders']=0;model['parts'][0]['descriptions']=3
                model['parts'][0]['period_start']='2004-01-01';model['parts'][0]['period_end']='2009-12-31'
                panel._show_model(model)
                app.processEvents()
                self.assertEqual(panel.parts.columnCount(),11)
                self.assertEqual(panel.parts.horizontalHeaderItem(10).text(),'Periodevurdering')
                self.assertEqual(panel.parts.horizontalHeaderItem(3).text(),'Mapper')
                self.assertEqual(panel.parts.horizontalHeaderItem(5).text(),'Dok.beskr.')
                from PySide6.QtCore import Qt
                r=next(i for i in range(panel.parts.rowCount()) if panel.parts.item(i,0).data(Qt.ItemDataRole.UserRole)==0)
                self.assertEqual([int(panel.parts.item(r,c).data(Qt.ItemDataRole.DisplayRole)) for c in range(3,7)],[0,2,3,4])
                # Simulated automatic geometry changes may never lock widths.
                panel.structure_fit.reset();panel.parts_fit.reset()
                panel.structure.setColumnWidth(0,100)
                app.processEvents()
                self.assertFalse(panel.structure_fit.manual)
                panel.structure_fit.apply()
                self.assertGreaterEqual(panel.structure.columnWidth(0),
                    panel.structure.fontMetrics().horizontalAdvance('Klassifikasjonssystemer'))
                self.assertGreaterEqual(panel.parts.columnWidth(0),panel.parts.fontMetrics().horizontalAdvance(model['parts'][0]['title']))
                self.assertGreaterEqual(panel.parts.columnWidth(2),panel.parts.fontMetrics().horizontalAdvance('2004-01-01 – 2009-12-31'))
                self.assertFalse(panel.evidence_scroll.isAncestorOf(panel.close_button))
                self.assertTrue(panel.evidence_scroll.isAncestorOf(panel.annual_chart))
                self.assertLessEqual(panel.close_button.mapTo(panel,panel.close_button.rect().bottomLeft()).y(),panel.height())
                # Presets reparent existing panels without changing selected scope.
                from gui_qt.analysis_overview_v030_a22 import selected
                panel.parts.selectRow(0)
                scope=selected(panel.parts)
                self.assertEqual(len(panel.layout_buttons),4)
                from app.extraction_dashboard_v031_a35 import chart_orientation
                panel.layout_buttons['parts'].click()
                app.processEvents()
                self.assertEqual(selected(panel.parts),scope)
                self.assertEqual(panel.annual_chart.horizontal,
                    chart_orientation(panel.annual_chart.width(),panel.annual_chart.height())=="horizontal")
                if panel._layout_mode[0]!='small':
                    self.assertIs(panel.parts_box.parentWidget(),panel.outer_split)
                    self.assertIs(panel.annual_box.parentWidget(),panel.split)
                    self.assertGreaterEqual(panel.split.width(),360)
                    sizes=panel.outer_split.sizes()
                    self.assertGreater(sizes[0]/sum(sizes),.30)
                self.assertTrue(panel.layout_buttons['parts'].isChecked())
                panel.layout_buttons['years'].click()
                app.processEvents()
                self.assertIs(panel.outer_split.widget(0),panel.annual_box)
                self.assertTrue(panel.layout_buttons['years'].isChecked())
                self.assertEqual(panel.annual_chart.horizontal,
                    chart_orientation(panel.annual_chart.width(),panel.annual_chart.height())=="horizontal")
                self.assertEqual(selected(panel.parts),scope)
                panel.part_search.setText('no match')
                self.assertEqual(sum(not panel.parts.isRowHidden(i) for i in range(panel.parts.rowCount())),1)
                panel.focus_choice.setCurrentIndex(panel.focus_choice.findData('years'))
                self.assertTrue(panel.parts_box.isHidden())
                self.assertFalse(panel.annual_box.isHidden())
                panel.layout_buttons['tables'].click()
                self.assertTrue(panel.annual_box.isHidden())
                self.assertFalse(panel.parts_box.isHidden())
                self.assertEqual(selected(panel.parts),scope)
                panel.compact_button.setChecked(True)
                self.assertTrue(panel.identity.isHidden())
                panel.compact_button.setChecked(False)
                self.assertFalse(panel.identity.isHidden())
                panel.close()

if __name__=='__main__':unittest.main()
