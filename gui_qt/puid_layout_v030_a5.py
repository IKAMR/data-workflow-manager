"""v0.3.0-a5: make the existing PUID workbench easier to use.

No change to the file inventory, PUID classification, copy code or saved results.
This is installed after the a4 PUID integration.
"""
from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QHBoxLayout, QSizePolicy
from .table_widths_v030_a8 import TableWidths


def _install_analysis_button(window):
    previous = window._analysis_dialog_class
    if getattr(previous, '_a5_compact_puid_entry', False):
        return

    class AnalysisA5(previous):
        _a5_compact_puid_entry = True

        def __init__(self, snapshot, parent=None):
            super().__init__(snapshot, parent)
            self._a8_widths = TableWidths(self.table)
            QTimer.singleShot(0, self._a8_apply_widths)
            button = getattr(self, 'puid_export_a4', None)
            section = getattr(self, 'section', None)
            if button is None or section is None:
                return
            header_parent = section.parentWidget()
            if header_parent is None or header_parent.layout() is None:
                return
            inner = header_parent.layout()
            # Move (do not duplicate) the a4 button to the actual format
            # section heading. Keep the existing click handler unchanged.
            self.layout().removeWidget(button)
            inner.removeWidget(section)
            header = QHBoxLayout()
            header.setContentsMargins(0, 0, 0, 0)
            header.addWidget(section)
            header.addStretch(1)
            button.setText('PUID / filutkopiering…')
            button.setMinimumWidth(0)
            button.setSizePolicy(QSizePolicy.Policy.Fixed,
                                 QSizePolicy.Policy.Fixed)
            header.addWidget(button)
            inner.insertLayout(0, header)
            self.areas.currentRowChanged.connect(self._a5_update_entry)
            QTimer.singleShot(0, self._a5_update_entry)

        def _a8_apply_widths(self):
            widths = getattr(self, '_a8_widths', None)
            row = self.areas.currentItem()
            if widths is not None and row is not None:
                widths.apply('analysis/' + row.text())

        def _rows(self, headers, data, payloads):
            widths = getattr(self, '_a8_widths', None)
            if widths is not None:
                widths.busy = True
            try:
                result = super()._rows(headers, data, payloads)
            finally:
                if widths is not None:
                    widths.busy = False
            self._a8_apply_widths()
            return result

        def _a5_update_entry(self, *_):
            button = getattr(self, 'puid_export_a4', None)
            if button is None:
                return
            row = self.areas.currentItem()
            text = row.text().strip().lower() if row else ''
            # Offer the specialist view only in its natural context.
            button.setVisible('dokumenter og filformater' in text)

    window._analysis_dialog_class = AnalysisA5


def _install_puid_layout():
    from gui_qt import individual_analysis_v027_a46 as source
    previous = source.Noark5ControlWorkspaceV46
    if getattr(previous, '_a5_puid_layout', False):
        return

    class PuidWorkspaceA5(previous):
        _a5_puid_layout = True

        def __init__(self, snapshot, settings=None, parent=None, *,
                     initial_puid='', initial_part=''):
            super().__init__(snapshot, settings, parent,
                             initial_puid=initial_puid,
                             initial_part=initial_part)
            self._a8_group_widths = TableWidths(self.group_table)
            QTimer.singleShot(0, self._a8_fit_groups)
            splitter = getattr(self, 'splitter', None)
            if splitter is None or splitter.count() != 3:
                return
            # Give the PUID groups the largest share; allow users to resize
            # all three panes. Do not shrink the copy controls at the bottom.
            for index, stretch in enumerate((2, 6, 3)):
                splitter.setStretchFactor(index, stretch)
            self._a16_splitter_manual = False
            self._a16_splitter_ready = True
            splitter.splitterMoved.connect(self._a16_splitter_moved)
            QTimer.singleShot(0, self._a16_fit_splitter)
            # The export remains explicitly gated by the original source
            # index and explicit target directory; never auto-copy.

        def _a16_splitter_moved(self, *_):
            self._a16_splitter_manual = True

        def _a16_fit_splitter(self):
            if (not getattr(self, '_a16_splitter_ready', False)
                    or self._a16_splitter_manual or self._a9_compact):
                return
            available = self.splitter.width() - 2*self.splitter.handleWidth()
            if available <= 0:
                return
            left = min(340, max(170, int(available*.18)))
            right = min(420, max(240, int(available*.25)))
            self.splitter.setSizes([left, max(1, available-left-right), right])
            self._a8_fit_groups()

        def resizeEvent(self, event):
            super().resizeEvent(event)
            self._a16_fit_splitter()

        def _a8_fit_groups(self):
            widths = getattr(self, '_a8_group_widths', None)
            if widths is not None:
                widths.apply('puid/' + ('min' if self._a9_compact else 'max'))

        def _show_groups(self):
            widths = getattr(self, '_a8_group_widths', None)
            if widths is not None:
                widths.busy = True
            try:
                result = super()._show_groups()
            finally:
                if widths is not None:
                    widths.busy = False
            self._a8_fit_groups()
            return result

        def _set_compact(self, compact, *, persist=True):
            widths = getattr(self, '_a8_group_widths', None)
            if widths is not None:
                widths.busy = True
            try:
                result = super()._set_compact(compact, persist=persist)
            finally:
                if widths is not None:
                    widths.busy = False
            self._a16_fit_splitter()
            self._a8_fit_groups()
            return result

        def _completed(self, value):
            copying = bool(getattr(self, '_copy_mode', False))
            super()._completed(value)
            if copying or not getattr(self, 'meta', None):
                return
            # Compare independently persisted summary counts and individual
            # file evidence. Report divergence; never silently discard files
            # or manufacture matches when the underlying classes differ.
            try:
                from gui_qt import analysis_workspace_v027_a2 as summary
                figures = summary.format_rows(self.snapshot)
                aggregate = sum(int(row.get('count') or 0) for row in figures
                                if row.get('puid') in ('Ukjent – ingen PUID',
                                                      '__unidentified__', ''))
                categories = {key:sum(int(row.get('count') or 0)
                               for row in getattr(self, '_groups', ())
                               if row.get('puid') == key)
                              for key in ('__unidentified__','__error__','__ambiguous__')}
                evidence=categories['__unidentified__']
                if aggregate or any(categories.values()):
                    self.status.setText(self.status.text() +
                        f' | Analyse: {aggregate} uten PUID. Filregister: {evidence} uidentifiserte, '
                        f"{categories['__error__']} identifikasjonsfeil, {categories['__ambiguous__']} flertydige. "
                        'Ulike kategorier og mulige ulike populasjoner; avstem før full eksport.')
            except (TypeError, ValueError, KeyError, AttributeError):
                pass

    source.Noark5ControlWorkspaceV46 = PuidWorkspaceA5


def install(window):
    """Apply additive a5 presentation changes to the installed a4 UI."""
    if getattr(window, '_puid_layout_v030_a5_installed', False):
        return True
    if not getattr(window, '_puid_export_v030_a4_installed', False):
        return False
    _install_analysis_button(window)
    _install_puid_layout()
    window._puid_layout_v030_a5_installed = True
    return True
