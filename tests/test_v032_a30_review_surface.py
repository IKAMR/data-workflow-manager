"""Step 6 must keep its chrome/action buttons outside the scroll reserve."""
import ast
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class IntegrationContractTests(unittest.TestCase):
    def test_active_review_route_uses_fixed_chrome_role(self):
        # The same existing route must keep using the geometry controller.
        tree = ast.parse((ROOT / 'gui_qt/validation_workspace_v030_a1.py').read_text(encoding='utf-8'))
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Name) and n.func.id == 'exec_guided'
                 and len(n.args) >= 2 and isinstance(n.args[1], ast.Constant)
                 and n.args[1].value == 'review']
        self.assertTrue(calls)
        geometry = ast.parse((ROOT / 'gui_qt/window_layout_v030_a17.py').read_text(encoding='utf-8'))
        fn = next(n for n in geometry.body if isinstance(n, ast.FunctionDef)
                  and n.name == 'open_guided_geometry')
        reserve = [n for n in ast.walk(fn) if isinstance(n, ast.If)
                   and any(isinstance(c, ast.Call) and isinstance(c.func, ast.Name)
                           and c.func.id == 'QScrollArea' for c in ast.walk(n))]
        self.assertEqual(len(reserve), 1)
        self.assertIn("role != 'review'", ast.unparse(reserve[0].test))

    def test_existing_tabs_and_footer_use_local_layout(self):
        tree = ast.parse((ROOT / 'gui_qt/professional_review_v031_a6.py').read_text(encoding='utf-8'))
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'GuidedReview')
        init = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == '__init__')
        calls = [n for n in ast.walk(init) if isinstance(n, ast.Call)]
        review_pages = [n for n in calls if isinstance(n.func, ast.Name) and n.func.id == 'review_page']
        self.assertEqual(len(review_pages), 2)
        self.assertTrue(any(ast.unparse(n) == 'root.addWidget(self.footer)' for n in calls))
        self.assertTrue(any(ast.unparse(n) == 'root.addWidget(workbench, 1)' for n in calls))


@unittest.skipUnless(find_spec('PySide6'), 'PySide6 ikke installert')
class NativeReviewSurfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def check_footer(self, root, footer, buttons):
        from PySide6.QtCore import QRect, QPoint
        self.app.processEvents()
        layout = root.layout()
        layout.activate()
        self.app.processEvents()
        self.assertTrue(footer.isVisible())
        self.assertTrue(root.rect().contains(QRect(footer.mapTo(root, QPoint(0, 0)), footer.size())))
        for b in buttons:
            if b.isHidden():
                continue
            self.assertTrue(b.isVisible())
            self.assertTrue(footer.rect().contains(QRect(b.mapTo(footer, QPoint(0, 0)), b.size())), b.text())
        self.assertEqual(footer.height(), footer.layout().heightForWidth(footer.width()))

    def test_footer_wraps_at_narrow_width_and_reflows_at_large_font(self):
        from PySide6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QLabel
        from PySide6.QtGui import QFont
        from gui_qt.review_surface_layout_v032_a30 import ReviewFooterLayout
        d = QWidget()
        self.addCleanup(d.close)
        l = QVBoxLayout(d); l.addWidget(QLabel('Innhold', d), 1)
        footer = QWidget(d); grid = ReviewFooterLayout(footer); l.addWidget(footer)
        buttons = [QPushButton(t, footer) for t in (
            'Analyse …', 'Sjekkliste / METS …', 'Oppdater grunnlag',
            'Krav og dekning …', 'Kjørt kontrolloversikt …',
            '7. Samlet faglig vurdering …', '← Avslutt / fortsett senere')]
        for b in buttons:
            grid.addWidget(b)
        grid.set_navigation(*buttons[-2:])
        results = []
        buttons[-1].clicked.connect(lambda: results.append('return'))
        d.resize(1800, 650); d.show()
        self.check_footer(d, footer, buttons)
        self.assertEqual(len({b.y() for b in buttons}), 1)
        d.resize(760, 520)
        self.check_footer(d, footer, buttons)
        self.assertGreater(len({b.y() for b in buttons}), 1)
        font = QFont(d.font()); font.setPointSizeF(font.pointSizeF()*1.25); d.setFont(font)
        self.check_footer(d, footer, buttons)
        buttons[-2].hide()
        self.check_footer(d, footer, buttons)
        buttons[-1].click()
        self.assertEqual(results, ['return'])
        d.resize(2200, 750)
        self.check_footer(d, footer, buttons)
        self.assertEqual(len({b.y() for b in buttons if not b.isHidden()}), 1)
        self.assertTrue(all(b.parentWidget() is footer for b in buttons))

    def test_real_review_keeps_top_menu_and_footer_after_maximize(self):
        from PySide6.QtCore import QSettings, QPoint, QRect, QSignalBlocker, Qt
        from PySide6.QtWidgets import QWidget, QScrollArea, QTreeWidgetItem
        from gui_qt.professional_review_v031_a6 import GuidedReview
        from gui_qt.window_layout_v030_a17 import open_guided_geometry
        owner = QWidget(); owner.resize(400, 320); owner.show()
        self.addCleanup(owner.close)
        # Real view and callbacks; do not open a case or start a worker.
        with patch.object(GuidedReview, 'load', lambda self: None):
            d = GuidedReview(SimpleNamespace(job_id='TEST', name='Syntetisk uttrekk'), None,
                             owner, guard=lambda: True, open_combined=lambda *_: None)
            self.addCleanup(d.close)
            d.start_timer.stop()
            d.activity.hide()
            d.summary.setText('Arkiv: 1 · Arkivdeler: 5 · Mapper: 500')
            d.review_summary.setText('Faglig fremdrift: valgt syntetisk omfang')
            root = d.layout()
            buttons = (d.analysis_btn, d.checklist_btn, d.reload, d.coverage,
                       d.control_summary, d.combined_btn, d.close_btn)
            with tempfile.TemporaryDirectory() as temp:
                prefs = QSettings(str(Path(temp)/'prefs.ini'), QSettings.Format.IniFormat)
                before = owner.geometry()
                # A requested opening smaller than the layout minimum used
                # to permanently introduce a dialog-wide scroll area.
                open_guided_geometry(d, owner, 'review', prefs=prefs,
                                     wanted=(400, 350), scroll=True)
                self.assertIs(d.layout(), root)
                self.assertEqual(owner.geometry(), before)
                d.show(); self.app.processEvents()
                d.showMaximized(); self.app.processEvents()
                self.assertIs(d.layout(), root)
                for index in (0, 1, 0):
                    d.views.setCurrentIndex(index)
                    self.app.processEvents()
                    self.check_footer(d, d.footer, buttons)
                    self.assertTrue(d.rect().contains(QRect(d.identity.mapTo(d, QPoint(0, 0)), d.identity.size())))
                    self.assertTrue(d.level_menu.isVisible())
                    scroll = d.views.currentWidget()
                    self.assertIsInstance(scroll, QScrollArea)
                    self.assertFalse(scroll.isAncestorOf(d.footer))
                    self.assertFalse(scroll.isAncestorOf(d.identity))
                    self.assertFalse(scroll.isAncestorOf(d.level_menu))
                with QSignalBlocker(d.overview_table):
                    d.overview_table.addTopLevelItems(
                        [QTreeWidgetItem(['Tema', 'Måling', str(i)]) for i in range(500)])
                self.app.processEvents()
                self.assertGreater(d.overview_table.verticalScrollBar().maximum(), 0)
                footer_geometry = d.footer.geometry()
                top_geometry = d.identity.geometry()
                d.overview_table.verticalScrollBar().setValue(
                    d.overview_table.verticalScrollBar().maximum())
                self.app.processEvents()
                self.assertEqual(d.footer.geometry(), footer_geometry)
                self.assertEqual(d.identity.geometry(), top_geometry)
                d.showNormal(); d.resize(1100, 720)
                self.check_footer(d, d.footer, buttons)
                d.mode.setCurrentIndex(d.mode.findData('findings'))
                d.views.setCurrentIndex(1)
                self.app.processEvents()
                self.check_footer(d, d.footer, buttons)

if __name__ == '__main__':
    unittest.main()
