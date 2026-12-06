"""A60: layout only; retain the existing control instances and callbacks."""
from __future__ import annotations

import ast
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
# Subprocess execution on Windows starts with tests/, not the repo root.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from gui_qt import compact_basic_v027_a60 as compact


class LayoutPolicyTests(unittest.TestCase):
    def test_four_entries_fit_in_one_row(self):
        self.assertEqual(compact.column_count(800, (180, 190, 155, 170)), 4)

    def test_result_grid_uses_two_columns_if_four_do_not_fit(self):
        self.assertEqual(compact.column_count(450, (180, 190, 155, 170)), 2)

    def test_narrow_or_large_font_falls_back_to_one_column(self):
        self.assertEqual(compact.column_count(320, (230, 240, 220, 210)), 1)

    def test_column_threshold_includes_actual_gap(self):
        self.assertEqual(compact.column_count(406, (200, 200), (2, 1)), 2)
        self.assertEqual(compact.column_count(405, (200, 200), (2, 1)), 1)

    def test_empty_and_single_visible_control_need_only_one_column(self):
        self.assertEqual(compact.column_count(900, ()), 1)
        self.assertEqual(compact.column_count(900, (300,)), 1)

    def test_hidden_controls_do_not_leave_visible_holes(self):
        self.assertEqual(compact.packed_indices((True, False, True, False, False), 2),
                         ((1, 0, 0), (3, 0, 1), (4, 1, 0), (0, 1, 1), (2, 2, 0)))

    def test_packing_preserves_every_control_once(self):
        for columns in (1, 2, 4):
            for hidden in ((False,) * 5, (True,) * 5, (False, True, False, True, False)):
                cells = compact.packed_indices(hidden, columns)
                self.assertEqual(sorted(i for i, _, _ in cells), list(range(5)))
                self.assertEqual(len({(row, col) for _, row, col in cells}), 5)

    def test_locate_finds_nested_layout_and_widget(self):
        widget = object()
        item = NS(widget=lambda: widget, layout=lambda: None)
        nested = NS(count=lambda: 1, itemAt=lambda _: item)
        root = NS(count=lambda: 1, itemAt=lambda _: NS(widget=lambda: None, layout=lambda: nested))
        self.assertEqual(compact.locate(root, widget), (nested, 0))
        self.assertEqual(compact.locate(root, nested), (root, 0))
        self.assertIsNone(compact.locate(root, object()))

    def test_present_accepts_live_nested_widget_layout_and_missing_stop(self):
        start, meta, missing = object(), object(), object()
        def item(widget=None, layout=None):
            return NS(widget=lambda: widget, layout=lambda: layout)
        def layout(*items):
            return NS(count=lambda: len(items), itemAt=lambda i: items[i])
        nested = layout(item(meta))
        host = NS(layout=lambda: nested)
        root = layout(item(start), item(host))
        self.assertIsNone(compact.locate(root, meta))
        self.assertEqual(compact.locate(root, meta, nested_widgets=True), (nested, 0))
        self.assertEqual(compact._present(root, (start, missing, None, meta)), (start, meta))

    def test_installer_does_not_gate_core_page_on_optional_controls(self):
        tree = ast.parse((ROOT / 'gui_qt/compact_basic_v027_a60.py').read_text('utf-8'))
        install = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'install')
        # All early returns must precede optional anchor discovery; one absent
        # specialist control must not silently leave the whole a59 layout in use.
        discovery = next(n for n in install.body if isinstance(n, ast.Assign)
                         and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'issues')
        self.assertFalse(any(isinstance(n, ast.Return) and n.lineno > discovery.lineno
                             and isinstance(n.value, ast.Constant) and n.value.value is False
                             for n in ast.walk(install)))

    def test_moving_preserves_explicitly_hidden_and_disabled_state(self):
        for hidden in (True, False):
            widget = NS(isHidden=lambda: hidden, setVisible=Mock(), isEnabled=lambda: False)
            root = NS(count=lambda: 1, itemAt=lambda _: NS(widget=lambda: widget, layout=lambda: None),
                      removeWidget=Mock())
            dest = NS(addWidget=Mock())
            self.assertTrue(compact._move(root, widget, dest))
            root.removeWidget.assert_called_once_with(widget)
            dest.addWidget.assert_called_once_with(widget)
            widget.setVisible.assert_called_once_with(not hidden)
            self.assertFalse(widget.isEnabled())

    def test_no_install_on_legacy_or_already_installed_window(self):
        self.assertFalse(compact.install(NS()))
        self.assertFalse(compact.install(NS(_a60_basic_compact=object())))

    def test_installed_after_real_a58_projection(self):
        source = (ROOT / 'gui_qt/detail_integration_v027_a48.py').read_text(encoding='utf-8')
        node = next(n for n in ast.parse(source).body
                    if isinstance(n, ast.FunctionDef) and n.name == 'install')
        code = ast.get_source_segment(source, node)
        self.assertLess(code.index('install_run_planning(window)'), code.index('install_compact_basic(window)'))

    def test_presentation_has_no_new_runner_or_joblist_mutator(self):
        tree = ast.parse((ROOT / 'gui_qt/compact_basic_v027_a60.py').read_text(encoding='utf-8'))
        calls = {n.func.attr for n in ast.walk(tree)
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        self.assertFalse(calls.intersection({'run_job', '_start_worker', 'set_workflow',
                                             'save_job_list', 'create_job'}))
        self.assertNotIn('resize', calls)
        self.assertNotIn('setGeometry', calls)


class NativeLayoutTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec('PySide6') is not None, 'Native PySide6 mangler')
    def test_native_compaction_and_action_identity(self):
        proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), '--native'],
                              cwd=ROOT, env=dict(os.environ, QT_QPA_PLATFORM='offscreen'),
                              capture_output=True, timeout=60)
        output = (proc.stdout + proc.stderr).decode('utf-8', errors='replace')
        self.assertEqual(proc.returncode, 0, output)
        self.assertIn('A60_NATIVE_OK', output)

    @unittest.skipUnless(importlib.util.find_spec('PySide6') is not None, 'Native PySide6 mangler')
    def test_native_optional_anchor_absent_still_compacts(self):
        proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), '--native', '--optional-missing'],
                              cwd=ROOT, env=dict(os.environ, QT_QPA_PLATFORM='offscreen'),
                              capture_output=True, timeout=60)
        output = (proc.stdout + proc.stderr).decode('utf-8', errors='replace')
        self.assertEqual(proc.returncode, 0, output)
        self.assertIn('A60_NATIVE_OK', output)


def native(optional_missing=False):
    from PySide6.QtWidgets import (QApplication, QWidget, QScrollArea, QGroupBox, QVBoxLayout,
        QHBoxLayout, QBoxLayout, QGridLayout, QPushButton, QToolButton, QMenu, QLabel,
        QProgressBar, QCheckBox, QComboBox)
    from PySide6.QtCore import QObject
    from PySide6.QtGui import QAction
    app = QApplication([])
    w = QWidget(); w.resize(1260, 750)
    w._basic_page = w; w._a58_installed = True
    page = QVBoxLayout(w); area = QScrollArea(w); area.setWidgetResizable(True); page.addWidget(area)
    body = QWidget(); area.setWidget(body); outer = QHBoxLayout(body); outer.addStretch(1)
    content = QWidget(body); content.setMaximumWidth(980); outer.addWidget(content, 8); outer.addStretch(1)
    layout = QVBoxLayout(content); layout.addWidget(QLabel('Kontroller et arkivuttrekk', content))
    layout.addWidget(QLabel('Velg uttrekk · Velg arbeidsmappe · Velg kontroller · Start', content))
    selector = QGroupBox('Uttrekk', content); w.v022_selector_group = selector
    sl = QVBoxLayout(selector); sr = QHBoxLayout(); sl.addLayout(sr)
    w.v022_job_selector = QComboBox(selector); w.v022_job_selector.addItem('JOB-001 · Syntetisk'); sr.addWidget(w.v022_job_selector)
    w.v022_new_job_button = QPushButton('Legg til nytt uttrekk', selector); sr.addWidget(w.v022_new_job_button)
    sl.addWidget(QLabel('Registrert', selector)); sl.addWidget(QLabel('Lagring: Lagret', selector)); layout.addWidget(selector)
    nav = QHBoxLayout(); w._a2_navigation = nav; w._a2_step_buttons = {}
    for key in ('source', 'work', 'run', 'overview'):
        b = QPushButton(key, content); b.setMinimumHeight(40); nav.addWidget(b); w._a2_step_buttons[key] = b
    layout.addLayout(nav)
    source = QGroupBox('1. Uttrekk', content); source.setLayout(QVBoxLayout()); source.hide(); layout.addWidget(source)
    run = QGroupBox('3. Kontroller / kjør', content); layout.addWidget(run); root = QVBoxLayout(run)
    w._a2_step_groups = {'source': source, 'run': run}
    overview = QWidget(content); ov = QVBoxLayout(overview); layout.addWidget(overview); overview.hide(); w._a2_overview_page = overview
    ogrid = QGridLayout(); ov.addLayout(ogrid)
    for i, key in enumerate(('analysis', 'classic', 'ks', 'runs')):
        b = QPushButton(key, overview); b.setObjectName('a45_workspace_' + key); ogrid.addWidget(b, i // 2, i % 2)
    more = QToolButton(run); more.setText('Flere valg…'); menu = QMenu(more); more.setMenu(menu)
    rerun = menu.addAction('Kjør på nytt')
    w._a15_more_actions = {} if optional_missing else {'rerun': rerun}
    root.addWidget(more)
    # Match a58's real projection: checkbox and action rows are nested, and
    # _a58_actions contains a QAction as well as the two QPushButtons.
    index = QGroupBox('Indeks', run); il = QVBoxLayout(index); root.addWidget(index)
    index_row = QHBoxLayout(); il.addLayout(index_row)
    w._a58_checks = [QCheckBox('A270 – Metadataindekser', index), QCheckBox('A280 – Dokumentfulltekst', index)]
    for b in w._a58_checks: index_row.addWidget(b)
    index_row.addStretch(1)
    w._a58_checks[0].setChecked(True); w._a58_checks[1].setEnabled(False)
    w._a58_label = QLabel('Indeksressursbehov: ikke undersøkt. Kontrolleres før start.', index); il.addWidget(w._a58_label)
    index_actions = QHBoxLayout(); il.addLayout(index_actions)
    w._a58_actions = [QAction('Kjøreplan og indekser…', w), QPushButton('Kjøreplan og indekser…', index), QPushButton('Indeksstatus og etterarbeid…', index)]
    for b in w._a58_actions[1:]: index_actions.addWidget(b)
    index_actions.addStretch(1)
    paths = QHBoxLayout(); root.addLayout(paths); paths.addWidget(QLabel('Lagret kontroll (valgfritt):', run))
    w._a3_run_joblist_path = QLabel('syntetisk.n5jobs', run); paths.addWidget(w._a3_run_joblist_path)
    counters = {}
    def btn(name, text, where):
        button = QPushButton(text, run); setattr(w, name, button); where.addWidget(button)
        counters[name] = 0
        def clicked(): counters[name] += 1
        button.clicked.connect(clicked)
        return button
    btn('_a3_run_open_joblist', 'Åpne…', paths); btn('_a3_run_save_joblist', 'Lagre som…', paths)
    root.addWidget(QLabel('Kontroller som skal kjøres', run))
    left = QGroupBox('Kontroller', run); left.setObjectName('a15_controls_panel'); ll = QVBoxLayout(left)
    for name in ('DWM', 'Siegfried', 'Arkade Noark', 'Arkade PRONOM'): ll.addWidget(QCheckBox(name, left))
    right = QGroupBox('Vinduer', run); right.setObjectName('a15_auto_windows_panel'); rl = QVBoxLayout(right)
    for name in ('Analyse', 'Kjøredetaljer', 'Kjørelogg'): rl.addWidget(QCheckBox(name, right))
    rl.addStretch(1)
    panels = QBoxLayout(QBoxLayout.Direction.LeftToRight); panels.addWidget(left); panels.addWidget(right); root.addLayout(panels)
    old = QObject(run); old.panels = panels
    if not optional_missing:
        w._a15_responsive_panels = old; run.installEventFilter(old)
    row = QHBoxLayout(); root.addLayout(row)
    start = btn('basic_run_button', 'Start kontroll', row); stop = btn('basic_stop_button', 'Stopp kjøring', row); stop.hide(); row.addStretch(1)
    if optional_missing:
        # A hidden legacy Stop may not be a member of step 3. This used to
        # reject the whole install before any margin or panel was changed.
        row.removeWidget(stop)
        stop.setParent(w)
        stop.hide()
    row = QHBoxLayout(); root.addLayout(row); btn('basic_continue_button', 'Fortsett jobb', row)
    reset = btn('basic_reset_button', 'Nullstill jobb', row); reset.setEnabled(False); row.addStretch(1)
    w.basic_status = QLabel('Klar · 0% fullført', run); root.addWidget(w.basic_status)
    w.basic_progress = QProgressBar(run); root.addWidget(w.basic_progress)
    row = QHBoxLayout(); root.addLayout(row)
    btn('basic_results_button', 'Analyse…', row); btn('basic_details_button', 'Kjøredetaljer…', row); btn('a12_ks_basic_button', 'Kvalitetssikring…', row)
    btn('a10_basic_all_button', 'Kjør alle klare (3)', root)
    btn('v025_a3_basic_button', 'Fortsett og kjør resterende (3)', root)
    extra = btn('a14_basic_button', 'Legg til / kjør deljobb på nytt…', root)
    classic = btn('classic', 'Resultatvisninger…', root); classic.setObjectName('a45_run_classic')
    for button in (w.basic_results_button, w.basic_details_button, w.a12_ks_basic_button, classic):
        button.setMinimumWidth(200)
    w.show(); app.processEvents()
    assert compact.install(w)
    app.processEvents()
    assert not compact.install(w)
    assert content.maximumWidth() == 1320
    assert w._a60_index_compacted
    if optional_missing:
        assert any('basic_stop_button' in issue for issue in w._a60_layout_missing)
        assert stop.parentWidget() is w
    else:
        assert not w._a60_layout_missing, w._a60_layout_missing
    assert w._a58_checks[0].parentWidget() is left and w._a58_checks[0].isChecked()
    assert not w._a58_checks[1].isEnabled()
    assert w._a58_label.parentWidget() is right and index.isHidden()
    assert w.basic_run_button is start and stop.isHidden()
    start.click(); assert counters['basic_run_button'] == 1
    classic.click(); assert counters['classic'] == 1
    actions = {a.text(): a for a in menu.actions()}
    action = actions['Nullstill jobb…']; assert not action.isEnabled()
    reset.setEnabled(True); w._a60_basic_compact.sync_actions(); assert action.isEnabled()
    action.trigger(); assert counters['basic_reset_button'] == 1 and not reset.isVisible()
    actions['Legg til / kjør deljobb på nytt…'].trigger(); assert counters['a14_basic_button'] == 1 and not extra.isVisible()
    for width in (1260, 740, 1260):
        w.resize(width, 680); app.processEvents(); w._a60_basic_compact.reflow(); app.processEvents()
        assert start.isVisible() and stop.isHidden()
        assert w._a58_checks[0].isChecked() and not w._a58_checks[1].isEnabled()
        assert classic.isVisible()
        result_grid, position = compact.locate(root, classic)
        cells = [result_grid.getItemPosition(compact.locate(root, button)[1])
                 for button in (w.basic_results_button, classic, w.a12_ks_basic_button, w.basic_details_button)]
        # All four fit on the wide viewport; the 200px minima force wrapping
        # on the narrower viewport. Do not assert OS-specific pixel heights.
        assert len({cell[0] for cell in cells}) == (1 if width == 1260 else 2), cells
    w.close(); app.processEvents(); print('A60_NATIVE_OK')


if __name__ == '__main__':
    if '--native' in sys.argv:
        native('--optional-missing' in sys.argv)
    else:
        unittest.main()
