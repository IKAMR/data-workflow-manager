"""Regressions for mode geometry and read-only, selection-bound GUI navigation.

Headless tests exercise actual policy/controller code. Native Qt is an
additional subprocess test, not replaced by the headless doubles.
"""
from __future__ import annotations

import ast
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
# Direct subprocess execution starts with tests/ on sys.path, not the repo.
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))

from gui_qt import mode_geometry_v027_a57 as geo
from gui_qt import ui_consolidation_v027_a57 as ui


class GeometryTests(unittest.TestCase):
    def test_serialization_validates_type_and_bounds(self):
        saved = geo.ModeGeometry((100, 200, 900, 650), 'A', (100, 200), True)
        self.assertEqual(geo.ModeGeometry.decode(saved.encode()), saved)
        for invalid in ('', '[]', '{"rect":[]}', json.dumps(dict(rect=[0,0,900,True],screen='A',offset=[0,0],maximized=False)),
                        json.dumps(dict(rect=[0,0,20,600],screen='A',offset=[0,0],maximized=False))):
            self.assertIsNone(geo.ModeGeometry.decode(invalid))

    def test_rearranged_secondary_monitor_keeps_relative_placement(self):
        saved = geo.ModeGeometry((2020, 80, 1100, 700), 'B', (100,80))
        screens = [('A',(0,0,1920,1040)),('B',(-2560,0,2560,1400))]
        self.assertEqual(geo.fit_normal(saved,screens), ('B',(-2460,80,1100,700)))

    def test_disconnected_monitor_clamps_to_visible_client_area(self):
        saved = geo.ModeGeometry((2500,-800,1900,1400),'B',(0,0))
        self.assertEqual(geo.fit_normal(saved,[('A',(0,0,1280,720))]), ('A',(12,36,1256,672)))

    def test_disconnected_monitor_uses_overlap_or_preferred(self):
        screens=[('A',(0,0,1920,1040)),('B',(-1600,0,1600,900))]
        saved=geo.ModeGeometry((-1500,100,900,600),'removed',(100,100))
        self.assertEqual(geo.fit_normal(saved,screens)[0],'B')
        saved=geo.ModeGeometry((9000,100,900,600),'removed',(100,100))
        self.assertEqual(geo.fit_normal(saved,screens,preferred='B')[0],'B')

    def test_duplicate_monitor_name_does_not_select_first_by_name(self):
        saved=geo.ModeGeometry((2000,100,900,600),'same',(80,100))
        self.assertEqual(geo.fit_normal(saved,[('same',(0,0,1920,1040)),('same',(1920,0,1920,1040))]),
                         ('same',(2000,100,900,600)))

    def test_layout_minimum_is_never_violated(self):
        saved=geo.ModeGeometry((0,0,900,600),'A',(0,0))
        self.assertIsNone(geo.fit_normal(saved,[('A',(0,0,800,600))],minimum=(900,500)))
        self.assertEqual(geo.fit_normal(saved,[('A',(0,0,1600,1000))],minimum=(950,700)),
                         ('A',(12,36,950,700)))
        self.assertIsNone(geo.fit_normal(saved,[]))


def rect(x,y,w,h):
    return NS(x=lambda:x,y=lambda:y,width=lambda:w,height=lambda:h)


class Settings:
    def __init__(self): self.values={}
    def value(self,key,default=None): return self.values.get(key,default)
    def setValue(self,key,value): self.values[key]=value
    def sync(self): pass


class Window:
    def __init__(self):
        self._basic_active=True; self.config=Settings(); self.normal=(100,80,900,600)
        self.visible=True; self.maximized=False; self.minimized=False; self.full=False; self.calls=[]
        self.display=NS(name=lambda:'A',availableGeometry=lambda:rect(0,0,1920,1040))
    def isVisible(self): return self.visible
    def isMaximized(self): return self.maximized
    def isMinimized(self): return self.minimized
    def isFullScreen(self): return self.full
    def normalGeometry(self): return rect(*self.normal)
    def geometry(self): return rect(12,36,1896,992) if self.maximized else self.normalGeometry()
    def frameGeometry(self):
        x,y,w,h=geo._rect(self.geometry()); return rect(x-12,y-36,w+24,h+48)
    def minimumSizeHint(self): return rect(0,0,500,350)
    def minimumSize(self): return rect(0,0,400,300)
    def screen(self): return self.display
    def layout(self): return NS(activate=lambda:None)
    def showNormal(self): self.maximized=False; self.calls.append('normal')
    def showMaximized(self): self.maximized=True; self.calls.append('maximized')
    def resize(self,w,h): self.normal=(*self.normal[:2],w,h); self.calls.append(('resize',w,h))
    def move(self,x,y): self.normal=(x+12,y+36,*self.normal[2:]); self.calls.append(('move',x,y))


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.w=Window(); self.legacy=NS(_ready=True,_save_timer=Mock())
        self.controller=geo.ModeController(self.w,self.legacy,lambda:[self.w.display])
    def save_advanced(self, maximized=False):
        self.w.config.setValue(geo.PREFIX+'advanced',geo.ModeGeometry((350,150,1200,800),'A',(350,150),maximized).encode())
    def test_switch_restores_target_mode_without_changing_other_record(self):
        self.save_advanced(True); previous=self.controller.before_switch()
        original=self.w.config.value(geo.PREFIX+'basic')
        self.w._basic_active=False; self.controller.after_switch(previous)
        self.assertEqual(self.w.normal,(350,150,1200,800)); self.assertTrue(self.w.maximized)
        self.controller.save()
        self.assertEqual(self.w.config.value(geo.PREFIX+'basic'),original)
        self.assertTrue(geo.ModeGeometry.decode(self.w.config.value(geo.PREFIX+'advanced')).maximized)
        previous=self.controller.before_switch(); self.w._basic_active=True; self.controller.after_switch(previous)
        self.assertFalse(self.w.maximized); self.assertEqual(self.w.normal,(100,80,900,600))
    def test_cancelled_switch_never_restores_other_mode(self):
        self.save_advanced(); previous=self.controller.before_switch(); self.controller.after_switch(previous)
        self.assertEqual(self.w.calls,[]); self.assertFalse(self.controller.switching)
    def test_minimized_and_fullscreen_do_not_overwrite_normal_geometry(self):
        self.controller.save(); old=self.w.config.value(geo.PREFIX+'basic')
        self.w.normal=(999,999,999,999); self.w.minimized=True; self.controller.save()
        self.w.minimized=False; self.w.full=True; self.controller.save()
        self.assertEqual(self.w.config.value(geo.PREFIX+'basic'),old)
    def test_first_visit_does_not_restore_other_modes_settings(self):
        previous=self.controller.before_switch(); self.w._basic_active=False; self.controller.after_switch(previous)
        self.assertEqual(self.w.calls,[]); self.assertIsNone(self.w.config.value(geo.PREFIX+'advanced'))
    def test_maximized_save_uses_normal_not_screen_bounds(self):
        self.w.maximized=True; self.controller.save(); saved=geo.ModeGeometry.decode(self.w.config.value(geo.PREFIX+'basic'))
        self.assertEqual(saved.rect,self.w.normal); self.assertTrue(saved.maximized)
    def test_startup_only_changes_legacy_when_saved_mode_exists(self):
        self.legacy._ready=False
        self.assertFalse(self.controller.prepare_startup())
        self.assertFalse(hasattr(self.legacy,'_startup_rect'))


@contextmanager
def fake_navigation():
    # Use scoped import doubles only for isolated tests. Never replace real
    # PySide or navigation modules for the rest of the repository suite.
    import gui_qt
    nav=NS(selected=lambda w:w.jid,busy=lambda w:w.busy)
    with patch.object(gui_qt,'navigation_v027_a45',nav,create=True), patch.dict(sys.modules,{'PySide6.QtCore':NS(Qt=NS(ItemDataRole=NS(UserRole=32)))}):
        yield nav


class Item:
    def __init__(self,key): self.key=key; self.hidden=False; self.selected=True
    def isHidden(self): return self.hidden
    def isSelected(self): return self.selected
    def data(self,*_): return self.key


class Button:
    def __init__(self): self.hidden=False; self.enabled=False
    def isHidden(self): return self.hidden
    def setVisible(self,value): self.hidden=not value
    def setEnabled(self,value): self.enabled=value


class PresentationTests(unittest.TestCase):
    def test_hidden_unselected_and_zero_keys(self):
        item=Item(0); tree=NS(currentItem=lambda:item)
        with fake_navigation():
            self.assertEqual(ui.selected_key(tree),0)
            item.hidden=True; self.assertIsNone(ui.selected_key(tree))
            item.hidden=False; item.selected=False; self.assertIsNone(ui.selected_key(tree))
    def test_details_require_current_selected_job_and_idle(self):
        job=Item('J2'); plan=Item('A270'); run=Item('run:A270'); buttons=[Button() for _ in range(3)]
        w=NS(jid='J1',busy=False,_a57_ui_installed=True,_a57_analysis_entry=True,_a57_primary_kind='results',_a2_overview_start=Button(),
             _a57_details=[(kind,NS(currentItem=lambda item=item:item),b) for kind,item,b in zip(('job','plan','run'),(job,plan,run),buttons)])
        with fake_navigation():
            ui.refresh(w); self.assertEqual([b.enabled for b in buttons],[False,True,True]); self.assertTrue(w._a2_overview_start.hidden)
            job.key='J1'; plan.hidden=True; run.selected=False; ui.refresh(w); self.assertEqual([b.enabled for b in buttons],[True,False,False])
            w.busy=True; ui.refresh(w); self.assertFalse(any(b.enabled for b in buttons))
            w.busy=False; w.jid=None; ui.refresh(w); self.assertFalse(w._a2_overview_start.hidden)
    def test_start_and_continue_never_hidden_by_consolidation(self):
        w=NS(jid='J1',busy=False,_a57_ui_installed=True,_a57_analysis_entry=True,_a57_details=[],_a2_overview_start=Button())
        with fake_navigation():
            for kind in ('start','continue','busy','unknown'):
                w._a57_primary_kind=kind; w._a2_overview_start.hidden=True; ui.refresh(w); self.assertFalse(w._a2_overview_start.hidden)
            w._a57_primary_kind='results'; w._a57_analysis_entry=False; ui.refresh(w); self.assertFalse(w._a2_overview_start.hidden)
    def test_run_summary_distinguishes_technical_outcome_and_approval(self):
        event=NS(operation_name='Valider',operation_id='A270',run_id='R1',execution_status='completed',execution_ok=False,
                 work_results=('x','y'),warning_count=3,message='Merknad')
        text=ui.run_summary(event,'J1','Lokal tid')
        self.assertIn('teknisk ikke OK',text); self.assertIn('Advarsler: 3',text); self.assertIn('ikke faglig depotgodkjenning',text)
        self.assertLess(text.index('Kjøringsstatus'),text.index('Kjørings-ID'))
        event.execution_status='blocked'; self.assertIn('Blokkert',ui.run_summary(event,'J1','Lokal tid'))
        event.execution_status='exception'; self.assertIn('Feil under kjøring',ui.run_summary(event,'J1','Lokal tid'))
        event.execution_status='completed'; event.execution_ok=None; self.assertIn('utfall ukjent',ui.run_summary(event,'J1','Lokal tid'))
    def test_depot_activation_is_read_only_and_orientation_preserves_model(self):
        source=(ROOT/'gui_qt/depot_review_v019_a2.py').read_text(encoding='utf-8')
        cls=next(n for n in ast.parse(source).body if isinstance(n,ast.ClassDef) and n.name=='DepotReviewPanel')
        init=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='__init__')
        body=ast.get_source_segment(source,init)
        self.assertIn('itemDoubleClicked.connect(lambda *_: self._open_large_details())',body)
        self.assertIn('enter_shortcut(self.tree, self._open_large_details)',body)
        self.assertIn('self.review_button.clicked.connect(self._review_selected)',body)
        self.assertIn('PanelOrientation(splitter, orientation, reset_orientation,',body)
        self.assertIn('self._initial_split_applied = True',body)
    def test_native_qt_smoke(self):
        proc=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--native'],cwd=ROOT,
                            env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),capture_output=True,timeout=60)
        output=(proc.stdout+proc.stderr).decode('utf-8',errors='replace')
        if proc.returncode==77: self.skipTest('Native PySide6 not installed')
        self.assertEqual(proc.returncode,0,output); self.assertIn('A57_NATIVE_OK',output)


def native():
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication,QTreeWidget,QTreeWidgetItem,QMainWindow
    except ModuleNotFoundError as exc:
        if exc.name=='PySide6': return 77
        raise
    app=QApplication([])
    tree=QTreeWidget(); tree.setColumnCount(1); item=QTreeWidgetItem(['syntetisk']); item.setData(0,Qt.ItemDataRole.UserRole,0); tree.addTopLevelItem(item); tree.setCurrentItem(item)
    assert ui.selected_key(tree)==0
    item.setHidden(True); assert ui.selected_key(tree) is None
    item.setHidden(False); tree.clearSelection(); assert ui.selected_key(tree) is None
    # Verify real Qt normal geometry policy without writing global settings.
    win=QMainWindow(); win.resize(620,420); win.show(); app.processEvents()
    win.config=Settings(); win._basic_active=True
    legacy=NS(_ready=True,_save_timer=Mock())
    controller=geo.ModeController(win,legacy,QApplication.screens)
    controller.save(); assert geo.ModeGeometry.decode(win.config.value(geo.PREFIX+'basic')) is not None
    win.close(); tree.close(); print('A57_NATIVE_OK'); return 0


if __name__=='__main__':
    if '--native' in sys.argv: raise SystemExit(native())
    unittest.main()
