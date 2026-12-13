"""Compact Work suggestions, explicitly refreshed without filesystem watchers."""
from __future__ import annotations
from queue import Empty, Queue
from threading import Thread
from pathlib import Path

from app.work_registration_v030_a26 import propose, create_candidate, work_settings, selected_work_row


def panel_settings(window):
    panel = getattr(window, '_a26_work_panel', None)
    return panel.settings() if panel is not None else window.api.settings


def install(window):
    from app.storage_layouts import storage_layout_labels
    from app.storage_profiles_v0110_a2 import resolve_storage_profile
    from PySide6.QtCore import QTimer, Qt
    from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
        QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
        QMessageBox, QComboBox)

    class Panel(QWidget):
        def __init__(self):
            super().__init__(window._a2_step_groups['work'])
            self.key = None
            self.pending = None
            self.revision = 0
            self.rows = ()
            self.queue = Queue()
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            self.profile = QComboBox(self)
            self.profile.setAccessibleName('Mappestrukturprofil for valgt Source')
            self.labels = storage_layout_labels()
            self.profile.addItem('', None)
            for code, label in self.labels.items():
                self.profile.addItem(label, code)
            self.profile.setToolTip('Gjelder valgt Source. Endre standardprofilen i Setup.')
            self.sync_default()
            line = QHBoxLayout()
            line.addWidget(QLabel('Mappestrukturprofil for valgt Source:'))
            line.addWidget(self.profile, 1)
            layout.addLayout(line)
            self.message = QLabel('Velg Source i steg 1. Søket oppretter ingen mapper.')
            self.message.setTextFormat(Qt.TextFormat.PlainText)
            self.message.setWordWrap(True)
            layout.addWidget(self.message)
            self.table = QTableWidget(0, 3, self)
            self.table.setHorizontalHeaderLabels(['Mappe', 'Status', 'Handling'])
            self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            self.table.setMinimumHeight(85)
            self.table.setMaximumHeight(145)
            self.table.verticalHeader().hide()
            self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
            self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
            self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
            layout.addWidget(self.table)
            self.detail = QLabel('')
            self.detail.setTextFormat(Qt.TextFormat.PlainText)
            self.detail.setWordWrap(True)
            layout.addWidget(self.detail)
            row = QHBoxLayout()
            update = QPushButton('Finn Work-forslag')
            update.clicked.connect(lambda: self.refresh(force=True))
            self.choose = QPushButton('Bruk valgte forslag')
            self.choose.clicked.connect(self.accept)
            self.choose.setEnabled(False)
            row.addWidget(update)
            row.addWidget(self.choose)
            layout.addLayout(row)
            self.table.itemSelectionChanged.connect(self.selection)
            self.timer = QTimer(self)
            self.timer.setInterval(250)
            self.timer.timeout.connect(self.poll)

            self.profile.currentIndexChanged.connect(self.profile_changed)

        def profile_changed(self, index):
            if not window.basic_work_path.text().strip():
                window.basic_work_hint.setText('Bruk et forslag eller velg Work manuelt.')
            self.refresh(force=True)

        def sync_default(self):
            default = resolve_storage_profile(window.api.settings)
            title = 'Setup: ' + self.labels[default]
            if self.profile.itemText(0) != title:
                self.profile.setItemText(0, title)

        def settings(self):
            return work_settings(window.api.settings, self.profile.currentData())

        def source_changed(self):
            blocked = self.profile.blockSignals(True)
            try:
                self.profile.setCurrentIndex(0)
            finally:
                self.profile.blockSignals(blocked)
            self.key = None
            if getattr(window, '_a2_current_step', '') == 'work':
                self.refresh()

        def current(self):
            settings = self.settings()
            return (window.basic_source_path.text().strip(),
                    settings.get('storage_layout_profile'),
                    settings.get('storage_layout_profile_selected'),
                    settings.get('app_work_subfolder', 'dwm'))

        def refresh(self, force=False):
            self.sync_default()
            key = self.current()
            if key == self.key and not force:
                return
            self.key = key
            self.revision += 1
            self.rows = ()
            self.table.setRowCount(0)
            self.table.hide()
            self.choose.setEnabled(False)
            self.detail.clear()
            if not key[0]:
                self.message.setText('Velg Source i steg 1 før du søker etter Work.')
                return
            if self.pending is not None:
                self.message.setText('Venter på forrige mappeundersøkelse.')
                return
            settings = self.settings()
            queue = self.queue
            self.pending = key
            revision = self.revision
            self.message.setText('Undersøker profil og eksisterende Work-mapper…')
            # Only bounded reads. No widget or API mutation in worker thread.
            def read():
                try:
                    result = propose(key[0], settings)
                except Exception as exc:
                    result = ('Work', (), 'Søket feilet. Kontroller Setup eller velg Work manuelt. ' + str(exc))
                queue.put((revision, key, result))
            Thread(target=read, daemon=True).start()
            self.timer.start()

        def poll(self):
            try:
                revision, key, (profile, rows, detail) = self.queue.get_nowait()
            except Empty:
                return
            self.timer.stop()
            self.pending = None
            if revision != self.revision or key != self.key or key != self.current():
                self.refresh(force=True)
                return
            selected = None
            try:
                _, targets = window.api.planning_targets()
                rows, selected = selected_work_row(rows, key[0],
                    window.basic_work_path.text().strip(), targets,
                    getattr(window, '_active_id', None), getattr(window, '_a3_work_approval', None))
            except (AttributeError, OSError, ValueError, RuntimeError):
                pass
            self.rows = rows
            self.message.setText(('Work: ' if rows else 'Ingen Work-forslag. ') + detail)
            self.table.setVisible(bool(rows))
            self.table.setRowCount(len(rows))
            for i, item in enumerate(rows):
                for j, val in enumerate((item.path.name, item.status, item.action)):
                    cell = QTableWidgetItem(val)
                    cell.setToolTip(str(item.path) + '\n' + item.status)
                    self.table.setItem(i, j, cell)
            if rows:
                self.table.selectRow(selected if selected is not None else next((i for i,r in enumerate(rows)
                    if r.action in ('Velg','Bekreft gjenbruk')), len(rows)-1))

        def selection(self):
            i = self.table.currentRow()
            item = self.rows[i] if 0 <= i < len(self.rows) else None
            self.detail.setText(str(item.path)+' · '+item.action if item else '')
            self.choose.setEnabled(bool(item and item.action not in ('Velg annen Work','Undersøk manuelt','Allerede valgt')))

        def accept(self):
            from .index_windows_v030_a17 import blocked
            if blocked(window) or getattr(window, '_a59_start_pending', False):
                return
            i = self.table.currentRow()
            if (not 0 <= i < len(self.rows) or self.current() != self.key
                    or window.api.running or window._worker is not None):
                return
            item = self.rows[i]
            if item.action in ('Velg annen Work','Undersøk manuelt','Allerede valgt'):
                return
            try:
                if item.action == 'Opprett og velg':
                    create_candidate(item.path, self.key[0])
                window._a3_accept_work(Path(item.path))
            except (OSError, ValueError) as exc:
                QMessageBox.warning(window, 'Work', str(exc))
            self.refresh(force=True)

    panel = Panel()
    window._a2_step_groups['work'].layout().addWidget(panel)
    window._a26_work_panel = panel
    window.basic_source_path.textChanged.connect(panel.source_changed)
