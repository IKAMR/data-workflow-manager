"""Full Work access inspection, scoped repair and optional UAC helper."""
from pathlib import Path
import os
import subprocess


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
                  allow_elevation=True, guard=lambda: True, observations=()):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QLabel, QMessageBox,
                                   QPlainTextEdit, QVBoxLayout)
    from .work_access_table_v032_a16 import create_table, repair_rows
    from app.work_access_review_v032_a17 import (explain_observations, inspection_failure,
                                                observation_payload)
    from .window_layout_v030_a17 import fit_window
    from app.work_access_v032_a14 import WindowsACL, scan, repair
    from app.work_access_v032_a15 import selected_file_plan, elevate, is_admin, needs_elevation
    from app.user_profile import user_data_dir

    def elevate_request(parent):
        if not allow_elevation or is_admin() or not guard():
            return False
        if not _confirm(parent, "Administratorrettigheter",
                "Start en separat DWM-reparasjonsdialog med Windows UAC? "
                "Windows kan be om godkjenning eller administratorkonto. "
                "Den nye dialogen kontrollerer på nytt; ingen reparasjon skjer uten bekreftelse.",
                "Be om administratortilgang"):
            return False
        try:
            code = _work_task(parent, "Avventer autorisert reparasjon",
                              lambda: elevate(root, uid, sources, relatives,
                                              observation_payload(observations)))
            QMessageBox.information(parent, "Work-tilgang",
                f"Administrator-dialog avsluttet (kode {code}).\n"
                "Ny kontroll som ordinær bruker følger. Ingen ny uttrekkskjøring.")
            return code == 0
        except (OSError, RuntimeError) as exc:
            QMessageBox.warning(parent, "Administratorrettigheter",
                "Administratoroperasjonen ble avbrutt eller kunne ikke startes: " + str(exc))
            return False

    try:
        backend = WindowsACL()
        log_dir = Path(user_data_dir()) / "work-access"
        scanner = (lambda r, u, s, b: selected_file_plan(r, u, s, b, relatives)) if relatives else scan
        plan = _work_task(window, "Kontroller tilgangsarv",
                          lambda: scanner(root, uid, sources, backend))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        plan = inspection_failure(root, uid, sources, relatives, exc)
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
    snapshot = explain_observations(observations, plan)
    layout.addWidget(QLabel(f"Tilgangsavvik fra ordinær bruker – {len(snapshot)} observerte rader (beholdt)"))
    original_table, original_selected = create_table(dialog, snapshot, "observations", include_plan=True)
    layout.addWidget(original_table, 3)
    rows = repair_rows(plan)
    layout.addWidget(QLabel("Reparasjonsgrunnlag – forslag, kontrollerte objekter og sperrer per filsett"))
    table, selected = create_table(dialog, rows, "repair")
    layout.addWidget(table, 3)
    details = QPlainTextEdit()
    details.setReadOnly(True)
    layout.addWidget(QLabel("Detaljer for valgt rad – tilgang, sperre eller DACL"))
    layout.addWidget(details, 2)

    def show_details(*_):
        row = selected()
        details.setPlainText(row.detail if row else
            ("Velg en rad for detaljer." if rows else "Ingen kjente publiserte filsett funnet."))
    def show_observation(*_):
        row = original_selected()
        if row:
            details.setPlainText(row.detail)
    table.selectionModel().selectionChanged.connect(show_details)
    original_table.selectionModel().selectionChanged.connect(show_observation)
    table.clicked.connect(show_details)
    original_table.clicked.connect(show_observation)
    if rows:
        table.selectRow(0)
        show_details()
    elif snapshot:
        original_table.selectRow(0)
        show_observation()
    else:
        show_details()
    if plan.errors:
        warning = QLabel("Reparasjon er sperret. Undersøk sperrene; ingen rettigheter er endret.")
        warning.setWordWrap(True)
        layout.addWidget(warning)
    buttons = QDialogButtonBox()
    close = buttons.addButton("Tilbake til tilgangskontroll", QDialogButtonBox.ButtonRole.RejectRole)
    fix = buttons.addButton(f"Reparer {len(plan.candidates)} foreslåtte objekter…",
                            QDialogButtonBox.ButtonRole.AcceptRole)
    fix.setEnabled(bool(plan.candidates) and not plan.errors)
    if allow_elevation and not is_admin() and any(needs_elevation(e) for e in plan.errors):
        admin = buttons.addButton("Prøv som administrator…", QDialogButtonBox.ButtonRole.ActionRole)
        def run_admin():
            if elevate_request(dialog):
                dialog.done(2)
            else:
                # Even aborted or stopped elevated attempts need ordinary-user recheck.
                dialog.done(3)
        admin.clicked.connect(run_admin)
    buttons.rejected.connect(dialog.reject)
    completed = False
    def run_repair():
        nonlocal completed
        if not _confirm(dialog, "Bekreft reparasjon",
                "Jeg har kontrollert at foreldrenes tilgangspolicy skal arves. "
                "DACL-er sikkerhetskopieres til lokal AppData før endring. "
                "Dette endrer ikke eier eller filinnhold.", "Reparer tilgang"):
            return
        if not guard():
            QMessageBox.warning(dialog, "Work-tilgang", "Jobb eller kjøringsstatus endret.")
            dialog.reject()
            return
        try:
            journal = _work_task(dialog, "Reparer Work-tilgang",
                lambda: repair(plan, backend, log_dir, rescan=scanner))
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(dialog, "Reparasjon stoppet", str(exc))
            if needs_elevation(exc):
                completed = elevate_request(dialog)
            dialog.done(2 if completed else 3)
            return
        QMessageBox.information(dialog, "Work-tilgang",
            f"Reparasjon og SHA-256-kontroll utført.\nJournal: {journal}\n\n"
            "Ny kontroll som ordinær bruker følger. Dette er ikke en ny validering.")
        completed = True
        dialog.accept()
    fix.clicked.connect(run_repair)
    close.setDefault(True)
    fix.setAutoDefault(False)
    layout.addWidget(buttons)
    dialog.setSizeGripEnabled(True)
    dialog.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
    fit_window(dialog, "work-access-repair", width=1280, height=820)
    answer = dialog.exec()
    return completed or answer == 2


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

    history = {}
    subsequent = False
    while guard():
        result = _work_task(window, "Full tilgangskontroll av Work",
                            lambda: audit(root, full=True, uid=job.job_uid,
                                          track=tuple(history.values())))
        for problem in result.issues:
            history.setdefault(problem.relative, problem)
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
        rows = audit_rows(result, history)
        verified = sum(r.status == "Lesbar ved ny kontroll" for r in rows)
        unknown = sum(r.status == "Ikke verifisert på nytt" for r in rows)
        note = QLabel(f"Historikk i denne dialogøkten: {len(history)} observerte avvik · "
                      f"{verified} nå lesbare · {unknown} ikke verifisert på nytt.\n"
                      "Bare observerte objekter telles; utilgjengelige undermapper kan skjule flere. "
                      + ("Lesbar betyr bekreftet tilgang nå, ikke bevis for årsak eller uendret innhold."
                         if subsequent else "Ingen rettigheter er endret av denne kontrollen."))
        note.setWordWrap(True)
        layout.addWidget(note)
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

        def selection(*_):
            row = selected()
            one.setEnabled(bool(row and row.eligible))
            detail.setPlainText(row.detail if row else (
                "Velg et avvik for detaljer." if rows else "Ingen avvik funnet i kontrollert omfang."))
        def run_review(relatives=()):
            if not guard():
                dialog.reject()
                return
            repair_dialog(dialog, root, job.job_uid, sources, job.name,
                          relatives=relatives, guard=guard, observations=rows)
            dialog.done(4)

        def choose_file():
            row = selected()
            if row and row.eligible:
                run_review((row.relative,))
        table.selectionModel().selectionChanged.connect(selection)
        known.clicked.connect(lambda: run_review())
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
            subsequent = True
            continue
        return
