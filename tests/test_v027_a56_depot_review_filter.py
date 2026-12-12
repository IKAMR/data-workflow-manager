"""GUI-019: actual DepotReviewPanel methods and optional native Qt retest.

Use a synthetic read model; no Work or Source is required or modified.
"""
from __future__ import annotations

import ast
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / 'gui_qt' / 'depot_review_v019_a2.py'


def row(uid='uid-a', native='', *, status='Bestått', count=0, warning='',
        reviewed=False, report=True):
    return NS(key=(uid, native), job_uid=uid, native_id=native,
              job_id='JOB-'+uid[-1], job_name='Syntetisk '+uid,
              scope='arkivdel' if native else 'uttrekk', title=native or 'Hele uttrekket',
              technical_status=status, professional_status='Akseptert' if reviewed else 'Ikke vurdert',
              period_status='Ikke vurdert', deviation_count=count,
              history_count=int(reviewed), updated_at='', warning=warning,
              report_path=Path('synthetic.json') if report else None, editable=report,
              details={})


class Item:
    def __init__(self, values):
        self.values=values; self.children=[]; self.hidden=False; self.selected=False; self.index=None
    def data(self, *args): return self.index
    def setData(self, col, role, value): self.index=value
    def setHidden(self, value): self.hidden=value
    def isHidden(self): return self.hidden
    def isSelected(self): return self.selected
    def childCount(self): return len(self.children)
    def child(self, i): return self.children[i]
    def addChild(self, item): self.children.append(item)
    def columnCount(self): return len(self.values)
    def text(self, i): return self.values[i]
    def setToolTip(self, *args): pass


class Tree:
    def __init__(self): self.items=[]; self.current=None
    def currentItem(self): return self.current
    def setCurrentItem(self, item):
        if self.current is not None: self.current.selected=False
        self.current=item
        if item is not None: item.selected=True
    def clearSelection(self):
        if self.current is not None: self.current.selected=False
    def clear(self): self.setCurrentItem(None); self.items=[]
    def addTopLevelItem(self, item): self.items.append(item)
    def topLevelItemCount(self): return len(self.items)
    def topLevelItem(self, i): return self.items[i]
    def expandAll(self): pass


def panel():
    # Execute the real methods without importing Qt. These doubles deliberately
    # leave a hidden row selected until the production code reconciles it.
    tree=ast.parse(UI.read_text(encoding='utf-8'))
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='DepotReviewPanel')
    methods={'set_snapshots','current_row','_apply_filter','_selection_changed',
             '_open_large_details','_review_selected','_period_selected','_open_report'}
    namespace={'Qt':NS(ItemDataRole=NS(UserRole=32)), 'DepotReviewRow':object,
               'QTreeWidgetItem':Item, 'build_depot_review_rows':lambda rows,**kw:tuple(rows),
               '_render':str, '_review_payload':lambda r:r.title,
               'QMessageBox':NS(information=Mock(),warning=Mock()),
               'ReviewEvidenceDialog':Mock(),'DepotDecisionDialog':Mock()}
    exec(compile(ast.Module(body=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in methods],type_ignores=[]),str(UI),'exec'),namespace)
    class Panel: pass
    for name in methods: setattr(Panel,name,namespace[name])
    p=Panel(); p.tree=Tree(); p._rows=(); p._items={}; p._matching_keys=set()
    p.mode='all'; p.needle=''; p.filter=NS(currentData=lambda:p.mode); p.search=NS(text=lambda:p.needle)
    p.summary=Mock(); p.detail=Mock(); p._center=Mock(); p._identity=Mock()
    for name in ('detail_button','review_button','period_button','report_button'): setattr(p,name,Mock())
    return p,namespace


class ReviewFilterTests(unittest.TestCase):
    def setUp(self): self.p,self.ns=panel()
    def assert_disabled(self):
        self.assertIsNone(self.p.current_row())
        self.p.detail.clear.assert_called()
        for name in ('detail_button','review_button','period_button','report_button'):
            getattr(self.p,name).setEnabled.assert_called_with(False)

    def test_hidden_current_row_is_not_actionable(self):
        p=self.p; p.set_snapshots([row()]); self.assertIsNotNone(p.current_row())
        p.needle='no such title'; p._apply_filter(); self.assert_disabled()
        self.assertIsNone(p.tree.currentItem())
        self.assertIn('0 av 1',p.summary.setText.call_args.args[0])
        p._open_large_details(); p._review_selected(); p._period_selected(); p._open_report()
        p._identity.assert_not_called(); self.ns['ReviewEvidenceDialog'].assert_not_called()
        self.ns['DepotDecisionDialog'].assert_not_called(); p._center._open_file_path.assert_not_called()

    def test_parent_for_matching_child_is_context_only(self):
        p=self.p; whole=row(); child=row(native='Del A',reviewed=True)
        p.set_snapshots([whole,child]); p.mode='reviewed'; p._apply_filter()
        self.assertFalse(p._items[whole.key].isHidden()); self.assertFalse(p._items[child.key].isHidden())
        self.assertIn('1 av 2',p.summary.setText.call_args.args[0])
        p.tree.setCurrentItem(p._items[whole.key]); p._selection_changed(); self.assert_disabled()
        p.tree.setCurrentItem(p._items[child.key]); p._selection_changed()
        self.assertIs(p.current_row(),child); p.review_button.setEnabled.assert_called_with(True)

    def test_unknown_status_and_missing_count_are_findable(self):
        p=self.p; known=row(); unknown=row(native='A',status='Ukjent'); no_count=row(native='B',count=None)
        warning=row(native='C',warning='Usikker'); missing=row(native='D',report=False)
        p.set_snapshots([known,unknown,no_count,warning,missing]); p.mode='missing'; p._apply_filter()
        self.assertEqual(p._matching_keys,{r.key for r in (unknown,no_count,warning,missing)})
        self.assertEqual(unknown.technical_status,'Ukjent'); self.assertIsNone(no_count.deviation_count)
        p.tree.setCurrentItem(p._items[missing.key]); p._selection_changed()
        p.detail_button.setEnabled.assert_called_with(True); p.report_button.setEnabled.assert_called_with(False)

    def test_matching_selection_survives_filter_and_refresh_by_key(self):
        p=self.p; whole=row(); child=row(native='Del A',reviewed=True)
        p.set_snapshots([whole,child]); p.tree.setCurrentItem(p._items[child.key]); p.mode='reviewed'; p._apply_filter()
        self.assertIs(p.current_row(),child)
        fresh=row(native='Del A',reviewed=True); p.set_snapshots([whole,fresh]); self.assertIs(p.current_row(),fresh)
        p.set_snapshots([whole,row(native='Del A')]); self.assert_disabled()

    def test_no_implicit_new_target_after_filter_or_refresh(self):
        p=self.p; whole=row(); child=row(native='Del A',reviewed=True)
        p.set_snapshots([whole,child]); p.mode='reviewed'; p._apply_filter(); self.assert_disabled()
        p.set_snapshots([whole,child]); self.assert_disabled()
        p.mode='all'; p._apply_filter(); self.assert_disabled()

    def test_stale_selection_index_and_unselected_current_item(self):
        p=self.p; p.set_snapshots([row()]); item=p.tree.currentItem(); item.index=999
        p._selection_changed(); self.assert_disabled()
        item.index=0; item.selected=False; p._selection_changed(); self.assert_disabled()

    def test_identity_dialog_cannot_change_review_target(self):
        p=self.p; p.set_snapshots([row(),row(native='B')]); p._identity.side_effect=lambda:(p.tree.setCurrentItem(p._items['uid-a','B']) or NS(name='Test'))
        p._review_selected(); self.ns['DepotDecisionDialog'].assert_not_called()

    def test_native_qt_filter_when_available(self):
        proc=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--native'],cwd=ROOT,
                            env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),capture_output=True,timeout=60)
        output=(proc.stdout+proc.stderr).decode('utf-8',errors='replace')
        if proc.returncode==77: self.skipTest('Native PySide6 not installed')
        self.assertEqual(proc.returncode,0,output)
        self.assertIn('A56_NATIVE_OK',output)


def native():
    sys.path.insert(0,str(ROOT))
    try:
        from PySide6.QtWidgets import QApplication
    except ModuleNotFoundError as exc:
        if exc.name=='PySide6': return 77
        raise
    from gui_qt import depot_review_v019_a2 as ui
    app=QApplication([])
    whole=row(); child=row(native='Del A',status='Ukjent',count=None,reviewed=True)
    with patch.object(ui,'build_depot_review_rows',return_value=(whole,child)):
        p=ui.DepotReviewPanel(NS(refresh=lambda:None)); p.show(); p.set_snapshots([]); app.processEvents()
        assert p.current_row() is whole
        p.filter.setCurrentIndex(p.filter.findData('missing')); app.processEvents()
        assert p.current_row() is None and not p.review_button.isEnabled()
        p.tree.setCurrentItem(p._items[whole.key]); app.processEvents()
        assert p.current_row() is None and not p.report_button.isEnabled()
        p.tree.setCurrentItem(p._items[child.key]); app.processEvents()
        assert p.current_row() is child and p.review_button.isEnabled()
        p.search.setText('no such scope'); app.processEvents()
        assert p.current_row() is None and not p.detail.toPlainText()
        assert all(not b.isEnabled() for b in (p.detail_button,p.review_button,p.period_button,p.report_button))
        p.close()
    print('A56_NATIVE_OK'); return 0


class IndexPresentationTests(unittest.TestCase):
    def test_index_details_follow_selected_row_not_old_current_row(self):
        from app.subjob_history_v018_a9 import format_run_timestamp
        from app.index_status_v027_a55 import Observation
        from app.index_observation_v030_a19 import policy_key
        from app.index_policy_v027_a54 import Limits
        path=ROOT/'gui_qt/index_batch_v027_a54.py'
        tree=ast.parse(path.read_text(encoding='utf-8'))
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='IndexBatchDialog')
        method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='detail_for_row')
        # The isolated method resolves package-relative helpers just as it
        # does in DWM. The Qt dialog itself is not needed for this test.
        from importlib.util import spec_from_file_location
        spec=spec_from_file_location('gui_qt.index_batch_v027_a54',path)
        ns={'__name__':spec.name,'__package__':spec.parent,'__spec__':spec,
            'A270':'meta','A280':'doc','format_run_timestamp':format_run_timestamp}
        exec(compile(ast.Module(body=[method],type_ignores=[]),str(path),'exec'),ns)
        stamp='2026-01-02T12:30:00+00:00'; selection=[]
        p=NS(window=NS(api=NS(settings={})),
             table=NS(selectionModel=lambda:NS(selectedRows=lambda _col:selection),currentRow=lambda:0),
             jobs=(NS(job_id='A'),NS(job_id='B')), details=Mock(), saved_details={}, histories={},
             observations={('A','meta'):Observation('OLD','Old',stamp,report_sha256='a'*64),
                           ('B','meta'):Observation('NEW','New',stamp,report_sha256='b'*64,
                               revision='selected.sqlite',policy_key=policy_key(Limits(timeout=60)),
                               historical=True)})
        ns['detail_for_row'](p); p.details.clear.assert_called_once()
        selection.append(NS(row=lambda:1)); ns['detail_for_row'](p)
        displayed=p.details.setPlainText.call_args.args[0]
        self.assertIn('NEW',displayed); self.assertNotIn('OLD',displayed)
        self.assertIn(format_run_timestamp(stamp),displayed)
        self.assertIn('b'*64,displayed)
        self.assertNotIn('a'*64,displayed)
        self.assertIn('selected.sqlite',displayed)
        self.assertIn('historisk',displayed)
        self.assertIn('endret policy',displayed)
        self.assertEqual(p.observations['B','meta'].checked_at,stamp)
        selection.append(NS(row=lambda:0)); ns['detail_for_row'](p)
        self.assertEqual(p.details.clear.call_count,2)

    def test_audit_matrices_cover_all_requirement_ids_once(self):
        import re
        for path,prefix,count in (
            ('docs/gui/DETALJNAVIGASJON-OG-INNSYN.md','NAV',54),
            ('docs/plans/GUI-TODO.md','GUI',34),
        ):
            text=(ROOT/path).read_text(encoding='utf-8')
            block=text.split('<!-- audit-matrix-start -->',1)[1].split('<!-- audit-matrix-end -->',1)[0]
            actual=re.findall(r'^\| ('+prefix+r'-\d+) \|',block,re.M)
            self.assertEqual(actual,[f'{prefix}-{n:02d}' if prefix=='NAV' else f'{prefix}-{n:03d}' for n in range(1,count+1)])


if __name__=='__main__':
    if '--native' in sys.argv: raise SystemExit(native())
    unittest.main()
