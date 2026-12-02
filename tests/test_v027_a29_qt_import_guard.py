"""A29 regression: never load QtGui on top of the A23 test doubles."""
import builtins
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

from gui_qt.run_status_card_v027_a25 import create_status_card


class StatusCardImportGuardTests(unittest.TestCase):
    def test_minimal_a23_widgets_never_import_native_qtgui(self):
        core = ModuleType('PySide6.QtCore')
        core.Qt = SimpleNamespace()
        widgets = ModuleType('PySide6.QtWidgets')
        widgets.QLabel = type('Label', (), {})
        widgets.QProgressBar = type('Bar', (), {})
        widgets.QTreeWidgetItem = type('Row', (), {})
        package = ModuleType('PySide6')
        package.__path__ = []
        package.QtCore = core
        package.QtWidgets = widgets
        original_import = builtins.__import__
        imports = []

        def guarded_import(name, *args, **kwargs):
            imports.append(name)
            if name == 'PySide6.QtGui':
                raise AssertionError('Native QtGui must not load with minimal Qt doubles')
            return original_import(name, *args, **kwargs)

        with patch.dict(sys.modules, {'PySide6': package,
                                      'PySide6.QtCore': core,
                                      'PySide6.QtWidgets': widgets}):
            sys.modules.pop('PySide6.QtGui', None)
            with patch('builtins.__import__', side_effect=guarded_import):
                self.assertIsNone(create_status_card(object(), 'test'))
        self.assertIn('PySide6.QtWidgets', imports)
        self.assertNotIn('PySide6.QtGui', imports)

    def test_complete_widget_import_reaches_font_import(self):
        core = ModuleType('PySide6.QtCore')
        core.Qt = SimpleNamespace()
        widgets = ModuleType('PySide6.QtWidgets')
        for name in ('QFrame', 'QGridLayout', 'QLabel', 'QSizePolicy', 'QVBoxLayout'):
            setattr(widgets, name, type(name, (), {}))
        package = ModuleType('PySide6')
        package.__path__ = []
        original_import = builtins.__import__
        imports = []

        def guarded_import(name, *args, **kwargs):
            imports.append(name)
            if name == 'PySide6.QtGui':
                raise ImportError('No native Qt in this regression test')
            return original_import(name, *args, **kwargs)

        with patch.dict(sys.modules, {'PySide6': package,
                                      'PySide6.QtCore': core,
                                      'PySide6.QtWidgets': widgets}):
            with patch('builtins.__import__', side_effect=guarded_import):
                self.assertIsNone(create_status_card(object(), 'test'))
        self.assertEqual([n for n in imports if n.startswith('PySide6.')],
                         ['PySide6.QtWidgets', 'PySide6.QtCore', 'PySide6.QtGui'])


if __name__ == '__main__':
    unittest.main()
