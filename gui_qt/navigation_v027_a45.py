"""A45: retain established workspaces and read-only history routes."""
from pathlib import Path
from app.navigation_v027_a45 import WORKSPACES, opening_step, selected_job, history_key, exact_history


def busy(w):
    return bool(getattr(w, '_worker', None) is not None or getattr(w.api, 'running', False)
                or getattr(w, '_job_controls_running', False))


def selected(w):
    return selected_job(getattr(w, '_active_id', None),
        basic=bool(getattr(w, '_basic_active', False)), displayed=getattr(w, '_basic_job_id', None),
        draft=bool(getattr(w, '_v022_draft', False)), edited=bool(getattr(w, '_basic_selection_edited', False)))


def info(w, message):
    from PySide6.QtWidgets import QMessageBox
    QMessageBox.information(w, 'Detaljer', message)


def open_workspace(w, key):
    if not selected(w):
        return info(w, 'Velg en registrert jobb med riktig Source og Work.')
    if key != 'runs' and busy(w):
        return info(w, 'Avslutt kj\u00f8ringen f\u00f8r lagrede vurderinger og resultater \u00e5pnes.')
    if key == 'analysis':
        return w._a12_open_result_center()
    if key == 'classic':
        return w._analysis_classic_result_center()
    if key == 'ks':
        return w._a12_open_ks_workshop()
    if key == 'runs':
        if getattr(w, '_basic_active', False):
            return w._open_basic_run_details()
        viewer = getattr(w, '_detached_run_window', None)
        if viewer is None:
            return w._a9_float_run()
        viewer.show()
        viewer.raise_()
        viewer.activateWindow()
        return
    raise ValueError('Ukjent arbeidsflate')


def workspace_grid(w, parent):
    from PySide6.QtWidgets import QGridLayout, QPushButton
    grid = QGridLayout()
    for i, (name, key, tip) in enumerate(WORKSPACES):
        button = QPushButton(name + '\u2026', parent)
        button.setObjectName('a45_workspace_' + key)
        button.setToolTip(tip)
        button.clicked.connect(lambda _checked=False, k=key: open_workspace(w, k))
        grid.addWidget(button, i // 2, i % 2)
    return grid


def identity(w, jid):
    job = w.api.job_details(jid).job
    return jid, str(getattr(job, 'job_uid', '') or ''), str(getattr(job, 'effective_work_operations', '') or '')


def same_job(w, ident):
    try:
        return not busy(w) and selected(w) == ident[0] and identity(w, ident[0]) == ident
    except (AttributeError, KeyError, OSError, RuntimeError, ValueError):
        return False


def choose_detail(w, title, text, choices, ident):
    from PySide6.QtWidgets import QDialog, QPlainTextEdit, QPushButton, QVBoxLayout
    dialog = QDialog(w)
    dialog.setWindowTitle(title)
    dialog.resize(660, 380)
    layout = QVBoxLayout(dialog)
    detail = QPlainTextEdit(dialog)
    detail.setReadOnly(True)
    detail.setPlainText(text)
    layout.addWidget(detail, 1)
    chosen = []
    def choose(callback):
        chosen.append(callback)
        dialog.accept()
    for name, callback in choices:
        button = QPushButton(name, dialog)
        button.clicked.connect(lambda _checked=False, cb=callback: choose(cb))
        layout.addWidget(button)
    close = QPushButton('Lukk', dialog)
    close.clicked.connect(dialog.reject)
    layout.addWidget(close)
    dialog.exec()
    if chosen:
        if same_job(w, ident):
            return chosen[0]()
        return info(w, 'Valgt jobb eller kj\u00f8restatus ble endret. Velg raden p\u00e5 nytt.')


def job_details(w, jid):
    if not jid or selected(w) != jid or busy(w):
        return
    try:
        ident = identity(w, jid)
        details = w.api.job_details(jid)
        text = '\n'.join([jid + ' - ' + str(details.job.name), 'Status: ' + str(details.job.status),
                          'Work: ' + ident[2], '', 'Deljobber:',
                          *(str(op.operation_id) + '  ' + str(op.name) for op in details.operations)])
    except (AttributeError, KeyError, OSError, RuntimeError, ValueError) as e:
        return info(w, str(e))
    choices = [(name + '\u2026', lambda k=key: open_workspace(w, k)) for name, key, _ in WORKSPACES]
    choices.append(('Kj\u00f8relogg\u2026', w._a8_show_job_log))
    return choose_detail(w, 'Jobbdetaljer', text, choices, ident)


def run_details(w, key):
    jid = selected(w)
    if not jid or busy(w):
        return
    try:
        ident = identity(w, jid)
        event = exact_history(w.api.operation_history(jid), key)
        if event is None:
            return info(w, 'Valgt kj\u00f8ring finnes ikke entydig for denne jobben.')
        text = '\n'.join([jid + ' - ' + str(event.operation_name), 'Deljobb: ' + event.operation_id,
                          'Kj\u00f8ring: ' + event.run_id, 'Tid (lagret): ' + str(event.recorded_at),
                          '', str(event.message), '', 'Resultatfiler: ' + str(len(event.work_results))])
    except (AttributeError, KeyError, OSError, RuntimeError, ValueError) as e:
        return info(w, str(e))
    return choose_detail(w, 'Kj\u00f8ringsdetaljer', text, [
        ('Vis logg', lambda: w._a11_open_history_log(key)),
        ('Vis resultater', lambda: w._a11_open_history_results(key))], ident)


def planned_details(w, op_id):
    jid = selected(w)
    if not jid or busy(w) or not op_id:
        return
    try:
        ident = identity(w, jid)
        ops = [op for op in w.api.job_details(jid).operations if op.operation_id == op_id]
        events = [e for e in w.api.operation_history(jid) if e.operation_id == op_id and history_key(e)]
        if len(ops) != 1:
            return info(w, 'Velg faktisk kj\u00f8ring i kj\u00f8rehistorikken; deljobben er ikke entydig i planen.')
        op = ops[0]
        text = f'{jid}\n{op.operation_id} - {op.name}\nFullf\u00f8rt: {bool(op.completed)}\nFaktiske kj\u00f8ringer: {len(events)}'
    except (AttributeError, KeyError, OSError, RuntimeError, ValueError) as e:
        return info(w, str(e))
    def choose_run():
        from PySide6.QtWidgets import QInputDialog
        labels = [f'{i+1}. {e.recorded_at} | {e.run_id}' for i,e in enumerate(events)]
        answer, ok = QInputDialog.getItem(w, 'Tidligere kj\u00f8ringer', 'Velg konkret kj\u00f8ring:', labels, 0, False)
        if ok and same_job(w, ident):
            run_details(w, history_key(events[labels.index(answer)]))
    return choose_detail(w, 'Deljobbdetaljer', text, [('Velg kj\u00f8ring\u2026', choose_run)] if events else [], ident)


def row_key(tree, item=None):
    from PySide6.QtCore import Qt
    item = item if item is not None else tree.currentItem()
    return item.data(0, Qt.ItemDataRole.UserRole) if item is not None else None


def enter_shortcut(tree, callback):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QShortcut, QKeySequence
    shortcuts = []
    for key in ('Return', 'Enter'):
        shortcut = QShortcut(QKeySequence(key), tree)
        shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        shortcut.activated.connect(callback)
        shortcuts.append(shortcut)
    tree._a45_shortcuts = shortcuts


def wire_detached(w):
    viewer = getattr(w, '_detached_run_window', None)
    if viewer is None or getattr(viewer, '_a45_details_installed', False) or not hasattr(viewer, 'history_tree'):
        return
    from PySide6.QtWidgets import QPushButton
    tree = viewer.history_tree
    def show():
        run_details(w, row_key(tree))
    button = QPushButton('Detaljer om valgt kj\u00f8ring', viewer)
    button.clicked.connect(lambda _checked=False: show())
    viewer.layout().addWidget(button)
    enter_shortcut(tree, show)
    viewer._a45_details_installed = True


def extend_navigation_v45(base):
    if not callable(getattr(base, '_a14_open_completed_job_in_run', None)):
        return base
    class DwmMainWindowV45(base):
        def _a45_route_open(self):
            if not getattr(self, '_basic_active', False) or not hasattr(self, '_a2_step_buttons') or busy(self):
                return
            jid = selected(self)
            try:
                status = self.api.job_details(jid).job.status if jid else None
            except (AttributeError, KeyError, OSError, RuntimeError, ValueError):
                return
            self._a2_set_step(opening_step(status, source=self.basic_source_path.text(),
                              work=self.basic_work_path.text(), registered=bool(jid)))
            self._a45_initial_routed = True

        def _a14_open_completed_job_in_run(self):
            if not getattr(self, '_a45_initial_routed', False):
                self._a45_route_open()

        def _open_path(self, path):
            result = super()._open_path(path)
            if getattr(self, '_basic_active', False) and hasattr(self, '_a2_step_buttons'):
                try:
                    current = self.api.workspace().job_list_path
                    if current and Path(current).resolve() == Path(path).resolve():
                        self._a45_route_open()
                except (OSError, ValueError, RuntimeError):
                    pass
            return result

        def _v022_choose_job(self, index):
            previous = getattr(self, '_basic_job_id', None)
            result = super()._v022_choose_job(index)
            if getattr(self, '_basic_job_id', None) != previous and selected(self):
                self._a45_route_open()
            return result

        def _enter_basic(self):
            already = getattr(self, '_basic_active', False)
            previous = getattr(self, '_basic_job_id', None)
            result = super()._enter_basic()
            if not already and (not getattr(self, '_a45_initial_routed', False)
                                or previous != getattr(self, '_basic_job_id', None)):
                self._a45_route_open()
            return result

        def _job_double_clicked(self, item, column):
            if item is not None:
                jid = row_key(self.jobs_tree, item)
                super()._job_double_clicked(item, column)
                return job_details(self, jid)

        def _a11_show_selected_results(self, _checked=False, _column=None):
            if _column is not None and hasattr(_checked, 'data'):
                return run_details(self, row_key(self.run_history_tree, _checked))
            return super()._a11_show_selected_results(_checked, _column)

        def _a9_float_run(self):
            result = super()._a9_float_run()
            wire_detached(self)
            return result
    return DwmMainWindowV45


def install_navigation_v45(w):
    if getattr(w, '_a45_navigation_installed', False) or not getattr(w, '_analysis_v027_a37_installed', False):
        return False
    from PySide6.QtWidgets import QPushButton
    for attr, label in (
        ('result_center_action', 'Resultatvisninger'), ('a12_ks_action', 'Kvalitetssikring'),
        ('a12_ks_basic_button', 'Kvalitetssikring'), ('a3_qa_action', 'Funnvurdering'),
        ('a3_basic_qa_button', 'Funnvurdering'), ('basic_results_button', 'Analyse'),
        ('basic_details_button', 'Kj\u00f8redetaljer'), ('basic_pinned_details_button', 'Kj\u00f8redetaljer')):
        widget = getattr(w, attr, None)
        if widget is not None:
            widget.setText(label + '\u2026')
    overview = w._a2_overview_page
    layout = overview.layout()
    at = layout.indexOf(w._a2_overview_start)
    layout.insertLayout(at if at >= 0 else layout.count(), workspace_grid(w, overview))
    run = w._a2_step_groups.get('run')
    if run is not None and run.layout() is not None:
        button = QPushButton('Resultatvisninger\u2026', run)
        button.setObjectName('a45_run_classic')
        button.clicked.connect(lambda _checked=False: open_workspace(w, 'classic'))
        run.layout().addWidget(button)
    jobs, workflow, history = w.jobs_tree, w.workflow_tree, w.run_history_tree
    enter_shortcut(jobs, lambda: w._job_double_clicked(jobs.currentItem(), 0))
    def plan(item=None, _column=None):
        planned_details(w, row_key(workflow, item))
    workflow.itemDoubleClicked.connect(plan)
    enter_shortcut(workflow, plan)
    enter_shortcut(history, lambda: run_details(w, row_key(history)))
    wire_detached(w)
    w._a45_navigation_installed = True
    return True
