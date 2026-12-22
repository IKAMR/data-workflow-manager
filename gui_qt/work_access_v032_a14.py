"""Full Work access inspection, scoped repair and optional UAC helper."""
from pathlib import Path
import os


def _work_task(window, title, fn):
    from PySide6.QtCore import QThread, Qt
    from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout
    class Busy(QDialog):
        def reject(self):
            pass

        def closeEvent(self, event):
            event.ignore()

    class Worker(QThread):
        result = None
        error = None

        def run(self):
            try:
                self.result = fn()
            except Exception as exc:
                self.error = exc

    dialog = Busy(window)
    dialog.setWindowTitle(title)
    dialog.setWindowModality(Qt.WindowModality.ApplicationModal)
    layout = QVBoxLayout(dialog)
    layout.addWidget(QLabel(title + " … Vent til operasjonen er ferdig."))
    worker = Worker(dialog)
    worker.finished.connect(dialog.accept)
    worker.start()
    dialog.exec()
    worker.wait()
    if worker.error:
        raise worker.error
    return worker.result


def _confirm(window, title, text, accept):
    from PySide6.QtWidgets import QMessageBox
    box = QMessageBox(QMessageBox.Icon.Question, title, text, parent=window)
    yes = box.addButton(accept, QMessageBox.ButtonRole.AcceptRole)
    no = box.addButton("Avbryt", QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(no)
    box.exec()
    return box.clickedButton() == yes


def repair_dialog(window, root, uid, sources, label, *, relatives=(),
                  allow_elevation=True, guard=lambda: True):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QLabel, QMessageBox,
                                   QPlainTextEdit, QVBoxLayout)
    from .work_access_table_v032_a16 import create_table, repair_rows
    from .window_layout_v030_a17 import fit_window
    from app.work_access_v032_a14 import WindowsACL, scan, repair
    from app.work_access_v032_a15 import selected_file_plan, elevate, is_admin, audit, needs_elevation
    from app.user_profile import user_data_dir

    def elevate_request():
        if not allow_elevation or is_admin() or not guard():
            return False
        if not _confirm(window, "Administratorrettigheter",
                "Start en separat DWM-reparasjonsdialog med Windows UAC? "
                "Windows kan be om godkjenning eller administratorkonto. "
                "Den nye dialogen kontrollerer på nytt; ingen reparasjon skjer uten bekreftelse.",
                "Be om administratortilgang"):
            return False
        try:
            code = _work_task(window, "Avventer autorisert reparasjon",
                              lambda: elevate(root, uid, sources, relatives))
            # Always verify effective access in original user's process.
            result = _work_task(window, "Kontroller tilgang som ordinær bruker",
                                lambda: audit(root, full=True, uid=uid))
            QMessageBox.information(window, "Work-tilgang",
                f"Administrator-dialog avsluttet (kode {code}).\n"
                f"Ny kontroll i denne brukerkontoen: {result.summary}\n"
                "Åpne full kontroll igjen for detaljer. Ingen ny uttrekkskjøring.")
            return code == 0
        except OSError as exc:
            QMessageBox.warning(window, "Administratorrettigheter",
                "Administratoroperasjonen ble avbrutt eller kunne ikke startes: " + str(exc))
            return False

    try:
        backend = WindowsACL()
        log_dir = Path(user_data_dir()) / "work-access"
        scanner = (lambda r, u, s, b: selected_file_plan(r, u, s, b, relatives)) if relatives else scan
        plan = _work_task(window, "Kontroller tilgangsarv",
                          lambda: scanner(root, uid, sources, backend))
    except (OSError, ValueError, RuntimeError) as exc:
        QMessageBox.warning(window, "Work-tilgang", str(exc))
        return elevate_request() if needs_elevation(exc) else False
    dialog = QDialog(window)
    dialog.setWindowTitle("Undersøk og bekreft reparasjon av Work-tilgang")
    layout = QVBoxLayout(dialog)
    heading = QLabel(f"{label}\nWork: {plan.root}\n"
                     f"{len(plan.entries)} kontrollerte objekter · {len(plan.candidates)} forslag · "
                     f"{len(plan.errors)} sperrer")
    heading.setWordWrap(True)
    heading.setTextFormat(Qt.TextFormat.PlainText)
    layout.addWidget(heading)
    info = QLabel("Kun de viste objektene kan endres. Avvik fra arv betyr ikke nødvendigvis "
                  "feil: godkjenn bare tilsiktet forelderpolicy, aldri skjermede filer. "
                  "Source, filinnhold og faglig/teknisk status endres ikke.")
    info.setWordWrap(True)
    layout.addWidget(info)
    rows = repair_rows(plan)
    table, selected = create_table(dialog, rows, "repair")
    layout.addWidget(table, 3)
    details = QPlainTextEdit()
    details.setReadOnly(True)
    layout.addWidget(QLabel("Detaljer for valgt objekt – nåværende DACL og forelderarv"))
    layout.addWidget(details, 2)

    def show_details(*_):
        row = selected()
        details.setPlainText(row.detail if row else
            ("Velg en rad for detaljer." if rows else "Ingen kjente publiserte filsett funnet."))
    table.selectionModel().selectionChanged.connect(show_details)
    if rows:
        table.selectRow(0)
    show_details()
    if plan.errors:
        warning = QLabel("Reparasjon er sperret. Undersøk sperrene; ingen rettigheter er endret.")
        warning.setWordWrap(True)
        layout.addWidget(warning)
    buttons = QDialogButtonBox()
    close = buttons.addButton("Lukk", QDialogButtonBox.ButtonRole.RejectRole)
    fix = buttons.addButton(f"Reparer {len(plan.candidates)} foreslåtte objekter…",
                            QDialogButtonBox.ButtonRole.AcceptRole)
    fix.setEnabled(bool(plan.candidates) and not plan.errors)
    if allow_elevation and not is_admin() and any(needs_elevation(e) for e in plan.errors):
        admin = buttons.addButton("Prøv som administrator…", QDialogButtonBox.ButtonRole.ActionRole)
        admin.clicked.connect(lambda: dialog.done(2))
    buttons.rejected.connect(dialog.reject)
    fix.clicked.connect(dialog.accept)
    close.setDefault(True)
    layout.addWidget(buttons)
    dialog.setSizeGripEnabled(True)
    dialog.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
    fit_window(dialog, "work-access-repair", width=1180, height=710)
    answer = dialog.exec()
    if answer == 2:
        return elevate_request()
    if answer != QDialog.DialogCode.Accepted:
        return False
    if not _confirm(window, "Bekreft reparasjon",
            "Jeg har kontrollert at foreldrenes tilgangspolicy skal arves. "
            "DACL-er sikkerhetskopieres til lokal AppData før endring. "
            "Dette endrer ikke eier eller filinnhold.", "Reparer tilgang"):
        return False
    if not guard():
        QMessageBox.warning(window, "Work-tilgang", "Jobb eller kjøringsstatus endret.")
        return False
    try:
        journal = _work_task(window, "Reparer Work-tilgang",
            lambda: repair(plan, backend, log_dir, rescan=scanner))
    except (OSError, ValueError, RuntimeError) as exc:
        QMessageBox.warning(window, "Reparasjon stoppet", str(exc))
        return elevate_request() if needs_elevation(exc) else False
    QMessageBox.information(window, "Work-tilgang",
        f"Reparasjon og SHA-256-kontroll utført.\nJournal: {journal}\n\n"
        "Kontroller tilgang som ordinær bruker. Dette er ikke en ny validering.")
    return True


def open_work_access(window, api):
    from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QLabel, QMessageBox,
                                   QPlainTextEdit, QPushButton, QHBoxLayout, QVBoxLayout,
                                   QGroupBox)
    from PySide6.QtCore import Qt
    from .work_access_table_v032_a16 import create_table, audit_rows
    from .window_layout_v030_a17 import fit_window
    from app.work_access_v032_a15 import audit
    if os.name != "nt":
        QMessageBox.information(window, "Work-tilgang", "ACL-reparasjon krever Windows.")
        return
    workspace = api.workspace()
    active = workspace.active_job_id
    job = next((j for j in workspace.jobs if j.job_id == active), None)
    if not job:
        QMessageBox.warning(window, "Work-tilgang", "Velg en eksisterende jobb først.")
        return
    try:
        info = api.work_job_info(active)
        manifest = Path(info["work_manifest"])
        if (not info["work_is_authoritative"] or manifest.name != "job.json"
                or info["job_uid"] != job.job_uid):
            raise ValueError("Aktiv jobb har ikke autoritativ Work-identitet.")
        if not job.effective_work_operations or manifest.parent != Path(job.effective_work_operations):
            raise ValueError("Work-referansen samsvarer ikke med aktiv jobb.")
        sources = tuple(dict.fromkeys(p for p in (job.source_root, job.source_extraction) if p))
        root = manifest.parent
    except (OSError, ValueError, RuntimeError) as exc:
        QMessageBox.warning(window, "Work-tilgang", str(exc))
        return

    def guard():
        return (not api.running and api.workspace().active_job_id == active
                and any(j.job_uid == job.job_uid and j.effective_work_operations == str(root)
                        for j in api.workspace().jobs))

    while guard():
        result = _work_task(window, "Full tilgangskontroll av Work",
                            lambda: audit(root, full=True, uid=job.job_uid))
        dialog = QDialog(window)
        dialog.setWindowTitle("Full tilgangskontroll av Work")
        layout = QVBoxLayout(dialog)
        label = QLabel(f"{job.job_id} · {job.name}\n{root}")
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(label)
        summary = QLabel(result.summary)
        summary.setWordWrap(True)
        layout.addWidget(summary)
        note = QLabel("Bare observerte objekter telles. Ikke tilgjengelige undermapper kan "
                      "skjule flere objekter. Ingen rettigheter er endret.")
        note.setWordWrap(True)
        layout.addWidget(note)
        rows = audit_rows(result)
        table, selected = create_table(dialog, rows, "audit")
        layout.addWidget(table, 4)
        detail = QPlainTextEdit()
        detail.setReadOnly(True)
        detail.setMaximumHeight(116)
        layout.addWidget(QLabel("Valgt objekt"))
        layout.addWidget(detail, 1)

        # Repair is a separate action, never an effect of sorting or selecting.
        group = QGroupBox("Undersøk før eventuell reparasjon")
        actions = QVBoxLayout(group)
        explanation = QLabel("Undersøk kjente A260-/avleveringsfiler samlet eller én valgt "
                             "utilgjengelig fil. Andre mapper, lenker og skjerming krever "
                             "separat avklaring.")
        explanation.setWordWrap(True)
        actions.addWidget(explanation)
        row_actions = QHBoxLayout()
        known = QPushButton("Undersøk kjente DWM-filer…")
        one = QPushButton("Undersøk valgt fil…")
        row_actions.addWidget(known)
        row_actions.addWidget(one)
        row_actions.addStretch(1)
        actions.addLayout(row_actions)
        layout.addWidget(group)
        chosen_relative = None

        def selection(*_):
            row = selected()
            one.setEnabled(bool(row and row.eligible))
            detail.setPlainText(row.detail if row else (
                "Velg et avvik for detaljer." if rows else "Ingen avvik funnet i kontrollert omfang."))
        def choose_file():
            nonlocal chosen_relative
            row = selected()
            if row and row.eligible:
                chosen_relative = row.relative
                dialog.done(3)
        table.selectionModel().selectionChanged.connect(selection)
        known.clicked.connect(lambda: dialog.done(2))
        one.clicked.connect(choose_file)
        if rows:
            table.selectRow(0)
        selection()

        buttons = QDialogButtonBox()
        refresh = buttons.addButton("Kontroller på nytt", QDialogButtonBox.ButtonRole.ActionRole)
        close = buttons.addButton("Lukk", QDialogButtonBox.ButtonRole.RejectRole)
        refresh.clicked.connect(lambda: dialog.done(4))
        buttons.rejected.connect(dialog.reject)
        close.setDefault(True)
        layout.addWidget(buttons)
        dialog.setSizeGripEnabled(True)
        dialog.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        fit_window(dialog, "work-access-audit", width=1180, height=720)
        answer = dialog.exec()
        if answer == 4 and guard():
            continue
        if answer not in (2, 3) or not guard():
            return
        if answer == 3 and not chosen_relative:
            return
        relatives = (chosen_relative,) if answer == 3 else ()
        repair_dialog(window, root, job.job_uid, sources, job.name,
                      relatives=relatives, guard=guard)
