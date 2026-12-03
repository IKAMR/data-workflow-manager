"""A42: old failure history vs actual later successful operation, splitter hues.

No Qt requirement for these regression tests.
"""
from __future__ import annotations
import unittest
from app.history_status_v027_a42 import (
    operation_key, result_kind, classify_history, history_label,
)
from gui_qt.presentation_v027_a42 import (
    grip_palette, _find_widget_layout, extend_presentation_a42,
)


class HistoryTests(unittest.TestCase):
    def test_same_step_new_success_resolves_older_failure(self):
        rows = [('[A210] Kanonisk Noark 5-evidens', 'Gjennomført'),
                ('[A210] Kanonisk Noark 5-evidens', 'Avvik / feil'),
                ('[A190] XPath', 'Teknisk feil')]
        self.assertEqual(classify_history(rows), ('normal', 'recovered', 'unresolved'))

    def test_different_step_success_does_not_resolve(self):
        self.assertEqual(classify_history([
            ('[A220] Koble evidens', 'Gjennomført'),
            ('[A210] Kanonisk evidens', 'Avvik / feil')
        ]), ('normal', 'unresolved'))

    def test_old_success_does_not_resolve_new_failure(self):
        self.assertEqual(classify_history([
            ('[A210] E', 'Teknisk feil'), ('[A210] E', 'Gjennomført')
        ]), ('unresolved', 'normal'))

    def test_multiple_retries_mark_only_true_history(self):
        self.assertEqual(classify_history([
            ('[A210] E', 'Gjennomført'),
            ('[A210] E', 'Avvik / feil'),
            ('[A210] E', 'Avvik / feil'),
            ('[A220] E', 'Gjennomført'),
            ('[A220] E', 'Avvik / feil')
        ]), ('normal', 'recovered', 'recovered', 'normal', 'recovered'))

    def test_no_id_never_falsely_resolves(self):
        self.assertEqual(classify_history([('Unknown', 'Gjennomført'),
                                           ('Unknown', 'Avvik / feil')]),
                         ('normal', 'unresolved'))

    def test_names_and_status_are_read_only(self):
        original = 'Avvik / feil'
        self.assertEqual(history_label(original, 'recovered'), 'Avvik / feil (senere fullført)')
        self.assertEqual(history_label(original, 'unresolved'), 'Avvik / feil (uløst)')
        self.assertEqual(original, 'Avvik / feil')
        self.assertEqual(operation_key('[A260] KS'), 'A260')
        self.assertEqual(result_kind('Gjennomført'), 'success')


class PresentationTests(unittest.TestCase):
    def test_theme_colors_have_contrast(self):
        self.assertNotEqual(grip_palette(False), grip_palette(True))
        self.assertEqual(len(grip_palette(True)), 4)
        self.assertEqual(len(grip_palette(False)), 4)

    def test_fake_window_unmodified(self):
        class Fake: pass
        self.assertIs(extend_presentation_a42(Fake), Fake)

    def test_wrap_preserves_runner(self):
        class Fake:
            _a40_status_emphasis = True
            def _continue_job(self): return 12
        wrapped = extend_presentation_a42(Fake)
        self.assertIs(wrapped._continue_job, Fake._continue_job)
        self.assertIs(extend_presentation_a42(wrapped), wrapped)

    def test_nested_layout_lookup(self):
        class Item:
            def __init__(self, widget=None, layout=None):
                self._widget, self._layout = widget, layout
            def widget(self): return self._widget
            def layout(self): return self._layout
        class Layout:
            def __init__(self, items): self.items = items
            def count(self): return len(self.items)
            def itemAt(self, i): return self.items[i]
        button = object()
        inner = Layout([Item(widget=button)])
        root = Layout([Item(), Item(layout=inner)])
        self.assertEqual(_find_widget_layout(root, button), (inner, 0))
        self.assertIsNone(_find_widget_layout(root, object()))


if __name__ == '__main__':
    unittest.main()

class StableBatchSlotTests(unittest.TestCase):
    """Exercise actual layout relocation using a tiny QtWidgets substitute."""
    def test_hidden_parent_blocks_child_show_and_keeps_layout_stable(self):
        import sys
        from types import SimpleNamespace as N, ModuleType
        from unittest.mock import patch
        from gui_qt.presentation_v027_a42 import _install_batch_slot, _update_batch_slot

        class Item:
            def __init__(self, widget=None): self._widget=widget
            def widget(self): return self._widget
            def layout(self): return None
        class Layout:
            def __init__(self): self.items=[]
            def count(self): return len(self.items)
            def itemAt(self,i): return Item(self.items[i])
            def removeWidget(self,w): self.items.remove(w)
            def insertWidget(self,i,w): self.items.insert(i,w)
            def addWidget(self,w): self.items.append(w)
            def setContentsMargins(self,*a): pass
            def setSpacing(self,*a): pass
        class Widget:
            def __init__(self,parent=None): self.parent=parent;self.hidden=False;self._layout=None
            def setObjectName(self,name): pass
            def setVisible(self,yes): self.hidden=not yes
            def isHidden(self): return self.hidden
        class HLayout(Layout):
            def __init__(self,widget): super().__init__();widget._layout=self
        class Group:
            def __init__(self): self.l=Layout()
            def layout(self): return self.l
        class Button:
            def __init__(self): self.visible=False;self.parent=None
            def setVisible(self,yes): self.visible=yes
        class Api:
            jobs=(1,)
            def workspace(self): return N(jobs=self.jobs)
        qt=ModuleType('PySide6.QtWidgets')
        qt.QWidget,qt.QHBoxLayout,qt.QFrame=Widget,HLayout,Widget
        group=Group()
        button=Button()
        neighbor=object()
        group.l.items=[button,neighbor]
        w=N(v025_a3_basic_button=button,_a2_step_groups={'run':group},api=Api())
        with patch.dict(sys.modules,{'PySide6.QtWidgets':qt}):
            _install_batch_slot(w)
            slot=w._a42_batch_slot
            self.assertTrue(slot.isHidden())
            self.assertIs(group.l.items[0],slot)
            self.assertIs(group.l.items[1],neighbor)
            for i in range(20):
                button.setVisible(True)
                self.assertTrue(slot.isHidden())
                self.assertIs(group.l.items[1],neighbor)
                _update_batch_slot(w)
            w.api.jobs=(1,2)
            _update_batch_slot(w)
            self.assertFalse(slot.isHidden())
            self.assertIs(group.l.items[1],neighbor)
