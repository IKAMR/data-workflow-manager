import hashlib,json,tempfile,unittest
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from app.extraction_home_v031_a5 import project,inventory_bytes,layout_mode

def snapshot():
    return SimpleNamespace(job_id='JOB-001',job_name='Synthetic',report={
        'summary':{'archive_count':1,'archive_part_count':2,'folder_count':0},
        'archive_parts':[{'archive_part':{'system_id':'p1','title':'A','document_medium':'Elektronisk'},
                          'registration_count':2,'document_object_count':4},
                         {'archive_part':{'system_id':'p2','title':'B'},'registration_count':5}]},
        metadata={'current':{'owner_org':'Depot','period_start':'1999','period_end':'2023'}})

class HomeTests(unittest.TestCase):
    def test_responsive_breakpoints_follow_width_and_font(self):
        self.assertEqual(layout_mode(760,10),'small')
        self.assertEqual(layout_mode(1100,10),'medium')
        self.assertEqual(layout_mode(1800,10),'large')
        self.assertEqual(layout_mode(1100,15),'small')
        self.assertEqual(layout_mode(1800,18),'medium')

    def test_project_preserves_unknown_and_zero(self):
        m=project(snapshot(),'5.0',{'files':3,'scope':'DOKUMENTER'},123,'Chosen')
        self.assertEqual(dict(m['counts'])['Mapper'],0)
        self.assertIsNone(dict(m['counts'])['Klasser'])
        self.assertEqual(m['parts'][1]['registrations'],5)
        self.assertIsNone(m['parts'][1]['objects'])
        self.assertEqual(m['size'],123)
        self.assertEqual(m['scope'],'DOKUMENTER')
        self.assertEqual(m['profile'],'Chosen')
        self.assertIsNone(project(snapshot(),'5.0')['files'])

    def test_saved_inventory_exact_digest_and_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve(strict=True);folder=root/'run';folder.mkdir()
            data=b'{"path":"dokumenter/a","size":120}\n{"path":"dokumenter/b","size":3}\n'
            path=folder/'file_inventory.jsonl';path.write_bytes(data)
            m=folder/'manifest.json'
            m.write_text(json.dumps({'inventory_sha256':hashlib.sha256(data).hexdigest()}))
            inv={'manifest':'run/manifest.json','manifest_sha':hashlib.sha256(m.read_bytes()).hexdigest(),'files':2}
            ctx=SimpleNamespace(work=root)
            self.assertEqual(inventory_bytes(ctx,inv),123)
            with self.assertRaises(ValueError):inventory_bytes(ctx,{**inv,'files':3})
            path.write_bytes(data.replace(b'120',b'121'))
            with self.assertRaises(ValueError):inventory_bytes(ctx,inv)

    @unittest.skipUnless(find_spec('PySide6') is not None, 'PySide6 ikke installert')
    def test_qt_home_and_route(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import QTimer
        from gui_qt.extraction_home_v031_a5 import ExtractionHome
        app=QApplication.instance() or QApplication([])
        m=project(snapshot(),'5.0',{'files':2,'scope':'DOKUMENTER'},128000000000,'Nasjonalarkivet')
        target=SimpleNamespace(job_id='JOB-001',name='Synthetic',work='work',uid='uid')
        with patch('gui_qt.extraction_home_v031_a5.data.load',return_value=m):
            d=ExtractionHome(target,'Nasjonalarkivet')
            def click():
                if d.worker is not None:QTimer.singleShot(10,click);return
                d.buttons['quality'].click()
            QTimer.singleShot(10,click)
            QTimer.singleShot(3000,d.reject)
            d.exec()
            self.assertEqual(d.choice,'quality')
            self.assertIn('128.00 GB',d.cards['size'].text())
            self.assertEqual(d.parts.rowCount(),2)
            self.assertEqual(d.structure.rowCount(),9)
            self.assertIn('Nasjonalarkivet',d.scope.text())
            d.deleteLater()

    @unittest.skipUnless(find_spec('PySide6') is not None, 'PySide6 ikke installert')
    def test_basic_entry_routes_exact_job(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QMainWindow,QWidget,QVBoxLayout,QPushButton
        from gui_qt import validation_workspace_v030_a1 as gui, navigation_v027_a45 as nav
        app=QApplication.instance() or QApplication([])
        w=QMainWindow();w._toolbar=w.addToolBar('Synthetic')
        page=QWidget(w);QVBoxLayout(page);w.setCentralWidget(page);w._a2_overview_page=page
        w._a45_navigation_installed=True;w._basic_active=True
        w._active_id=w._basic_job_id='JOB-001'
        target=SimpleNamespace(job_id='JOB-001',uid='uid-1',name='Synthetic',profile='noark5',work='Work/a',status='Ferdig')
        state=[target]
        w.api=SimpleNamespace(settings={},running=False,planning_targets=lambda:('jobs.n5jobs',tuple(state)))
        old=QPushButton('Resultatvisninger',page);old.setObjectName('a45_workspace_classic');page.layout().addWidget(old)
        def fake(*args):
            return SimpleNamespace(choice='classic',exec=lambda:None,setStyleSheet=lambda _:None,setFont=lambda _:None)
        with patch('gui_qt.extraction_home_v031_a5.ExtractionHome',side_effect=fake) as home, \
            patch('gui_qt.validation_workspace_v030_a1.exec_guided',side_effect=lambda d,*_,**kw:d.exec()), \
            patch('gui_qt.appearance_v0110_a3.stylesheet_for',return_value=''), \
            patch.object(nav,'open_workspace') as opened, patch.object(nav,'info') as info:
            self.assertTrue(gui.install(w))
            primary=page.findChild(QPushButton,'v031_a5_extraction_home_basic')
            self.assertIsNotNone(primary)
            self.assertTrue(old.isHidden())
            primary.click()
            self.assertEqual(home.call_args.args[0],target)
            opened.assert_called_once_with(w,'classic')
            w.api.running=True
            primary.click()
            self.assertEqual(home.call_count,1)
            info.assert_called_once()
        w.close()


    @unittest.skipUnless(find_spec('PySide6') is not None, 'PySide6 ikke installert')
    def test_embedded_context_replaces_old_worker_and_preserves_route(self):
        import os, threading, time
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication, QWidget
        from PySide6.QtTest import QTest
        from gui_qt.extraction_home_v031_a5 import ExtractionHomePanel
        app=QApplication.instance() or QApplication([])
        host=QWidget();panel=ExtractionHomePanel(host)
        a=SimpleNamespace(job_id='JOB-001',name='A',work='a',uid='uid-a')
        b=SimpleNamespace(job_id='JOB-002',name='B',work='b',uid='uid-b')
        entered=threading.Event()
        m=project(snapshot(),'5.0',{'files':2,'scope':'DOKUMENTER'},123,'Chosen')
        def load(work,*args,cancelled,progress,include_review=True):
            if work=='a':
                entered.set()
                while not cancelled():threading.Event().wait(.005)
                return dict(m,files=999)
            return dict(m,job='JOB-002',files=2)
        try:
            with patch('gui_qt.extraction_home_v031_a5.data.load',side_effect=load):
                panel.set_context(('list',a),'Chosen');panel.set_active(True)
                deadline=time.monotonic()+5
                while not entered.is_set() and time.monotonic()<deadline:
                    app.processEvents();time.sleep(.01)
                self.assertTrue(entered.is_set())
                panel.set_context(('list',b),'Chosen')
                self.assertIsNone(panel.model)
                for _ in range(200):
                    if panel.worker is None:break
                    app.processEvents();time.sleep(.01)
                self.assertIsNone(panel.worker)
                self.assertEqual(panel.model['job'],'JOB-002')
                self.assertEqual(panel.cards['files'].text(),'2')
                self.assertEqual(panel.binding,('list',b))
                panel.set_active(False);panel.set_active(True)
                self.assertEqual(panel.model['job'],'JOB-002')
        finally:
            panel.shutdown()
            host.close()
