import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from importlib.util import find_spec

from app.format_assessment_v0111_a2 import FORMAT_SOURCE_NASJONALARKIVET, FORMAT_SOURCE_ARKADE_RAF
from app.validation_findings_v031_a4 import levels
from app.basic_multijob_v022_a1_2 import basic_selector_visible
from gui_qt.extraction_navigation_v031_a5 import neighbor, ExtractionWindowMemory
from noark5_workflow.reporting.qa_format_profile_v031_a5 import apply_profile, HISTORICAL_SOURCE
from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index, review_page
from noark5_workflow.reporting.qa_review_v021_a13 import finding_key


class ProfileNavigationTests(unittest.TestCase):
    def test_step_five(self):
        self.assertEqual(neighbor('overview',1),'extraction')
        self.assertEqual(neighbor('extraction',-1),'overview')
        self.assertIsNone(neighbor('extraction',1))
        self.assertTrue(basic_selector_visible(1,'extraction'))

    def test_separate_geometry_memory(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        saved = {}
        config = SimpleNamespace(value=saved.get, setValue=saved.__setitem__)

        class Window:
            def __init__(self, geometry):
                self.geometry=geometry
                self.config=config
                self._a14_window_positions=SimpleNamespace(_save_main=Mock())
                self.minimized=False
            def saveGeometry(self):return self.geometry
            def restoreGeometry(self,value):self.geometry=value;return True
            def showMaximized(self):self.geometry='maximized'
            def isMinimized(self):return self.minimized

        w=Window('ordinary-normal')
        memory=ExtractionWindowMemory(w)
        memory.enter()
        self.assertEqual(w.geometry,'maximized')
        self.assertTrue(w._a5_extraction_geometry_active)
        w.geometry='user-extraction-medium'
        memory.enter()  # Repeated refresh must not take a new snapshot.
        memory.leave()
        self.assertEqual(w.geometry,'ordinary-normal')
        self.assertFalse(w._a5_extraction_geometry_active)
        self.assertEqual(saved[memory.key],'user-extraction-medium')
        # New session with independently maximized ordinary window.
        w=Window('ordinary-maximized')
        memory=ExtractionWindowMemory(w)
        memory.enter()
        self.assertEqual(w.geometry,'user-extraction-medium')
        w.geometry='user-extraction-small'
        w.minimized=True
        memory.leave()
        self.assertEqual(w.geometry,'ordinary-maximized')
        self.assertEqual(saved[memory.key],'user-extraction-medium')

    def test_geometry_snapshot_precedes_page_layout_change(self):
        from unittest.mock import Mock
        w=Mock()
        w.config=None
        w._a14_window_positions=None
        w.isMinimized.return_value=False
        w.restoreGeometry.return_value=True
        memory=ExtractionWindowMemory(w)
        memory.enter(b'ordinary-before-change')
        memory.leave(b'extraction-before-change')
        w.restoreGeometry.assert_called_once_with(b'ordinary-before-change')
        self.assertEqual(memory.extraction,b'extraction-before-change')
        w.saveGeometry.assert_not_called()

    def test_profile_replaces_not_reinterprets_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            ref='external_evidence/arkade5/IM/normalized/pronom_statistics.json'
            p=root/ref;p.parent.mkdir(parents=True)
            p.write_text(json.dumps({'evidence_type':'arkade5_pronom_format_statistics',
                'csv':{'rows':[{'Format-ID':'fmt/16','Antall':'12','RAF-220301':'Ikke gyldig'},
                               {'Format-ID':'fmt/999999','Antall':'3','RAF-220301':'Gyldig'},
                               {'Format-ID':'fmt/999999','Antall':'4','RAF-220301':'Ikke gyldig'},
                               {'Format-ID':'UNKNOWN','Antall':'2','RAF-220301':'Ikke gyldig'}]}}),encoding='utf-8')
            raw=p.read_bytes()
            old=dict(source=HISTORICAL_SOURCE,test_id='RAF-220301:fmt/16',severity='REVIEW',
                     message='Historisk',file='',context='',lines=[],source_ref=ref)
            other=dict(old,source='Arkade 5',test_id='N5.32',message='Referansefeil')
            depot=root/'report.json';depot.write_text('{}')
            (root/'job.json').write_text(json.dumps({'file_type':'dwm-work-job','job_uid':'test'}))
            snap={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1',
                  'work_identity':{'job_uid':'test'},'dwm_report_source':'report.json',
                  'arkade':{'source':'external_evidence/arkade5/IM/normalized/results.json'},
                  'evidence_manifest':[{'kind':'external','path':ref,'sha256':hashlib.sha256(raw).hexdigest()},
                       {'kind':'dwm_depot','path':'report.json','sha256':hashlib.sha256(depot.read_bytes()).hexdigest()}],
                  'findings':[old,other],'full_finding_count':2,'findings_complete':True}
            projected=apply_profile(root,snap,FORMAT_SOURCE_NASJONALARKIVET)
            meta=projected['format_assessment']
            self.assertEqual(meta['accepted_observations'],12)
            self.assertEqual(meta['review_groups'],2)
            self.assertEqual(meta['observations'],21)
            self.assertEqual(projected['full_finding_count'],3)
            self.assertEqual(len(snap['findings']),2)
            self.assertEqual(p.read_bytes(),raw)
            self.assertIn(other,projected['findings'])
            self.assertTrue(all(r['source']!=HISTORICAL_SOURCE for r in projected['findings']))
            derived=projected['findings'][1:]
            self.assertEqual({r['observation_count'] for r in derived},{7,2})
            self.assertTrue(all(levels(r,{},'5.0')==(9,) and r['severity']=='REVIEW' for r in derived))
            self.assertEqual(apply_profile(root,snap,FORMAT_SOURCE_ARKADE_RAF)['findings'],snap['findings'])
            # Profile-specific index is a distinct binding and includes verified PRONOM source.
            info=build_paged_index(root,projected)
            self.assertEqual(info['finding_count'],3)
            self.assertEqual(info['format_assessment'],meta)
            self.assertIn(ref,[r['path'] for r in info['source_files']])
            self.assertEqual(review_page(root,info)['total'],3)
            original=build_paged_index(root,snap)
            self.assertNotEqual(info['index_relative_path'],original['index_relative_path'])
            p.write_bytes(raw+b' ')
            with self.assertRaises(ValueError):build_paged_index(root,projected)

    def test_missing_not_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            view=apply_profile(Path(tmp),{'findings':[]},FORMAT_SOURCE_NASJONALARKIVET)
            self.assertFalse(view['format_assessment']['available'])
            self.assertNotIn('accepted_observations',view['format_assessment'])

    @unittest.skipUnless(find_spec('PySide6') is not None, 'PySide6 ikke installert')
    def test_native_step5_routes_and_context(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from types import SimpleNamespace
        from unittest.mock import Mock
        from PySide6.QtWidgets import QApplication,QWidget,QVBoxLayout,QHBoxLayout,QPushButton,QMainWindow,QStackedWidget
        from PySide6.QtCore import QTimer
        from gui_qt.extraction_navigation_v031_a5 import install_basic_home
        app=QApplication.instance() or QApplication([])
        win=QMainWindow();stack=QStackedWidget(win);win.setCentralWidget(stack)
        control=QWidget();start=QWidget();stack.addWidget(control);stack.addWidget(start)
        outer=QVBoxLayout(control)
        win.resize(700,650)
        win.api=SimpleNamespace(running=False)
        win._active_id=win._basic_job_id='JOB-001';win._basic_active=True
        win._a2_navigation=QHBoxLayout();outer.addLayout(win._a2_navigation)
        win._a2_step_buttons={};win._a2_step_groups={}
        for key in ('source','work','run','overview'):
            b=QPushButton(key,win);b.setCheckable(True);win._a2_navigation.addWidget(b)
            win._a2_step_buttons[key]=b
            page=QWidget(control);QVBoxLayout(page);outer.addWidget(page)
            if key!='overview':win._a2_step_groups[key]=page
            else:win._a2_overview_page=page
        overview=win._a2_overview_page
        win.a11_basic_button=QPushButton('Finn flere',overview);overview.layout().addWidget(win.a11_basic_button)
        win.a11_source_button=QPushButton('Finn flere',win._a2_step_groups['source'])
        win._a2_step_groups['source'].layout().addWidget(win.a11_source_button)
        win.a3_basic_qa_button=QPushButton('Funnvurdering',overview);overview.layout().addWidget(win.a3_basic_qa_button)
        win._a3_open_qa=Mock()
        win._basic_timer=QTimer(win)
        win._a2_current_step='overview'
        def select(step):
            win._a2_current_step=step
            overview.setVisible(step=='overview')
            for key,page in win._a2_step_groups.items():page.setVisible(key==step)
        win._a2_set_step=select
        win._a3_move_step=lambda d:win._a2_set_step(getattr(win,'_a3_neighbor_step',neighbor)(win._a2_current_step,d))
        launch=Mock();open_home=Mock();route=Mock();review=Mock()
        target=SimpleNamespace(job_id='JOB-001',name='Synthetic',uid='uid',work='work')
        binding=('joblist',target)
        entry=QPushButton('Validering',overview);overview.layout().addWidget(entry)
        from gui_qt.extraction_home_v031_a5 import data as home_data
        from unittest.mock import patch
        from PySide6.QtTest import QTest
        snap=SimpleNamespace(job_id='JOB-001',job_name='Synthetic',report={'summary':{},'archive_parts':[]},metadata={'current':{}})
        model=home_data.project(snap,'5.0',{'files':2,'scope':'DOKUMENTER'},123,'Nasjonalarkivet')
        win.show();app.processEvents()
        with patch.object(home_data,'load',return_value=model):
            install_basic_home(win,overview,entry,open_home,launch,context=lambda:(binding,'Nasjonalarkivet'),route=route,review=review)
            app.processEvents()
            ordinary=win.normalGeometry()
            win._a3_move_step(1)
            app.processEvents()
            self.assertTrue(win.isMaximized())
            panel=win._a5_extraction_panel
            for _ in range(100):
                if panel.worker is None:break
                QTest.qWait(10)
            self.assertIsNone(panel.worker)
            self.assertIs(panel.model,model)
            self.assertTrue(panel.isVisible())
            self.assertFalse(panel.isWindow())
            self.assertIsNone(win.findChild(QPushButton,'v031_a5_extraction_home_basic'))
            panel.buttons['quality'].click()
            route.assert_called_once_with(binding,'quality','',model)
            route.reset_mock()
            self.assertEqual(panel.structure.rowCount(),9)
            panel.structure.selectRow(8)
            route.assert_not_called()
            panel.structure.cellDoubleClicked.emit(8,1)
            route.assert_called_once_with(binding,'level:9','',model)
            route.reset_mock()
            panel.structure.cellDoubleClicked.emit(4,0)
            route.assert_called_once_with(binding,'level:5','',model)
            route.reset_mock()
            self.assertTrue(panel.resume_review.isVisible())
            self.assertTrue(panel.resume_review.isEnabled())
            win._a3_move_step(1)
            review.assert_called_once_with('structure')
            review.reset_mock()
            panel.resume_review.click()
            review.assert_called_once_with()
            review.reset_mock()
            win._a6_review_step.click()
            review.assert_called_once_with('structure')
            self.assertIs(panel.model,model)
            self.assertEqual(win._a2_current_step,'extraction')
            # User chooses a non-maximized extraction geometry; the close
            # action must return to 4 and restore ordinary geometry.
            win.showNormal();win.resize(760,600);app.processEvents()
            chosen=win.geometry()
            self.assertTrue(panel.close_button.isVisible())
            panel.close_button.click();app.processEvents()
            self.assertEqual(win._a2_current_step,'overview')
            self.assertFalse(win.isMaximized())
            self.assertEqual(win.normalGeometry().size(),ordinary.size())
            win._a3_move_step(1);app.processEvents()
            self.assertFalse(win.isMaximized())
            self.assertEqual(win.geometry().size(),chosen.size())
            stack.setCurrentWidget(start);app.processEvents()
            self.assertEqual(win._a2_current_step,'overview')
            self.assertEqual(win.normalGeometry().size(),ordinary.size())
            stack.setCurrentWidget(control);app.processEvents()
            self.assertFalse(panel.isVisible())
            win._a3_move_step(1);app.processEvents()
        self.assertTrue(win.a11_basic_button.isHidden())
        self.assertTrue(win.a3_basic_qa_button.isHidden())
        self.assertEqual(win._a2_step_buttons['extraction'].text(),'5. Uttrekksoversikt')
        open_home.assert_not_called()
        win.api.running=True;win._basic_timer.timeout.emit()
        self.assertTrue(win.a11_source_button.isHidden())
        self.assertFalse(win._a2_step_buttons['extraction'].isEnabled())
        win.api.running=False;win._a3_move_step(-1)
        self.assertEqual(win._a2_current_step,'overview')
        self.assertTrue(panel.isHidden())
        win.close()
