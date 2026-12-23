"""Regression: one guided window policy for content-rich review dialogs."""
import ast
from importlib.util import find_spec
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def tree(module):
    return ast.parse((ROOT / 'gui_qt' / (module + '.py')).read_text(encoding='utf-8'))


def roles(module):
    return {node.value for call in ast.walk(tree(module))
            if isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
            and call.func.id == 'exec_guided' and len(call.args) >= 2
            for node in ast.walk(call.args[1]) if isinstance(node, ast.Constant)
            and isinstance(node.value, str)}


class ReviewPolicyTests(unittest.TestCase):
    def test_content_review_routes_share_policy(self):
        expected = {
            'professional_review_v031_a6': {'review_group_editor','review_finding_editor','review_measurement','review_measurements'},
            'structure_assessment_v031_a19': {'review_structure_editor'},
            'structure_review_v031_a8': {'review_object','review_requirements','review_document_evidence'},
            'extraction_review_v031_a36': {'review_note','review_note_history'},
            'depot_review_v019_a2': {'review_profile','decision','review_depot_evidence'},
            'result_center_v018_a13': {'period'},
            'validation_workspace_v030_a1': {'period','combined','review_finding_editor'},
            'combined_review_v031_a16': {'report_selection','report_preview'},
            'qa_review_v021_a13': {'review_qa_workspace','review_qa_evidence'},
            'qa_workflow_v022_a3': {'review_qa_workspace','review_manual_finding'},
            'document_references_v031_a3': {'review_manual_finding'},
            'observed_assessments_v027_a50': {'review_observed_group','review_observed_owner'},
            'analysis_workspace_v027_a4': {'review_analysis_comment'},
            'knowledge_v027_a27': {'review_format'},
            'collection_workspace_v027_a31': {'review_collection'},
            'knowledge_v027_a28': {'review_reuse_note'},
            'noark5_format_overview_v027_a9': {'review_format_evidence'},
            'standard_values_v0114_a2': {'review_experience'},
            'professional_workshop_v027_a32': {'report_selection','report_preview','review_owner_exchange'},
        }
        for module, required in expected.items():
            with self.subTest(module=module):
                self.assertTrue(required <= roles(module))

    def test_detached_depot_editor_uses_geometry_not_modal_exec(self):
        source=(ROOT/'gui_qt'/'combined_review_v031_a16.py').read_text(encoding='utf-8')
        function=next(n for n in tree('combined_review_v031_a16').body if isinstance(n,ast.FunctionDef) and n.name=='open_scope_decision')
        body=ast.get_source_segment(source,function)
        self.assertIn("open_guided_geometry(dialog,parent,'decision_detached',scroll=False)",body)
        self.assertIn('Qt.WindowModality.NonModal',body)
        self.assertIn('dialog.show()',body)
        self.assertNotIn("exec_guided(dialog,",body)

    def test_shared_modal_enables_user_resize_and_maximize(self):
        function = next(n for n in tree('window_layout_v030_a17').body
                        if isinstance(n, ast.FunctionDef) and n.name == 'exec_guided')
        source = ast.unparse(function)
        self.assertIn('setSizeGripEnabled(True)', source)
        self.assertIn('WindowMaximizeButtonHint', source)
        self.assertIn('open_guided_geometry(', source)
        self.assertIn('remember_guided_size(', source)
        self.assertNotIn('showMaximized(', source)


@unittest.skipUnless(find_spec('PySide6'), 'PySide6 ikke installert')
class NativeReviewPolicyTests(unittest.TestCase):
    def test_editors_have_adjustable_panels_and_norwegian_buttons(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication, QDialog, QWidget, QSplitter, QDialogButtonBox
        from PySide6.QtCore import Qt
        from gui_qt import professional_review_v031_a6 as review
        from gui_qt import structure_assessment_v031_a19 as structure
        app = QApplication.instance() or QApplication([])
        owner = QWidget()
        opened = []
        def inspect(dialog, role, *, owner=None):
            opened.append(role)
            self.assertIsNotNone(owner)
            split = dialog.findChild(QSplitter)
            self.assertIsNotNone(split)
            self.assertEqual(split.orientation(), Qt.Orientation.Vertical)
            self.assertFalse(split.childrenCollapsible())
            buttons = dialog.findChild(QDialogButtonBox)
            self.assertEqual(buttons.button(QDialogButtonBox.StandardButton.Save).text(), 'Lagre')
            self.assertEqual(buttons.button(QDialogButtonBox.StandardButton.Cancel).text(), 'Avbryt')
            return QDialog.DialogCode.Rejected
        row = dict(review_status='', review_comment='', include_in_ks=True,
                   include_in_depot=True, finding_key='synthetic')
        try:
            with patch.object(review,'finding_detail',return_value='Kildegrunnlag'), patch.object(review,'exec_guided',side_effect=inspect):
                self.assertIsNone(review.review_values(owner,row))
                self.assertIsNone(review.review_values(owner,row,[row],'Samlet vurdering'))
            with patch.object(structure,'exec_guided',side_effect=inspect):
                self.assertIsNone(structure.edit(owner,'Nivå','Evidens',[]))
            self.assertEqual(opened,['review_finding_editor','review_group_editor','review_structure_editor'])
        finally:
            owner.close()

    def test_resize_persistence_and_owner_geometry(self):
        import os
        import tempfile
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtCore import QSettings, Qt, QTimer
        from PySide6.QtWidgets import QApplication, QDialog, QWidget, QVBoxLayout, QLabel
        from gui_qt import window_layout_v030_a17 as layout
        app = QApplication.instance() or QApplication([])
        owner = QWidget(); owner.resize(400,300); owner.show(); app.processEvents()
        original = owner.geometry()
        with tempfile.TemporaryDirectory() as tmp:
            prefs = QSettings(str(Path(tmp)/'settings.ini'),QSettings.Format.IniFormat)
            def make():
                d = QDialog(owner); d.resize(350,250)
                QVBoxLayout(d).addWidget(QLabel('Evidens',d))
                return d
            d = make()
            seen = []
            def resize_and_close():
                seen.append((d.isSizeGripEnabled(), bool(d.windowFlags() & Qt.WindowType.WindowMaximizeButtonHint), d.isMaximized()))
                d.resize(420,310); d.accept()
            try:
                with patch.object(layout,'_guided_settings',return_value=prefs):
                    QTimer.singleShot(0,resize_and_close)
                    self.assertEqual(layout.exec_guided(d,'synthetic_review',owner=owner),QDialog.DialogCode.Accepted)
                    second = make()
                    QTimer.singleShot(0,second.reject)
                    layout.exec_guided(second,'synthetic_review',owner=owner)
                    self.assertEqual((second.width(),second.height()),(420,310))
                    self.assertEqual(seen,[(True,True,False)])
                    self.assertEqual(owner.geometry(),original)
            finally:
                owner.close()
