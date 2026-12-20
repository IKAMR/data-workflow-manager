"""QA-02: fixed annual legend/axis, responsive controls, untouched counts."""
from copy import deepcopy
from importlib.util import find_spec
from types import SimpleNamespace
import unittest

from gui_qt.annual_chart_layout_v031_a30 import (
    YearPlot, format_count, scale_ticks, wrapped_rects,
)


class PlotGeometryTests(unittest.TestCase):
    def test_long_series_scrolls_only_year_coordinates(self):
        plot = YearPlot(115, 615, 82, 120)
        self.assertEqual(plot.width, 500)
        self.assertEqual(plot.maximum_offset, 120*82-500)
        self.assertEqual(list(plot.visible_indices(0)), list(range(7)))
        for offset in (0, plot.maximum_offset//2, plot.maximum_offset):
            for i in plot.visible_indices(offset):
                self.assertLess(plot.x(i, offset), plot.right)
                self.assertGreater(plot.x(i, offset)+plot.group_width, plot.left)
            self.assertIsNone(plot.index_at(plot.left-1, offset))
            self.assertIsNone(plot.index_at(plot.right, offset))
            self.assertIn(plot.index_at(plot.left, offset), plot.visible_indices(offset))
        self.assertEqual(list(plot.visible_indices(plot.maximum_offset))[-1], 119)
        self.assertEqual(plot.x(119, plot.maximum_offset)+82, plot.right)

    def test_exact_boundary_short_empty_and_narrow(self):
        plot = YearPlot(60, 224, 82, 10)
        self.assertEqual(list(plot.visible_indices(82)), [1, 2])
        self.assertEqual(plot.offset(-100), 0)
        self.assertEqual(plot.offset(9999), plot.maximum_offset)
        self.assertEqual(YearPlot(56, 1300, 82, 3).maximum_offset, 0)
        self.assertEqual(list(YearPlot(56, 56, 82, 8).visible_indices(0)), [])
        self.assertEqual(list(YearPlot(56, 650, 82, 0).visible_indices(0)), [])

    def test_scale_ticks_are_integral_unique_and_full_range(self):
        for maximum in (0, 1, 2, 3, 4, 365, 10**14+1):
            ticks = scale_ticks(maximum)
            self.assertEqual(ticks[0], 0)
            self.assertEqual(ticks[-1], max(1, maximum))
            self.assertEqual(list(ticks), sorted(set(ticks)))
            self.assertTrue(all(type(t) is int for t in ticks))
        self.assertEqual(format_count(100000000000000), '100 000 000 000 000')

    def test_wrapping_keeps_order_and_does_not_overlap(self):
        sizes = ((120, 20), (165, 20), (220, 35), (150, 20), (170, 20))
        for width in (210, 400, 1920):
            rects, h = wrapped_rects(sizes, width, 7)
            self.assertEqual(len(rects), len(sizes))
            for i, (x,y,w,height) in enumerate(rects):
                self.assertLessEqual(x+w, width)
                self.assertLessEqual(y+height, h)
                for X,Y,W,H in rects[:i]:
                    self.assertTrue(x >= X+W or X >= x+w or y >= Y+H or Y >= y+height)
            self.assertEqual(h, max(y+height for _,y,_,height in rects))
        self.assertEqual(wrapped_rects([], 200), ((), 0))


@unittest.skipUnless(find_spec('PySide6'), 'PySide6 ikke installert')
class NativeChartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def chart(self):
        from gui_qt.result_center_v018_a13 import METRICS, YearBarChart
        d = YearBarChart()
        self.addCleanup(d.close)
        d.resize(590, 380)
        d.show()
        self.app.processEvents()
        rows = tuple({'year': str(1900+i), 'folder': i+1, 'registration': 10**9+i,
                      'journal': None if i%2 else 0,
                      'document_description': i*14000000, 'document_object': i*24000000}
                     for i in range(100))
        keys = tuple(k for k,_ in METRICS)
        d.set_data(SimpleNamespace(rows=rows), keys)
        self.app.processEvents()
        return d, rows, keys

    def test_native_scroll_keeps_axis_and_legend_pixel_identical(self):
        d, rows, keys = self.chart()
        original = deepcopy(rows)
        bar = d.horizontalScrollBar()
        plot = d._plot()
        self.assertEqual(bar.maximum(), plot.maximum_offset)
        self.assertGreater(bar.maximum(), 0)
        self.assertFalse(d.verticalScrollBar().isVisible())
        start = d.viewport().grab().toImage()
        # QPixmap dimensions may be in device pixels. Compare fixed regions
        # using logical-to-device scale, also with fractional Windows DPI.
        dpr = start.devicePixelRatio()
        axis_width = int(plot.left*dpr)
        legend_height = int((d._legend()[1]+5)*dpr)
        for offset in (bar.maximum()//2, bar.maximum()):
            bar.setValue(offset)
            self.app.processEvents()
            image = d.viewport().grab().toImage()
            self.assertEqual(start.copy(0, 0, axis_width, start.height()),
                             image.copy(0, 0, axis_width, image.height()))
            self.assertEqual(start.copy(0, 0, start.width(), legend_height),
                             image.copy(0, 0, image.width(), legend_height))
            self.assertNotEqual(start, image)
        self.assertEqual(rows, original)

    def test_series_colors_global_scale_resize_and_empty(self):
        from PySide6.QtGui import QFont
        d, rows, keys = self.chart()
        colors = {k: c.name() for k,_,c in d._metrics()}
        bar = d.horizontalScrollBar()
        bar.setValue(bar.maximum()//2)
        position = bar.value()
        d.set_data(SimpleNamespace(rows=rows), ('journal','document_object'))
        self.app.processEvents()
        self.assertEqual(d._maximum, rows[-1]['document_object'])
        self.assertEqual({k:c.name() for k,_,c in d._metrics()},
                         {k:colors[k] for k in ('journal','document_object')})
        self.assertEqual(bar.value(), min(position,bar.maximum()))
        self.assertIsNone(rows[1]['journal'])
        self.assertEqual(rows[0]['journal'], 0)
        d.set_data(SimpleNamespace(rows=rows), ())
        self.assertEqual(bar.maximum(), 0)
        d.set_data(SimpleNamespace(rows=rows), keys)
        font = QFont(d.font());font.setPointSize(17);d.setFont(font)
        d.resize(310, 420)
        self.app.processEvents()
        positions, h = d._legend()
        self.assertEqual(len(positions), 5)
        self.assertGreater(len({y for _,y,_,_ in positions}), 1)
        self.assertGreater(d.height(), h)
        self.assertEqual(bar.maximum(), d._plot().maximum_offset)
        d.resize(1600, 550);self.app.processEvents()
        self.assertEqual(bar.maximum(), d._plot().maximum_offset)
        d.set_data(SimpleNamespace(rows=rows[:1]), keys)
        self.app.processEvents()
        self.assertEqual(bar.maximum(), 0)
        d.set_data(SimpleNamespace(rows=()), keys)
        self.assertEqual(bar.maximum(), 0)

    def test_native_controls_wrap_without_recreating_widgets(self):
        from PySide6.QtWidgets import QWidget, QCheckBox, QComboBox
        from gui_qt.annual_controls_v031_a30 import AnnualControlLayout
        parent = QWidget();self.addCleanup(parent.close)
        controls = AnnualControlLayout(parent)
        widgets = [QCheckBox('Registreringer / journalposter', parent),
                   QCheckBox('Dokumentbeskrivelser', parent),
                   QCheckBox('Dokumentobjekter', parent), QComboBox(parent)]
        widgets[-1].addItems(['Diagram + tabell','Diagram','Tabell'])
        for widget in widgets:
            controls.addWidget(widget)
        widgets[0].setChecked(True)
        parent.resize(350, 180);parent.show();self.app.processEvents()
        narrow_y = {w.geometry().y() for w in widgets}
        self.assertGreater(len(narrow_y), 1)
        self.assertTrue(all(w.geometry().right() < parent.width() for w in widgets))
        parent.resize(1500, 180);self.app.processEvents()
        self.assertEqual(len({w.geometry().y() for w in widgets}), 1)
        self.assertTrue(widgets[0].isChecked())
        self.assertTrue(all(w.parentWidget() is parent for w in widgets))


if __name__ == '__main__':
    unittest.main()
