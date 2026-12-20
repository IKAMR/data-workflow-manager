"""Independent context-log window, without modal resource/index reservation."""
from __future__ import annotations

from datetime import datetime
from dataclasses import asdict
import json
from pathlib import Path
import sys

from app.context_log_v030_a18 import (ContextJournal, collect, filter_entries,
    export_summary, job_uid, preview, protected_roots, safe_path, summary_rows)


def log_pane_sizes(height, rows, row_height, header_height):
    """Fit a short event list; reserve most space for the selected details."""
    height = max(0, int(height))
    if not height:
        return [0, 0]
    needed = max(90, int(header_height) + max(1, int(rows)) * max(1, int(row_height)) + 12)
    top = min(needed, max(1, int(height * .45)))
    return [top, max(0, height - top)]


def open_context_log(window, api, *, initial_job='', run_id='', operation_id='', local_only=False):
    from PySide6.QtCore import Qt, QUrl, QSettings
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import (QApplication, QAbstractItemView, QComboBox, QDialog,
        QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
        QPushButton, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout)
    from .window_layout_v030_a17 import fit_window, fit_table

    # The application log is not a Work/history query. It must remain
    # accessible even when the active joblist or a mapped drive is unavailable.
    workspace = None if local_only else api.workspace()
    captured_list = workspace.job_list_path if workspace is not None else None
    jobs = tuple(workspace.jobs) if workspace is not None else ()
    captured_jobs = {j.job_id: job_uid(api, j.job_id) for j in jobs}
    protected = () if local_only else protected_roots(api)
    journal = getattr(window,'_a18_diagnostic',None)
    diagnostic_dir = journal.directory if journal is not None else ContextJournal().directory
    dialog = QDialog(window)
    dialog.setWindowTitle('Applogg – lokal klientdiagnostikk' if local_only else
                          'Kontekstlogg – ' + str(captured_list or 'Ikke lagret jobbliste'))
    dialog.setWindowModality(Qt.WindowModality.NonModal)
    dialog.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
    dialog.setSizeGripEnabled(True)
    dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    layout = QVBoxLayout(dialog)
    label = QLabel('Lokale apphendelser og feilmeldinger. Ingen Source-/Work-lesing. '
                   'Loggen kan inneholde interne opplysninger; vurder før deling.' if local_only else
                   'Historikk i valgt kontekst. Lagret status er ikke bevis på aktiv kjøring. '
                   'Detaljlogger og PREMIS er separate kilder.')
    label.setWordWrap(True)
    layout.addWidget(label)
    bar = QHBoxLayout()
    layout.addLayout(bar)
    scope = QComboBox()
    if not local_only:
        scope.addItem('Hele denne jobblisten', (False, ''))
        for j in jobs:
            scope.addItem(j.job_id + ' – ' + j.name, (False, j.job_id))
    scope.addItem('Lokal klientdiagnostikk – alle viste økter', (True, ''))
    if initial_job in captured_jobs:
        scope.setCurrentIndex(list(captured_jobs).index(initial_job)+1)
    bar.addWidget(scope)
    scope.setVisible(not local_only)
    source = QComboBox()
    source.addItems(('Alle kilder', 'Kjøring', 'Deljobb', 'PUID-kopi', 'Lokal diagnostikk'))
    bar.addWidget(source)
    source.setVisible(not local_only)
    run = QLineEdit(run_id); run.setPlaceholderText('Kjørings-ID (eksakt)')
    op = QLineEdit(operation_id); op.setPlaceholderText('Operasjons-ID (eksakt)')
    search = QLineEdit(); search.setPlaceholderText('Søk i sammendrag / status / ID')
    bar.addWidget(run); bar.addWidget(op); bar.addWidget(search, 1)
    refresh = QPushButton('Oppdater'); bar.addWidget(refresh)
    info = QLabel(); info.setWordWrap(True); layout.addWidget(info)
    table = QTableWidget(0, 7)
    table.setHorizontalHeaderLabels(('Dato (lokal)', 'Jobb', 'Kilde', 'Kjøring', 'Operasjon', 'Status', 'Melding'))
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.verticalHeader().hide()
    table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    table_fit = fit_table(table,'context_log',flexible=6,compact=tuple(range(6)),limits={0:(155,220),3:(140,270),4:(100,220),5:(100,240),6:(220,650)})
    detail = QPlainTextEdit(); detail.setReadOnly(True)
    detail.setObjectName('contextLogDetails')
    detail.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
    detail.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    detail.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

    prefs = QSettings('IKAMR', 'DWM-Qt')
    splitter_key = 'a7/log_splitter/' + ('app' if local_only else 'context')

    class LogSplitter(QSplitter):
        def __init__(self):
            super().__init__(Qt.Orientation.Vertical, dialog)
            try:
                self.ratio = float(prefs.value(splitter_key, 0))
            except (TypeError, ValueError):
                self.ratio = 0
            self.manual = 0 < self.ratio < 1
            self.setObjectName('contextLogSplitter')
            self.setHandleWidth(8)
            self.setChildrenCollapsible(False)
            self.addWidget(table)
            self.addWidget(detail)
            self.setStretchFactor(0, 1)
            self.setStretchFactor(1, 3)
            self.splitterMoved.connect(self.user_moved)

        def user_moved(self, *_):
            sizes = self.sizes()
            if len(sizes) == 2 and all(sizes):
                self.manual = True
                self.ratio = sizes[0] / sum(sizes)
                prefs.setValue(splitter_key, self.ratio)

        def auto_fit(self):
            height = self.height() - self.handleWidth()
            if height <= 0:
                return
            if self.manual:
                top = round(height * self.ratio)
                self.setSizes([top, height - top])
            else:
                self.setSizes(log_pane_sizes(height, table.rowCount(),
                    table.verticalHeader().defaultSectionSize(),
                    table.horizontalHeader().height()))

        def reset(self):
            self.manual = False
            self.ratio = 0
            prefs.remove(splitter_key)
            self.auto_fit()

        def resizeEvent(self, event):
            super().resizeEvent(event)
            self.auto_fit()

    splitter = LogSplitter()
    layout.addWidget(splitter, 1)
    actions = QHBoxLayout(); layout.addLayout(actions)
    all_rows = (); visible = ()
    notices = ()

    def current():
        selected = table.selectionModel().selectedRows()
        i = selected[0].row() if len(selected)==1 else -1
        return visible[i] if 0 <= i < len(visible) else None

    def populate():
        nonlocal visible
        visible = filter_entries(all_rows, query=search.text(),
            source=source.currentText() if source.currentIndex() else '',
            run_id=run.text().strip(), operation_id=op.text().strip())
        table.setRowCount(len(visible))
        for i, row in enumerate(visible):
            try:
                stamp = datetime.fromisoformat(row.utc)
                date = stamp.astimezone().strftime('%Y-%m-%d %H:%M:%S %z') if stamp.tzinfo else row.utc+' (tidssone ukjent)'
            except (ValueError, TypeError):
                date = row.utc
            for c, value in enumerate((date,row.job_id,row.source,row.run_id,row.operation_id,row.status,row.message)):
                item = QTableWidgetItem(value)
                item.setToolTip(row.utc if c == 0 else value)
                table.setItem(i,c,item)
        info.setText(f'{len(visible)} av {len(all_rows)} viste poster (maks 500 nyeste). ' + ' | '.join(notices))
        if journal is not None and journal.last_error:
            info.setText(info.text()+' | Lokal loggskriving feilet: '+journal.last_error)
        if visible:
            table.selectRow(0)
        selection()
        splitter.auto_fit()

    def reload():
        nonlocal all_rows, notices
        local, jid = scope.currentData()
        # An open detached window must not follow a changed active job/list.
        if not local and (api.workspace().job_list_path != captured_list or
                {j.job_id: job_uid(api,j.job_id) for j in api.workspace().jobs} != captured_jobs):
            all_rows = ()
            notices = ('Jobblisten er endret; åpne et nytt loggvindu.',)
            populate()
            return
        try:
            all_rows, notices = collect(api, job_id=jid, expected_uid=captured_jobs.get(jid,''),
                local=local, diagnostic_dir=diagnostic_dir)
        except (OSError, ValueError, RuntimeError, AttributeError) as exc:
            info.setText('Kan ikke oppdatere: '+str(exc))
            return
        populate()

    def selection():
        row = current()
        if row:
            detail.setPlainText('\n'.join((f'UTC: {row.utc}',f'Jobb-UID: {row.job_uid or "ukjent"}',
                f'Hendelse: {row.event_id or "eldre, uten ID"}',f'Forsøks-/kjørings-ID: {row.run_id}',f'Kontekst: {row.identity}',
                f'Jobbliste: {row.joblist}',f'Forespørsel: {row.request_id}',f'Sesjon: {row.session_id}',
                f'Kilderegister: {row.source_run_id} {row.source_run_sha256}',row.message,
                json.dumps(row.technical,ensure_ascii=False,indent=2) if row.technical else 'Ingen strukturert feildetalj for denne hendelsen.',
                'Ingen separat rålogg.' if not row.detail_path else 'Rålogg: '+row.detail_path)))
        else:
            detail.clear()
        for button, field, is_dir in open_buttons:
            value = getattr(row,field,'') if row else ''
            button.setEnabled(bool(value and safe_path(value,directory=is_dir)))
        preview_button.setEnabled(bool(row and row.detail_path))
        export_button.setEnabled(bool(visible))
        raw_export_button.setEnabled(bool(row and row.detail_path))
        copy_button.setEnabled(bool(row))

    def open_path(field, is_dir):
        row = current()
        path = safe_path(getattr(row,field),directory=is_dir) if row and getattr(row,field) else None
        if path is None:
            QMessageBox.warning(dialog, 'Kontekstlogg', 'Filen eller mappen er ikke tilgjengelig.')
            return
        if is_dir:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
                QMessageBox.warning(dialog,'Kontekstlogg','Mappen kan ikke åpnes.')
            return
        from app.detail_viewer_v027_a48 import work_ref
        from .detail_viewer_v027_a48 import open_ref
        try:
            open_ref(dialog,work_ref(path.parent,path.name,label='Valgt logg-/evidensfil'),
                     protected=protected,context='Lagret logg; SHA-256 beregnes ved åpning.')
        except (OSError,ValueError) as exc:
            QMessageBox.warning(dialog,'Kontekstlogg',str(exc))

    def show_preview():
        row = current()
        if row:
            try:
                detail.appendPlainText('\n'+preview(row))
            except OSError as exc:
                QMessageBox.warning(dialog,'Kontekstlogg',str(exc))

    def export(include_raw=False):
        if not visible:
            return
        row = current()
        if include_raw and row and row.source=='Lokal diagnostikk':
            if not review('Forhåndsvis lokal råhendelse',json.dumps(asdict(row),ensure_ascii=False,indent=2),
                          'Kan inneholde interne stier og identiteter. Eksporter bare etter egen kontroll.'):
                return
        elif not include_raw and any(r.source=='Lokal diagnostikk' for r in visible):
            if not review('Forhåndsvis loggeksport','\n'.join(json.dumps(r,ensure_ascii=False) for r in summary_rows(visible)),
                          'Lokale hendelser eksporteres med pseudonymer og tillatte tekniske felt. Andre kontekstrader kan inneholde interne opplysninger.'):
                return
        if QMessageBox.question(dialog,'Eksporter logg',
                ('Eksporter viste sammendrag og hele valgt rålogg? ' if include_raw else 'Eksporter viste sammendrag? ') + 'Logger kan inneholde interne stier og feilmeldinger. '
                'Rålogger og PREMIS endres ikke.') != QMessageBox.StandardButton.Yes:
            return
        folder = QFileDialog.getExistingDirectory(dialog,'Velg mappe for loggeksport')
        if not folder:
            return
        try:
            target = export_summary(visible, folder, protected=(*protected,*protected_roots(api)),
                context=f'{captured_list or "(ikke lagret)"} | {scope.currentText()} | {source.currentText()} | {run.text()} | {op.text()} | {search.text()}', raw_entry=row if include_raw else None)
        except (ValueError,OSError) as exc:
            QMessageBox.warning(dialog,'Loggeksport',str(exc)); return
        if QMessageBox.question(dialog,'Loggeksport',f'Lagret i {target}. Åpne mappe?') == QMessageBox.StandardButton.Yes:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))

    def review(title, text, warning):
        box=QDialog(dialog); box.setWindowTitle(title); box.resize(860,580)
        layout=QVBoxLayout(box)
        notice=QLabel(warning); notice.setWordWrap(True); layout.addWidget(notice)
        editor=QPlainTextEdit(box); editor.setReadOnly(True); editor.setPlainText(text); layout.addWidget(editor)
        buttons=QHBoxLayout()
        yes=QPushButton('Fortsett'); no=QPushButton('Avbryt')
        yes.clicked.connect(box.accept); no.clicked.connect(box.reject)
        buttons.addWidget(yes); buttons.addWidget(no); layout.addLayout(buttons)
        no.setDefault(True)
        return box.exec()==QDialog.DialogCode.Accepted

    def copy_details():
        if current() and review('Kopier feildetaljer',detail.toPlainText(),
                'Lokale detaljer kan inneholde interne opplysninger. Kontroller før kopiering og deling.'):
            QApplication.clipboard().setText(detail.toPlainText())

    open_buttons = []
    for title, field, is_dir in (('Åpne rålogg','detail_path',False),('Åpne mappe','folder',True),
                                 ('Åpne manifest','manifest',False),('Åpne feilliste','failures',False)):
        button = QPushButton(title); button.clicked.connect(lambda _=False,f=field,d=is_dir:open_path(f,d))
        actions.addWidget(button); open_buttons.append((button,field,is_dir))
    actions = QHBoxLayout(); layout.addLayout(actions)
    copy_button=QPushButton('Kopier feildetaljer'); copy_button.clicked.connect(copy_details); actions.addWidget(copy_button)
    preview_button = QPushButton('Vis siste del av rålogg'); preview_button.clicked.connect(show_preview)
    actions.addWidget(preview_button)
    export_button = QPushButton('Eksporter viste poster'); export_button.clicked.connect(lambda _=False:export()); actions.addWidget(export_button)
    raw_export_button = QPushButton('Eksporter valgt råhendelse' if local_only else 'Eksporter inkl. valgt rålogg'); raw_export_button.clicked.connect(lambda _=False:export(True)); actions.addWidget(raw_export_button)
    actions = QHBoxLayout(); layout.addLayout(actions)
    recovery_button = QPushButton('Recovery av jobbliste…')
    recovery_button.setEnabled(bool(captured_list))
    def recover():
        from noark5_workflow.core.job_store import recovery_candidates, recover_job_list
        from PySide6.QtWidgets import QInputDialog
        candidates = recovery_candidates(Path(captured_list))
        if not candidates:
            QMessageBox.information(dialog,'Recovery','Ingen lesbare recovery-kandidater.')
            return
        choice, ok = QInputDialog.getItem(dialog,'Recovery','Velg lagret kandidat (original beholdes):',
                                          [str(p) for p in candidates],0,False)
        if ok and QMessageBox.question(dialog,'Recovery','Lage en ny, separat .n5jobs-kopi?') == QMessageBox.StandardButton.Yes:
            try:
                target = recover_job_list(Path(captured_list),Path(choice))
                QMessageBox.information(dialog,'Recovery',f'Ny kopi: {target}. Åpne den eksplisitt fra hovedvinduet.')
            except (OSError,ValueError) as exc:
                QMessageBox.warning(dialog,'Recovery',str(exc))
    recovery_button.clicked.connect(recover)
    actions.addWidget(recovery_button)
    recovery_button.setVisible(not local_only)
    diagnostics_button=QPushButton('Lokal loggmappe')
    def show_diagnostics():
        path=safe_path(diagnostic_dir,directory=True)
        if path is None or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.information(dialog,'Kontekstlogg','Lokal loggmappe er ikke tilgjengelig.')
    diagnostics_button.clicked.connect(show_diagnostics)
    actions.addWidget(diagnostics_button)
    fit_button=QPushButton('Tilpass visning')
    def reset_fit():
        splitter.reset()
        table_fit.reset()
    fit_button.clicked.connect(reset_fit)
    actions.addWidget(fit_button)
    actions.addStretch(1)
    close = QPushButton('Lukk'); close.clicked.connect(dialog.close); actions.addWidget(close)
    table.itemSelectionChanged.connect(selection)
    scope.currentIndexChanged.connect(reload)
    source.currentIndexChanged.connect(populate)
    for edit in (run,op,search):
        edit.textChanged.connect(populate)
    refresh.clicked.connect(reload)
    if local_only:
        dialog._a34_operation_filter = op
        dialog._a35_run_filter = run
        dialog._a34_refresh = reload
    fit_window(dialog, 'app_log' if local_only else 'context_log', width=1550, height=800)
    reload()
    dialog.show()
    splitter.auto_fit()
    return dialog


def open_app_log(window, api, *, parent=None, operation_id='', run_id=''):
    # Independent main-owned read-only window survives closure of an index
    # dialog or a receipt reader. No operation reservation or Work scan.
    from .window_layout_v030_a17 import qt_valid
    dialog=getattr(window,'_a34_app_log',None)
    if qt_valid(dialog):
        dialog._a34_operation_filter.setText(operation_id)
        dialog._a35_run_filter.setText(run_id)
        dialog._a34_refresh()
        if dialog.isMinimized(): dialog.showNormal()
        else: dialog.show()
        dialog.raise_(); dialog.activateWindow()
        return dialog
    dialog=open_context_log(window,api,operation_id=operation_id,run_id=run_id,local_only=True)
    window._a34_app_log=dialog
    return dialog


def install_context_log(window, api):
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QAction
    def integer_setting(key, default, low, high):
        try:
            return min(high,max(low,int(api.settings.get(key,default))))
        except (ValueError,TypeError,AttributeError):
            return default
    journal = ContextJournal(max_bytes=integer_setting('context_log_segment_mib',2,1,16)*1024*1024,
                             segments=integer_setting('context_log_segments_per_session',8,2,32))
    window._a18_diagnostic = journal
    api._a18_journal = journal
    journal.record('gui.session_started', status='started')
    original = sys.excepthook
    def report_exception(kind, value, trace):
        from app.index_receipt_feedback_v030_a34 import exception_details, runtime_details
        journal.record('python.exception',status='error',message=kind.__name__,
                       technical={'runtime':runtime_details(),'exception':exception_details(value,tb=trace)})
        original(kind,value,trace)
    sys.excepthook = report_exception
    action = QAction('Kontekstlogg',window)
    app_action = QAction('Applogg',window)
    app_action.setToolTip('Åpne lokal klientdiagnostikk og appfeil, uavhengig av Source og Work.')
    app_action.triggered.connect(lambda _=False: open_app_log(window,api))
    window._toolbar.addAction(action)
    window._toolbar.addAction(app_action)
    window._a34_app_action=app_action
    if hasattr(window,'menuBar'):
        for menu_action in window.menuBar().actions():
            if menu_action.text().replace('&','') == 'Vis' and menu_action.menu():
                menu_action.menu().addAction(action)
                menu_action.menu().addAction(app_action)
                break
    action.triggered.connect(lambda _=False: open_context_log(window,api,initial_job=getattr(window,'_active_id','') or ''))
    timer = QTimer(window); timer.setInterval(1000)
    def update():
        label='Kontekstlogg' + (f' ⚠ {journal.errors}' if journal.errors else '') + (' (loggfeil)' if journal.last_error else '')
        if action.text()!=label: action.setText(label)
    timer.timeout.connect(update);timer.start()
    window._a18_log_timer=timer
    window._a18_context_action=action
    # The exact selected history operation, not the highlighted job at refresh.
    history_button = getattr(window,'a11_run_log_button',None)
    if history_button is not None:
        menu_action = QAction('Kontekstlogg for valgt kjøring/deljobb', window)
        def selected():
            key = window._a11_selected_history_key() or ''
            if '|' in key:
                run_id, operation_id = key.split('|',1)
                open_context_log(window,api,initial_job=window._active_id,run_id=run_id,operation_id=operation_id)
        menu_action.triggered.connect(selected)
        history_button.addAction(menu_action)
        from PySide6.QtCore import Qt
        history_button.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        history_button.setToolTip('Kjørelogg; høyreklikk for kontekstlogg for valgt kjøring/deljobb.')
    return journal
