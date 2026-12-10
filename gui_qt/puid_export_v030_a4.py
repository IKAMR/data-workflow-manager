"""A4 fix3: restore the original v0.2.8 dedicated PUID workbench.

The ordinary Analysis view owns fast, cached aggregate format statistics.
The specialist PUID dialog owns individual-file filtering, MIN/MAX, export,
manifest verification and history. No duplicate statistics table is injected.
"""
from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QAbstractButton, QFileDialog, QGroupBox, QLabel, QMessageBox, QPushButton,
)

from app.output_location_v030_a10 import propose_output, prepare_proposed_output

_OUTPUT_PREFIX = 'analysis/v030_a4/output_root/'


def _label_unknown_in_summary():
    """Explain unidentified pseudo-groups in ordinary Analysis only."""
    from gui_qt import analysis_workspace_v027_a2 as analysis
    if getattr(analysis, '_a4_unknown_puid_labels', False):
        return
    original = analysis.format_rows
    from app.noark5_document_workbench_v027_a6 import PSEUDO

    def readable_rows(snapshot):
        result = []
        for row in original(snapshot):
            item = dict(row)
            puid = item.get('puid', '')
            if puid in PSEUDO:
                item['puid'] = PSEUDO[puid] + ' (' + puid + ')'
                item['name'] = item.get('name') or PSEUDO[puid]
            elif not puid:
                item['puid'] = 'Ukjent – ingen PUID'
                item['name'] = item.get('name') or 'Årsak ikke klassifisert – se PUID-oversikt'
            result.append(item)
        return tuple(result)

    analysis.format_rows = readable_rows
    analysis._a4_unknown_puid_labels = True


def _install_specialised_workbench():
    """Retain the v0.2.8 three-pane MAX / one-pane MIN PUID window."""
    from gui_qt import individual_analysis_v027_a46 as source
    base = source.Noark5ControlWorkspaceV46
    if getattr(base, '_a4_restored_workbench', False):
        return

    class PuidWorkspaceA4(base):
        _a4_restored_workbench = True

        def __init__(self, snapshot, settings=None, parent=None, *,
                     initial_puid='', initial_part=''):
            super().__init__(snapshot, settings, parent,
                             initial_puid=initial_puid, initial_part=initial_part)
            # Override older a8's global output preference: never use an output
            # directory from another job (e.g. 1547_007 while in 1547_005).
            self._a4_output_key = _OUTPUT_PREFIX + str(snapshot.job_id)
            self._output_root = str(self._copy_settings.value(
                self._a4_output_key, '') or '').strip()
            suggested = propose_output(snapshot) if not self._output_root else None
            self.output_path.setText(
                self._output_root or ('Foreslått: ' + str(suggested) if suggested
                                     else 'Ikke valgt for ' + str(snapshot.job_id)))

        def _choose_output(self):
            from pathlib import Path
            previous = self._output_root
            suggested = propose_output(self.snapshot) if not previous or not Path(previous).is_dir() else None
            selected = ''
            if suggested is not None:
                answer = QMessageBox.question(
                    self, 'Foreslått outputmappe',
                    'Bruk denne outputmappen?\n\n' + str(suggested)
                    + '\n\nMappen opprettes om nødvendig. Velg Nei for en annen mappe.',
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                    | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Yes)
                if answer == QMessageBox.StandardButton.Cancel:
                    return False
                if answer == QMessageBox.StandardButton.Yes:
                    try:
                        selected = str(prepare_proposed_output(self.snapshot, suggested))
                    except (OSError, ValueError, RuntimeError) as exc:
                        QMessageBox.warning(self, 'Outputmappe', str(exc))
                        return False
            if not selected:
                start = previous if previous and Path(previous).is_dir() else ''
                if not start and suggested is not None:
                    start = str(suggested if suggested.is_dir() else suggested.parent)
                if not start:
                    work = Path(self.snapshot.work)
                    if work.is_absolute() and work.is_dir():
                        start = str(work.parent)
                selected = QFileDialog.getExistingDirectory(
                    self, 'Velg outputområde for ' + str(self.snapshot.job_id), start)
            if not selected:
                return False
            self._output_root = selected
            self.output_path.setText(selected)
            self._copy_settings.setValue(self._a4_output_key, selected)
            self._copy_settings.sync()
            return True

    source.Noark5ControlWorkspaceV46 = PuidWorkspaceA4


def _hide_duplicate_basic_open(window):
    """Hide only the extra 'Åpne' in Basic overview step 3 card."""
    overview = getattr(window, '_a2_overview_page', None)
    if overview is None:
        return False
    hidden = False
    for candidate in overview.findChildren(QAbstractButton):
        if candidate.text().strip() != 'Åpne':
            continue
        parent = candidate.parentWidget()
        for _ in range(4):
            if parent is None or parent is overview:
                break
            labels = [w.text().lower() for w in parent.findChildren(QLabel)]
            labels += [w.title().lower() for w in parent.findChildren(QGroupBox)]
            if isinstance(parent, QGroupBox):
                labels.append(parent.title().lower())
            if any('kontroller og kjøring' in value or
                   'kontroller og kjør' in value for value in labels):
                candidate.hide()
                hidden = True
                break
            parent = parent.parentWidget()
    return hidden


def install(window):
    if getattr(window, '_puid_export_v030_a4_installed', False):
        return True
    base = getattr(window, '_analysis_dialog_class', None)
    if base is None or not callable(getattr(base, '_open_controls', None)):
        return False
    _install_specialised_workbench()
    _label_unknown_in_summary()

    class AnalysisWithPuidExportA4(base):
        def __init__(self, snapshot, parent=None):
            super().__init__(snapshot, parent)
            self.puid_export_a4 = QPushButton(
                'PUID-oversikt / filtrer og kopier dokumentfiler…', self)
            self.puid_export_a4.setObjectName('a4_open_puid_export')
            self.puid_export_a4.setToolTip(
                'Åpner det separate v0.2.8-baserte PUID-vinduet med MIN/MAX, '
                'PUID-filtre, filkopiering, manifest og historikk.')
            self.puid_export_a4.clicked.connect(lambda: self._open_controls())
            layout = self.layout()
            layout.insertWidget(min(1, layout.count()), self.puid_export_a4)

    window._analysis_dialog_class = AnalysisWithPuidExportA4
    window._puid_export_v030_a4_installed = True
    _hide_duplicate_basic_open(window)
    QTimer.singleShot(0, lambda: _hide_duplicate_basic_open(window))
    from gui_qt.puid_layout_v030_a5 import install as install_a5_layout
    install_a5_layout(window)
    return True
