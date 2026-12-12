"""Compact Work suggestions, explicitly refreshed without filesystem watchers."""
from __future__ import annotations
from queue import Empty, Queue
from threading import Thread
from pathlib import Path

from app.work_registration_v030_a26 import propose, create_candidate


def install(window):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
        QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
        QMessageBox)

    class Panel(QWidget):
        def __init__(self):
            super().__init__(window._a2_step_groups['work'])
            self.key = None
            self.pending = None
            self.rows = ()
            self.queue = Queue()
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            self.message = QLabel('Profilbaserte Work-forslag. Ingen mapper opprettes ved undersøkelse.')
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
            self.detail.setWordWrap(True)
            layout.addWidget(self.detail)
            row = QHBoxLayout()
            update = QPushButton('Undersøk Work på nytt')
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

        def current(self):
            return (window.basic_source_path.text().strip(),
                    str(window.api.settings.get('storage_layout_profile', '')),
                    bool(window.api.settings.get('storage_layout_profile_selected', False)),
                    str(window.api.settings.get('app_work_subfolder', 'dwm')))

        def refresh(self, force=False):
            key = self.current()
            if key == self.key and not force:
                return
            self.key = key
            self.rows = ()
            self.table.setRowCount(0)
            self.choose.setEnabled(False)
            self.detail.clear()
            if not key[0]:
                self.message.setText('Velg Source først.')
                return
            if self.pending is not None:
                self.message.setText('Venter på forrige mappeundersøkelse.')
                return
            settings = dict(window.api.settings)
            queue = self.queue
            self.pending = key
            self.message.setText('Undersøker profil og eksisterende Work-mapper…')
            # Only bounded reads. No widget or API mutation in worker thread.
            def read():
                try:
                    result = propose(key[0], settings)
                except Exception as exc:
                    result = ('Work', (), str(exc))
                queue.put((key, result))
            Thread(target=read, daemon=True).start()
            self.timer.start()

        def poll(self):
            try:
                key, (profile, rows, detail) = self.queue.get_nowait()
            except Empty:
                return
            self.timer.stop()
            self.pending = None
            if key != self.current():
                self.refresh(force=True)
                return
            self.rows = rows
            self.message.setText(profile + ' · ' + detail)
            self.table.setRowCount(len(rows))
            for i, item in enumerate(rows):
                for j, val in enumerate((item.path.name, item.status, item.action)):
                    cell = QTableWidgetItem(val)
                    cell.setToolTip(str(item.path) + '\n' + item.status)
                    self.table.setItem(i, j, cell)
            if rows:
                self.table.selectRow(next((i for i,r in enumerate(rows)
                    if r.action in ('Velg','Bekreft gjenbruk')), len(rows)-1))

        def selection(self):
            i = self.table.currentRow()
            item = self.rows[i] if 0 <= i < len(self.rows) else None
            self.detail.setText(str(item.path)+' · '+item.action if item else '')
            self.choose.setEnabled(bool(item and item.action not in ('Velg annen Work','Undersøk manuelt')))

        def accept(self):
            i = self.table.currentRow()
            if (not 0 <= i < len(self.rows) or self.current() != self.key
                    or window.api.running or window._worker is not None):
                return
            item = self.rows[i]
            if item.action in ('Velg annen Work','Undersøk manuelt'):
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
    window.basic_source_path.textChanged.connect(lambda *_: panel.refresh()
        if getattr(window, '_a2_current_step', '') == 'work' else None)
