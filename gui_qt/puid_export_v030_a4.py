"""A4 fix3: restore the original v0.2.8 dedicated PUID workbench.

The ordinary Analysis view owns fast, cached aggregate format statistics.
The specialist PUID dialog owns individual-file filtering, MIN/MAX, export,
manifest verification and history. No duplicate statistics table is injected.
"""
from __future__ import annotations

from time import monotonic
import sqlite3

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QAbstractButton, QHBoxLayout, QAbstractItemView, QFileDialog, QGroupBox, QLabel, QMessageBox, QPushButton,
    QProgressBar, QVBoxLayout, QWidget, QTableWidget, QTableWidgetItem, QLineEdit,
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
            self._a16_storage_settings = settings
            suggested = propose_output(snapshot, settings) if not self._output_root else None
            self.output_path.setText(
                self._output_root or ('Foreslått: ' + str(suggested) if suggested
                                     else 'Ikke valgt for ' + str(snapshot.job_id)))

            self._a12_formats = QPushButton('Klassifiser uidentifiserte…', self)
            self._a12_formats.clicked.connect(lambda: self._open_dwm_formats())
            # Reuse existing MIN/MAX toolbar; no new navigation row.
            outer = self.layout()
            for i in range(outer.count()):
                bar = outer.itemAt(i).layout()
                if bar is not None and bar.indexOf(self.to_groups) >= 0:
                    bar.insertWidget(bar.indexOf(self.to_groups) + 1, self._a12_formats)
                    break
            else:
                outer.insertWidget(0, self._a12_formats)
            self.to_groups.clicked.disconnect()
            self.to_groups.clicked.connect(self._a12_toggle_files)
            self.files.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
            self._a13_button = QPushButton('Supplert formatoversikt', self)
            self._a13_button.clicked.connect(self._a13_toggle)
            for i in range(outer.count()):
                bar = outer.itemAt(i).layout()
                if bar is not None and bar.indexOf(self._a12_formats) >= 0:
                    bar.insertWidget(bar.indexOf(self._a12_formats)+1, self._a13_button)
                    break
            else:
                outer.insertWidget(0, self._a13_button)
            self._a13_panel = QWidget(self.view_stack)
            box = QVBoxLayout(self._a13_panel)
            self._a13_info = QLabel(self._a13_panel)
            self._a13_info.setWordWrap(True)
            box.addWidget(self._a13_info)
            self._a13_search = QLineEdit(self._a13_panel)
            self._a13_search.setPlaceholderText('Søk i supplert oversikt (ID, format, kategori, MIME)')
            self._a13_search.textChanged.connect(self._a13_render)
            box.addWidget(self._a13_search)
            self._a13_table = QTableWidget(0, 7, self._a13_panel)
            self._a13_table.setHorizontalHeaderLabels(('Format-ID', 'Filformat', 'Kategori', 'Original', 'Tilordnet', 'Omklassifisert ut', 'Supplert'))
            self._a13_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            self._a13_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            self._a13_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            self._a13_table.horizontalHeader().setStretchLastSection(True)
            self._a13_table.setColumnWidth(1, 330)
            box.addWidget(self._a13_table)
            self._a13_open = QPushButton('Vis supplerende tilordninger for valgt format…', self._a13_panel)
            self._a13_open.clicked.connect(self._a13_open_group)
            self._a13_table.itemDoubleClicked.connect(lambda *_: self._a13_open_group())
            box.addWidget(self._a13_open)
            self.view_stack.addWidget(self._a13_panel)
            self._a13_rows = []
            self._a12_navigation()

        def _a13_toggle(self):
            if self._worker_running() or not self.meta:
                return
            if self.view_stack.currentWidget() is self._a13_panel:
                self._back_to_groups()
                self._buttons()
                return
            try:
                from app.format_projection_v030_a13 import supplemented_overview
                self._a13_rows = supplemented_overview(self.snapshot, self.meta, part=self._part())
                self._a13_render()
                self._format_mode = 'groups'
                self.view_stack.setCurrentWidget(self._a13_panel)
                self._a12_navigation()
            except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
                QMessageBox.warning(self, 'Supplert formatoversikt', str(exc))

        def _a13_render(self, *_):
            term = self._a13_search.text().casefold()
            self._a13_visible = [r for r in self._a13_rows if term in ' '.join(
                str(r[k]) for k in ('id', 'name', 'category', 'mime')).casefold()]
            self._a13_table.setRowCount(len(self._a13_visible))
            for i, row in enumerate(self._a13_visible):
                for j, k in enumerate(('id', 'name', 'category', 'original', 'incoming', 'outgoing', 'effective')):
                    value = row[k]
                    if k == 'id' and value == '__unidentified__':
                        value = 'Uidentifisert'
                    item = QTableWidgetItem(str(value))
                    self._a13_table.setItem(i, j, item)
            total = sum(r['effective'] for r in self._a13_rows)
            incoming = sum(r['incoming'] for r in self._a13_rows)
            self._a13_info.setText(f'Alle filer i valgt arkivomfang: {total} · Supplerende tilordninger: {incoming}. '
                'Original er Siegfried; supplert er en separat faglig opptelling, ikke formatvalidering. '
                'For ordinær kopiering og formatregler, gå tilbake til original. Supplerende filer kan åpnes og kopieres via valgt format.')

        def _a13_open_group(self):
            index = self._a13_table.currentRow()
            if 0 <= index < len(self._a13_visible):
                row = self._a13_visible[index]
                if row['incoming']:
                    self._open_dwm_formats(initial_group=row['id'])
                else:
                    QMessageBox.information(self, 'Supplert formatoversikt', 'Ingen supplerende tilordninger i denne gruppen.')

        def _a12_toggle_files(self):
            if self._worker_running():
                return
            if self._format_mode == 'files':
                self._back_to_groups()
            else:
                self._drill_to_files()
            self._a12_navigation()

        def _a12_navigation(self):
            if not hasattr(self, '_a12_formats'):
                return
            active = self.level.currentData() == 'dokumentfil'
            files = self._format_mode == 'files'
            self.show_files.hide()
            self.to_groups.setVisible(active)
            self.to_groups.setText('← Vis formatoversikt' if files else 'Vis enkeltfiler →')
            self.to_groups.setToolTip('Bytt mellom formatopptelling og enkeltfiler.')
            self.to_groups.setEnabled(active and bool(self.meta) and not self._worker_running())
            self._a12_formats.setVisible(active)
            self._a12_formats.setEnabled(active and bool(self.meta) and not self._worker_running())
            if hasattr(self, '_a13_panel'):
                projection = self.view_stack.currentWidget() is self._a13_panel and active
                self._a13_button.setVisible(active)
                self._a13_button.setEnabled(active and bool(self.meta) and not self._worker_running())
                self._a13_button.setText('Original formatoversikt' if projection else 'Supplert formatoversikt')
                self._a13_open.setEnabled(not self._worker_running())
                if projection:
                    self.to_groups.setEnabled(False)
                    self.copy_button.setEnabled(False)

        def _buttons(self):
            result = super()._buttons()
            self._a12_navigation()
            return result

        def _show_groups(self):
            result = super()._show_groups()
            self._a12_navigation()
            return result

        def _show_file_page(self):
            result = super()._show_file_page()
            self._a12_navigation()
            return result

        def _shell(self):
            result = super()._shell()
            self._a12_navigation()
            return result

        def _open_dwm_formats(self, *, initial_group=None):
            if self._worker_running() or not self.meta:
                QMessageBox.information(self, 'Filformatregister', 'Åpne ferdig filregister først.')
                return
            from gui_qt.dwm_format_registry_v030_a12 import DwmFormatDialog
            try:
                selected = []
                if self._format_mode == 'files' and self._file_puid == '__unidentified__':
                    selected = [self._rows[i.row()]['rel']
                                for i in self.files.selectionModel().selectedRows()
                                if 0 <= i.row() < len(self._rows)]
                dialog = DwmFormatDialog(self.snapshot, self.meta, self._copy_settings, self,
                                         part=self._part(), selected=selected, initial_group=initial_group)
                dialog.exec()
                if hasattr(self, '_a13_panel') and self.view_stack.currentWidget() is self._a13_panel:
                    from app.format_projection_v030_a13 import supplemented_overview
                    self._a13_rows = supplemented_overview(self.snapshot, self.meta, part=self._part())
                    self._a13_render()
                if dialog.export_group is not None:
                    self._copy_dwm_group(*dialog.export_group)
            except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
                QMessageBox.warning(self, 'Filformatregister', str(exc))

        def _copy_dwm_group(self, format_id, count, part):
            from pathlib import Path
            from gui_qt.noark5_document_workbench_v027_a6 import DocumentWorker
            from app.noark5_format_sort_v027_a8 import copy_structure
            if not self._output_root or not Path(self._output_root).is_dir():
                if not self._choose_output():
                    return
            structure = copy_structure(self.copy_flat.currentData())
            answer = QMessageBox.question(
                self, 'Kopier DWM-gruppe',
                f'Kopiere alle {count} filer i {format_id}?\n\n'
                f'Mål: {self._output_root}\nStruktur: {structure}\n\n'
                'Opprinnelig PUID beholdes som uidentifisert. DWM-klassifisering og SHA-256 '
                'følger kopimanifestet. Source endres ikke.',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
            args = {'meta': self.meta, 'selected_puids': ('__unidentified__',),
                    'destination': self._output_root, 'structure': structure,
                    'part_id': part, 'dwm_format_id': format_id, 'dwm_expected_count': count}
            self._launch(DocumentWorker(self.snapshot, copy_args=args, parent=self), copying=True)

        def _a11_init_copy_progress(self):
            panel = QWidget(self)
            panel.setObjectName('dwm_copy_progress')
            layout = QVBoxLayout(panel)
            layout.setContentsMargins(0, 0, 0, 0)
            self._a11_phase = QLabel(panel)
            self._a11_bar = QProgressBar(panel)
            self._a11_elapsed = QLabel(panel)
            self._a12_count = QLabel(panel)
            self._a12_state = QLabel(panel)
            cards = QHBoxLayout()
            for widget, color in ((self._a12_count, '#334155'), (self._a11_elapsed, '#174575'), (self._a12_state, '#176236')):
                widget.setStyleSheet('QLabel {background-color: ' + color + '; color: white; padding: 12px; border-radius: 8px; font-weight: bold;}')
                cards.addWidget(widget, 1)
            layout.addWidget(self._a11_phase)
            layout.addWidget(self._a11_bar)
            layout.addLayout(cards)
            # Top status, outside the MIN/MAX splitter.
            self.layout().insertWidget(0, panel)
            self._a11_panel = panel
            self._a11_timer = QTimer(self)
            self._a11_timer.setInterval(1000)
            self._a11_timer.timeout.connect(self._a11_update_elapsed)

        def _a11_update_elapsed(self):
            elapsed = int(monotonic() - self._a11_started)
            mins, secs = divmod(elapsed, 60)
            hours, mins = divmod(mins, 60)
            self._a11_elapsed.setText(f'Medgått tid: {hours:02d}:{mins:02d}:{secs:02d}')

        def _launch(self, worker, *, copying):
            if copying:
                if not hasattr(self, '_a11_panel'):
                    self._a11_init_copy_progress()
                self._a11_started = monotonic()
                self._a11_phase.setText('Kontrollerer kilde, filregister og målmappe…')
                self._a11_bar.setRange(0, 0)
                self._a12_count.setText('Filer: –')
                self._a12_state.setStyleSheet('QLabel {background-color: #176236; color: white; padding: 12px; border-radius: 8px; font-weight: bold;}')
                self._a12_state.setText('Forbereder kopiering')
                self._a11_update_elapsed()
                self._a11_panel.show()
                self._a11_timer.start()
            elif hasattr(self, '_a11_panel'):
                self._a11_panel.hide()
            return super()._launch(worker, copying=copying)

        def _progress(self, done, total):
            if getattr(self, '_copy_mode', False) and hasattr(self, '_a11_panel'):
                count = abs(total)
                if count:
                    history = total < 0
                    phase = 'Registrerer kopihistorikk' if history else 'Kopierer og SHA-256-verifiserer'
                    self._a12_count.setText(f'Filer: {done:,} / {count:,}'.replace(',', ' '))
                    self._a12_state.setText(phase)
                    self._a11_phase.setText(f'{phase}: {done:,} av {count:,} filer'.replace(',', ' '))
                    # When all files in a phase are counted, publication/commit
                    # still remains. Do not display final success until signalled.
                    if done >= count:
                        self._a11_phase.setText(
                            f'Lagrer kopihistorikk i Work ({count} filer)…' if history
                            else f'Fullfører kopimanifest / prøver eventuelle feil på nytt…')
                        self._a11_bar.setRange(0, 0)
                    else:
                        self._a11_bar.setRange(0, count)
                        self._a11_bar.setValue(done)
                        self._a11_bar.setFormat('%p%')
            return super()._progress(done, total)

        def _completed(self, value):
            if getattr(self, '_copy_mode', False) and hasattr(self, '_a11_panel'):
                self._a11_timer.stop()
                self._a11_update_elapsed()
                self._a11_bar.setRange(0, 100)
                self._a11_bar.setValue(100)
                self._a11_bar.setFormat('%p%')
                count = value['files_copied']
                failed = value.get('files_failed', 0)
                total = value.get('files_requested', count)
                self._a12_count.setText(f'Kopiert: {count} / {total} · Feil: {failed}')
                if failed:
                    self._a12_state.setStyleSheet('QLabel {background-color: #8a4b08; color: white; padding: 12px; border-radius: 8px; font-weight: bold;}')
                    self._a12_state.setText('Delvis fullført' if count else 'Ingen filer kopiert')
                    self._a11_phase.setText(f'{count} filer verifisert, {failed} feilet etter nytt forsøk.')
                    self._a11_bar.setFormat('Delvis fullført' if count else 'Feilet')
                    self._a11_bar.setValue(int(100 * count / total) if total else 0)
                elif value.get('history_state') == 'recorded':
                    self._a12_state.setText('Fullført')
                    self._a11_phase.setText(f'Fullført: {count} filer kopiert, verifisert og registrert.')
                else:
                    self._a12_state.setText('Historikk mangler')
                    self._a11_phase.setText(f'{count} filer kopiert og verifisert – historikk ikke registrert.')
                    self._a11_bar.setFormat('Kopiert – historikk mangler')
            return super()._completed(value)

        def _failed(self, message):
            if getattr(self, '_copy_mode', False) and hasattr(self, '_a11_panel'):
                self._a11_timer.stop()
                self._a11_update_elapsed()
                self._a11_bar.setRange(0, 100)
                self._a11_bar.setValue(0)
                self._a11_bar.setFormat('Avbrutt / feilet')
                self._a11_phase.setText('Kopiering ikke fullført.')
                self._a12_state.setStyleSheet('QLabel {background-color: #923939; color: white; padding: 12px; border-radius: 8px; font-weight: bold;}')
                self._a12_state.setText('Ikke fullført')
            return super()._failed(message)

        def _finished(self):
            if getattr(self, '_copy_mode', False) and hasattr(self, '_a11_panel'):
                self._a11_timer.stop()
            result = super()._finished()
            self._a12_navigation()
            return result

        def _choose_output(self):
            from pathlib import Path
            previous = self._output_root
            suggested = propose_output(self.snapshot, self._a16_storage_settings) if not previous or not Path(previous).is_dir() else None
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
                        selected = str(prepare_proposed_output(self.snapshot, suggested, self._a16_storage_settings))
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
