"""Independent DWM-format grouping of the original unidentified population."""
from __future__ import annotations

import getpass
import json
import sqlite3

from PySide6.QtCore import QThread, Signal, QItemSelectionModel, Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
    QFileDialog, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMessageBox, QProgressBar,
    QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from app.dwm_format_registry_v030_a12 import (
    EXAMPLE, classify, latest_definitions, view_unknown, group_key,
)

from app.file_format_catalog_v030_a12 import common_definitions, local_definitions, save_local, proposal
from settings import load_config
from pathlib import Path


class FormatDefinitionDialog(QDialog):
    def __init__(self, parent, current=None):
        super().__init__(parent)
        self.setWindowTitle('DWM-formatdefinisjon – ny versjon')
        self.resize(760, 340)
        current = current or {**EXAMPLE, "id": "Tildeles automatisk"}
        outer = QVBoxLayout(self)
        outer.addWidget(QLabel(
            'PRONOM-referansen er kun en faglig sammenligning, ikke en identifikasjon. '
            'Innholdsmarkørene må alle treffes i de første 64 KiB. Uten markører: kun manuell.', self))
        form = QFormLayout()
        outer.addLayout(form)
        self.fields = {}
        for key, label in (
            ('id', 'Format-ID'), ('name', 'Formatnavn'), ('category', 'Kategori'),
            ('mime', 'MIME-type'), ('reference_puid', 'Nærmeste PUID (valgfri)'),
            ('extensions', 'Filendelser (kommaseparert, valgfri)'),
            ('markers', 'Innholdsmarkører (skill med |)'),
            ('standard_text_ref', 'DAKM standardtekstreferanse (valgfri)'),
        ):
            value = current.get(key, '')
            if isinstance(value, list):
                value = ('|' if key == 'markers' else ',').join(value)
            field = QLineEdit(str(value), self)
            self.fields[key] = field
            form.addRow(label, field)
        self.fields['id'].setReadOnly(True)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                                   QDialogButtonBox.StandardButton.Cancel, parent=self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        outer.addWidget(buttons)

    def value(self):
        result = {key: field.text().strip() for key, field in self.fields.items()}
        for key, sep in (('extensions', ','), ('markers', '|')):
            result[key] = [x.strip() for x in result[key].split(sep) if x.strip()]
        return result


class ClassificationWorker(QThread):
    progress = Signal(int, int)
    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, snapshot, meta, args, parent):
        super().__init__(parent)
        self.snapshot, self.meta, self.args = snapshot, meta, args

    def run(self):
        try:
            from app.format_projection_v030_a13 import promote
            action = promote if self.args.pop("promote", False) else classify
            value = action(self.snapshot, self.meta, **self.args,
                             progress=self.progress.emit, cancelled=self.isInterruptionRequested)
            self.completed.emit(value)
        except Exception as exc:
            self.failed.emit(str(exc))


class DwmFormatDialog(QDialog):
    PAGE = 200

    def __init__(self, snapshot, meta, settings, parent=None, *, part='', selected=(), initial_group=None):
        super().__init__(parent)
        self.snapshot, self.meta, self.settings, self.part = snapshot, meta, settings, part
        self.catalog_warning = ''
        self.config = load_config()
        try:
            self.common = common_definitions(self.config)
        except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
            self.common = []
            self.catalog_warning = 'Felles DAKM-register utilgjengelig: ' + str(exc)
        if not self.common and not self.catalog_warning:
            self.catalog_warning = 'Ingen felles fil/-definisjoner i valgt DAKM-pakke. Lokale tmp/-definisjoner kan brukes.'
        self.registry = self.common + local_definitions()
        from app.format_projection_v030_a13 import official_catalog
        try:
            self.official = official_catalog(snapshot, meta, self.config)
        except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
            self.official = official_catalog(snapshot, meta, {})
            self.catalog_warning += '\nDAKM PRONOM: ' + str(exc)
        self.initial_selected = set(selected)
        self.worker = None
        self.offset = 0
        self.rows = []
        self.export_group = None
        self.group_total = 0
        self.setWindowTitle('Filformatregister – ' + str(snapshot.job_id))
        self.resize(1250, 760)
        outer = QVBoxLayout(self)
        heading = QLabel('Opprinnelig Siegfried-status: Uidentifisert. Lokal/felles klassifisering lagres separat i Work. '
                         'Omfang: ' + (part or 'Hele uttrekket'), self)
        heading.setWordWrap(True)
        outer.addWidget(heading)
        if self.catalog_warning:
            warning = QLabel(self.catalog_warning, self); warning.setWordWrap(True); outer.addWidget(warning)
        line = QHBoxLayout()
        self.formats = QComboBox(self)
        self.formats.setEditable(True)
        self.formats.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        line.addWidget(self.formats, 1)
        self.new = QPushButton('Ny formatdefinisjon…', self)
        self.new.clicked.connect(lambda: self._edit(False))
        line.addWidget(self.new)
        self.edit = QPushButton('Ny versjon av valgt format…', self)
        self.edit.clicked.connect(lambda: self._edit(True))
        line.addWidget(self.edit)
        self.proposal = QPushButton('Eksporter forslag til master…', self)
        self.proposal.clicked.connect(self._proposal)
        line.addWidget(self.proposal)
        self.rule = QPushButton('Kjør regler på uklassifiserte…', self)
        self.rule.clicked.connect(self._run_rules)
        line.addWidget(self.rule)
        self.promote = QPushButton('Bruk mastergodkjenninger…', self)
        self.promote.clicked.connect(self._promote)
        line.addWidget(self.promote)
        outer.addLayout(line)
        self.info = QLabel(self)
        self.info.setWordWrap(True)
        self.info.setTextFormat(Qt.TextFormat.PlainText)
        outer.addWidget(self.info)
        self.formats.currentIndexChanged.connect(self._describe)
        self.formats.editTextChanged.connect(self._describe)
        self.standard_text = QPushButton('Vis tilknyttet standardtekst…', self)
        self.standard_text.clicked.connect(self._show_standard_text)
        outer.addWidget(self.standard_text)
        line = QHBoxLayout()
        line.addWidget(QLabel('Vis formatgruppe:', self))
        self.groups = QComboBox(self)
        line.addWidget(self.groups, 1)
        self.groups.currentIndexChanged.connect(self._filter)
        self.summary = QLabel(self)
        line.addWidget(self.summary)
        outer.addLayout(line)
        self.table = QTableWidget(0, 6, self)
        self.table.setHorizontalHeaderLabels(('Filsti i Source', 'Format-ID', 'Format', 'Versjon',
                                               'PUID-referanse', 'Metode'))
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setColumnWidth(0, 520)
        self.table.setColumnWidth(2, 230)
        self.table.horizontalHeader().setStretchLastSection(True)
        outer.addWidget(self.table, 1)
        nav = QHBoxLayout()
        self.prev = QPushButton('← Forrige', self)
        self.prev.clicked.connect(lambda: self._page(-1))
        self.next = QPushButton('Neste →', self)
        from .action_priority_v031_a20 import navigation as emphasize_navigation
        emphasize_navigation(self.prev,self.next)
        self.next.clicked.connect(lambda: self._page(1))
        self.all = QPushButton('Merk alle på siden', self)
        self.all.clicked.connect(self.table.selectAll)
        self.manual = QPushButton('Klassifiser merkede filer…', self)
        self.manual.clicked.connect(lambda: self._manual())
        self.from_view = QPushButton(f'Klassifiser {len(self.initial_selected)} fra filvisning…', self)
        self.from_view.clicked.connect(lambda: self._manual(from_view=True))
        self.from_view.setVisible(bool(self.initial_selected))
        self.all_unknown = QPushButton('Klassifiser alle opprinnelig uidentifiserte…', self)
        self.all_unknown.clicked.connect(lambda: self._manual(all_unknown=True))
        self.copy = QPushButton('Kopier hele valgt formatgruppe…', self)
        self.copy.clicked.connect(self._export)
        for widget in (self.prev, self.next, self.all, self.manual, self.from_view, self.all_unknown, self.copy):
            nav.addWidget(widget)
        outer.addLayout(nav)
        self.status = QLabel(self)
        outer.addWidget(self.status)
        self.bar = QProgressBar(self)
        self.bar.hide()
        outer.addWidget(self.bar)
        line = QHBoxLayout()
        self.stop = QPushButton('Avbryt klassifisering', self)
        self.stop.setEnabled(False)
        self.stop.clicked.connect(self._cancel)
        line.addWidget(self.stop)
        line.addStretch(1)
        self.close_button = QPushButton('Lukk', self)
        self.close_button.clicked.connect(self.reject)
        line.addWidget(self.close_button)
        outer.addLayout(line)
        self._load_formats()
        self._refresh()
        if initial_group is not None:
            position = self.groups.findData(initial_group)
            if position >= 0:
                self.groups.setCurrentIndex(position)
        if self.initial_selected:
            self.table.clearSelection()
            for i, row in enumerate(self.rows):
                if row['rel'] in self.initial_selected:
                    self.table.selectionModel().select(self.table.model().index(i, 0),
                        QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows)

    def _load_formats(self):
        previous = self.formats.currentData()
        self.formats.clear()
        for rule in latest_definitions(self.registry):
            self.formats.addItem(rule['id'] + ' · ' + rule['name'] + ' · v' + str(rule['version']), rule['id'])
        for ident, item in sorted(self.official.items()):
            self.formats.addItem(ident + ' · ' + item['name'] + ' (manuell PRONOM)', ident)
        self.formats.setCurrentIndex(max(0, self.formats.findData(previous)))
        self._describe()

    def _definition(self):
        if self.formats.currentIndex() < 0 or self.formats.currentText() != self.formats.itemText(self.formats.currentIndex()):
            return None
        return next((v for v in latest_definitions(self.registry)
                     if v['id'] == self.formats.currentData()), self.official.get(self.formats.currentData()))

    def _describe(self, *_):
        value = self._definition()
        local = bool(value and value['id'].startswith('tmp/'))
        self.edit.setEnabled(local)
        self.proposal.setEnabled(local)
        self.standard_text.setEnabled(bool(value and value['standard_text_ref']))
        if value:
            self.info.setText(('Manuell PRONOM – ikke maskinevidens | ' if value['id'] in self.official else '') + 'MIME: ' + (value['mime'] or '–') + ' | PRONOM-referanse: '
                              + (value['reference_puid'] or '–') + ' | Regel: '
                              + (' + '.join(value['markers']) or 'Kun manuell')
                              + ' | Standardtekst: ' + (value['standard_text_ref'] or '–'))
        else:
            self.info.setText('Ingen formater valgt. Opprett lokal tmp-definisjon.')

    def _show_standard_text(self):
        value = self._definition()
        if not value or not value['standard_text_ref']:
            return
        try:
            from app.knowledge_v027_a27 import lookup, LookupTarget, suggestion
            result = lookup(LookupTarget(value['standard_text_ref']), self.config)
            texts = [suggestion(result, i).text for i in range(len(result['entries']))]
            message = QMessageBox(self)
            message.setWindowTitle('DAKM – standardtekst (faglig støtte)')
            message.setTextFormat(Qt.TextFormat.PlainText)
            message.setText('\n\n'.join(texts) if texts else 'Ingen godkjent standardtekst knyttet til referansen.')
            message.exec()
        except (OSError, ValueError, KeyError, TypeError) as exc:
            QMessageBox.warning(self, 'DAKM', str(exc))

    def _edit(self, existing):
        current = self._definition() if existing else None
        dialog = FormatDefinitionDialog(self, current)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            value = save_local(dialog.value(), existing=existing)
            self.registry = self.common + local_definitions()
            self._load_formats()
            self.formats.setCurrentIndex(self.formats.findData(value['id']))
        except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
            QMessageBox.warning(self, 'Filformatregister', str(exc))

    def _proposal(self):
        value = self._definition()
        if not value:
            return
        try:
            data = proposal(value)
            filename, _ = QFileDialog.getSaveFileName(self, 'Eksporter forslag til master',
                value['id'].replace('/', '_') + '.json', 'JSON (*.json)')
            if filename:
                Path(filename).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, 'Eksport', str(exc))

    def _filter(self, *_):
        self.offset = 0
        self._safe_refresh()

    def _page(self, direction):
        self.offset = max(0, self.offset + direction * self.PAGE)
        self._safe_refresh()

    def _safe_refresh(self):
        self._describe()
        try:
            self._refresh()
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
            self.status.setText(str(exc))
            self.copy.setEnabled(False)
            self.manual.setEnabled(False)
            self.all_unknown.setEnabled(False)
            self.from_view.setEnabled(False)

    def _refresh(self):
        key = self.groups.currentData()
        key = '*' if key is None else key
        data = view_unknown(self.snapshot, self.meta, part=self.part,
                            group=key, offset=self.offset, limit=self.PAGE)
        self.groups.blockSignals(True)
        try:
            self.groups.clear()
            self.groups.addItem('Alle opprinnelig uidentifiserte (' + str(sum(data['groups'].values())) + ')', '*')
            self.groups.addItem('Ikke DWM-klassifisert (' + str(data['groups'].get('', 0)) + ')', '')
            names = {group_key({'format_id': x['id'], 'registry_uid': x['registry_uid']}): x['name'] for x in latest_definitions(self.registry)}
            names.update({k: v['name'] for k,v in self.official.items()})
            for ident, count in sorted(data['groups'].items()):
                if ident:
                    display = ident.split('@')[0] + (' [' + ident.split('@')[1][:8] + ']' if '@' in ident else '')
                    self.groups.addItem(display + ' – ' + names.get(ident, '') + f' ({count})', ident)
            position = self.groups.findData(key)
            self.groups.setCurrentIndex(max(0, position))
        finally:
            self.groups.blockSignals(False)
        if self.groups.currentData() != key:
            self.offset = 0
            return self._refresh()
        self.rows = data['rows']
        self.table.setRowCount(len(self.rows))
        for index, row in enumerate(self.rows):
            for col, value in enumerate((row['rel'], row.get('format_id', '–'),
                    row.get('name', '–'), row.get('version', '–'),
                    row.get('reference_puid', '–'), {'manual': 'Manuell', 'rule': 'Regel', 'manual_pronom': 'Manuell PRONOM', 'master_approved': 'Mastergodkjent'}.get(row.get('method'), '–'))):
                item = QTableWidgetItem(str(value))
                if row.get('note'):
                    item.setToolTip(row['note'] + '\n' + row['actor'] + ' | ' + row['recorded_utc']
                                    + '\nSHA-256: ' + row['source_sha'] + '\nRegister: ' + row.get('registry_uid', '–')
                                    + '\nKatalogrevisjon: ' + row.get('catalog_revision', '')
                                    + '\nMasteropphav: ' + str(row.get('master_origin') or '–'))
                self.table.setItem(index, col, item)
        self.group_total = data['total']
        self.unknown_total = sum(data['groups'].values())
        self.all_unknown.setEnabled(bool(self.unknown_total))
        self.copy.setEnabled(key.startswith(('tmp/', 'fil/', 'fmt/', 'x-fmt/')) and self.group_total > 0)
        self.summary.setText(f'{data["total"]} filer i valgt gruppe · {sum(n for k,n in data["groups"].items() if k)} klassifisert av {sum(data["groups"].values())} opprinnelig uidentifiserte')
        self.prev.setEnabled(self.offset > 0)
        self.next.setEnabled(self.offset + len(self.rows) < data['total'])
        self.manual.setEnabled(bool(self.rows))

    def _export(self):
        key = self.groups.currentData()
        if self.worker is None and key and key.startswith(('tmp/', 'fil/', 'fmt/', 'x-fmt/')) and self.group_total:
            self.export_group = (key, self.group_total, self.part)
            self.accept()

    def _manual(self, *, all_unknown=False, from_view=False):
        selected = '*' if all_unknown else list(self.initial_selected) if from_view else [self.rows[i.row()]['rel'] for i in self.table.selectionModel().selectedRows()]
        value = self._definition()
        if not selected or not value:
            QMessageBox.information(self, 'Klassifisering', 'Velg format og minst én fil.')
            return
        note, ok = QInputDialog.getMultiLineText(self, 'Manuell klassifisering',
                                               f'{self.unknown_total if all_unknown else len(selected)} filer → {value["id"]}. '
                                               'Tidligere klassifisering beholdes i historikken. Begrunnelse:')
        if ok and note.strip():
            self._launch(selected=selected, format_id=value['id'], note=note.strip())

    def _promote(self):
        answer = QMessageBox.question(self, 'Mastergodkjenninger',
            'Bruk publiserte, eksakte masterkoblinger for lokale formater i valgt omfang? '
            'Tidligere tilordninger og original PUID beholdes.',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes:
            self._launch(promote=True)

    def _run_rules(self):
        answer = QMessageBox.question(self, 'DWM-regler',
            'Kjør nyeste versjon av alle lokale regler på alle ikke DWM-klassifiserte '
            'filer i omfanget? Eksisterende klassifiseringer beholdes. '
            'Flere treff krever manuell vurdering.',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes:
            self._launch()

    def _launch(self, **args):
        if self.worker is not None:
            return
        self.bar.setRange(0, 0)
        self.bar.show()
        self.status.setText('Kontrollerer opprinnelig filregister…')
        for widget in (self.formats, self.new, self.edit, self.rule, self.groups,
                       self.promote, self.table, self.prev, self.next, self.all, self.manual, self.from_view, self.all_unknown, self.copy, self.proposal, self.standard_text, self.close_button):
            widget.setEnabled(False)
        self.stop.setEnabled(True)
        self.worker = ClassificationWorker(self.snapshot, self.meta,
            {**args, 'registry': self.registry, 'config': self.config, 'actor': getpass.getuser(), 'part': self.part}, self)
        self.worker.progress.connect(self._progress)
        self.worker.completed.connect(self._completed)
        self.worker.failed.connect(self._failed)
        self.worker.finished.connect(self._finished)
        self.worker.start()

    def _progress(self, done, total):
        self.bar.setRange(0, max(total, 1))
        self.bar.setValue(done)
        self.status.setText(f'Undersøkt {done} av {total} filer')

    def _completed(self, value):
        self.status.setText('Lagret: {assigned} · Uten treff: {unmatched} · Flere treff: {conflict} '
                            '· Beholdt: {already}'.format(**value))
        self.offset = 0

    def _failed(self, message):
        self.status.setText('Ikke lagret: ' + message)
        QMessageBox.warning(self, 'Klassifisering', message)

    def _finished(self):
        self.worker.deleteLater()
        self.worker = None
        self.bar.hide()
        self.stop.setEnabled(False)
        for widget in (self.formats, self.new, self.edit, self.rule, self.groups,
                       self.promote, self.table, self.all, self.from_view, self.close_button):
            widget.setEnabled(True)
        self._describe()
        try:
            self._refresh()
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
            self.status.setText(str(exc))

    def _cancel(self):
        if self.worker:
            self.worker.requestInterruption()
            self.status.setText('Avbryter – ingen delvis klassifisering lagres…')
            self.stop.setEnabled(False)

    def reject(self):
        if self.worker:
            self._cancel()
            return
        super().reject()

    def closeEvent(self, event):
        if self.worker:
            self._cancel()
            event.ignore()
            return
        super().closeEvent(event)
