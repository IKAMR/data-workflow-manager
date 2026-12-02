"""A26: read-only multi-job aftercare status in the existing Basic/Advanced UI.

The dialog reads the shared Work-backed API; no independent runner, timer or
filesystem scanner is created. Refresh is explicit while this dialog is open.
"""
from __future__ import annotations

from app.aftercare_overview_v027_a26 import aftercare_rows, overview_summary


def open_aftercare_overview(window):
    # Lazy Qt import retains the old lightweight/headless startup contract.
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (
        QApplication, QDialog, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton,
        QTableWidget, QTableWidgetItem, QVBoxLayout,
    )

    class Dialog(QDialog):
        def __init__(self):
            super().__init__(window)
            self.setWindowTitle('Etterkontroll – status for alle uttrekk')
            self.resize(1050, 570)
            self._rows = ()
            layout = QVBoxLayout(self)
            note = QLabel('Status fra den lagrede Work-jobben, ikke hovedjobbens 100 %. '
                          'Ingen filer endres og ingen deljobber startes.', self)
            note.setWordWrap(True)
            layout.addWidget(note)
            self.summary = QLabel('', self)
            self.summary.setObjectName('a26AftercareSummary')
            layout.addWidget(self.summary)
            self.table = QTableWidget(self)
            self.table.setObjectName('a26AftercareJobs')
            self.table.setColumnCount(5)
            self.table.setHorizontalHeaderLabels((
                'Uttrekk', 'Hovedjobb', 'Teknisk tillegg', 'Etterbehandling', 'Gjenstående',
            ))
            self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
            self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
            self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            self.table.setAlternatingRowColors(True)
            self.table.verticalHeader().hide()
            self.table.setColumnWidth(0, 260)
            self.table.setColumnWidth(1, 130)
            self.table.setColumnWidth(2, 190)
            self.table.setColumnWidth(3, 315)
            self.table.horizontalHeader().setStretchLastSection(True)
            self.table.itemSelectionChanged.connect(self._details)
            layout.addWidget(self.table, 2)
            self.detail = QPlainTextEdit(self)
            self.detail.setObjectName('a26AftercareDetails')
            self.detail.setReadOnly(True)
            self.detail.setMinimumHeight(150)
            layout.addWidget(self.detail, 1)
            actions = QHBoxLayout()
            refresh = QPushButton('Oppdater visning', self)
            refresh.clicked.connect(self._reload)
            actions.addWidget(refresh)
            copy = QPushButton('Kopier status', self)
            copy.clicked.connect(self._copy)
            actions.addWidget(copy)
            actions.addStretch(1)
            close = QPushButton('Lukk', self)
            close.clicked.connect(self.accept)
            actions.addWidget(close)
            layout.addLayout(actions)
            self._reload()

        def _reload(self):
            previous = (self._rows[self.table.currentRow()].job_id
                        if 0 <= self.table.currentRow() < len(self._rows) else None)
            self._rows = aftercare_rows(window.api)
            self.summary.setText(overview_summary(self._rows))
            self.table.blockSignals(True)
            try:
                self.table.setRowCount(len(self._rows))
                for index, row in enumerate(self._rows):
                    values = (row.title, f'{row.main_status} · {row.main_progress}',
                              row.technical, row.label, row.work_pending)
                    for col, value in enumerate(values):
                        item = QTableWidgetItem(value)
                        item.setToolTip(value)
                        item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                        self.table.setItem(index, col, item)
                selected = next((i for i, row in enumerate(self._rows)
                                 if row.job_id == previous), 0)
                if self._rows:
                    self.table.setCurrentCell(selected, 0)
                    self.table.selectRow(selected)
            finally:
                self.table.blockSignals(False)
            self._details()

        def _details(self):
            index = self.table.currentRow()
            self.detail.setPlainText(self._rows[index].details
                                     if 0 <= index < len(self._rows) else '')

        def _copy(self):
            text = overview_summary(self._rows) + '\n\n' + '\n\n'.join(
                row.details for row in self._rows)
            QApplication.clipboard().setText(text)

    Dialog().exec()


def install_aftercare_overview(window, simple_menu=None):
    """Install in the existing menus once, without inserting extra tall rows."""
    if getattr(window, '_a26_aftercare_installed', False):
        return
    window._a26_aftercare_installed = True
    title = 'Status for etterkontroller (alle uttrekk)…'
    if simple_menu is not None and callable(getattr(simple_menu, 'addAction', None)):
        action = simple_menu.addAction(title)
        action.triggered.connect(lambda: open_aftercare_overview(window))
        window._a26_basic_aftercare_action = action
    menu_bar = getattr(window, 'menuBar', None)
    if not callable(menu_bar):
        return
    for top in menu_bar().actions():
        menu_accessor = getattr(top, 'menu', None)
        menu = menu_accessor() if callable(menu_accessor) else None
        if (menu is not None and callable(getattr(menu, 'addAction', None))
                and callable(getattr(menu, 'title', None))
                and menu.title().replace('&', '').strip() == 'Kjør'):
            action = menu.addAction(title)
            action.triggered.connect(lambda: open_aftercare_overview(window))
            window._a26_advanced_aftercare_action = action
            break
