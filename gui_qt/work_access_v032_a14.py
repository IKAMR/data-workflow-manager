"""Work ACL inspection and explicitly approved local repair."""
from pathlib import Path
import os


def open_work_access(window, api):
    from PySide6.QtCore import QThread, Qt
    from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QLabel, QMessageBox,
                                   QPlainTextEdit, QVBoxLayout)
    from app.work_access_v032_a14 import WindowsACL, scan, repair
    from app.user_profile import user_data_dir

    if os.name != "nt":
        QMessageBox.information(window, "Work-tilgang", "Tilgangskontroll krever Windows.")
        return
    workspace = api.workspace()
    active = workspace.active_job_id
    job = next((j for j in workspace.jobs if j.job_id == active), None)
    if not job:
        QMessageBox.warning(window, "Work-tilgang", "Velg en eksisterende jobb først.")
        return

    def operation(title, fn):
        # The modal progress dialog owns a worker until it actually finishes.
        # No concurrent GUI operations or forced interruption during ACL writes.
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
            QMessageBox.warning(window, title, str(worker.error))
            return None
        return worker.result

    try:
        info = api.work_job_info(active)
        manifest = Path(info["work_manifest"])
        if (not info["work_available"] or not info["work_is_authoritative"]
                or manifest.name != "job.json" or info["job_uid"] != job.job_uid):
            raise ValueError("Aktiv jobb har ikke tilgjengelig autoritativ Work-identitet.")
        if not job.effective_work_operations or manifest.parent != Path(job.effective_work_operations):
            raise ValueError("Work-referansen samsvarer ikke med aktiv jobb.")
        sources = tuple(dict.fromkeys(p for p in (job.source_root, job.source_extraction) if p))
        backend = WindowsACL()
        log_dir = Path(user_data_dir()) / "work-access"
    except (OSError, ValueError, RuntimeError) as exc:
        QMessageBox.warning(window, "Work-tilgang", str(exc))
        return

    plan = operation("Kontroller Work-tilgang", lambda: scan(manifest.parent, job.job_uid, sources, backend))
    if plan is None:
        return
    dialog = QDialog(window)
    dialog.setWindowTitle("Kontroll og reparasjon av Work-tilgang")
    layout = QVBoxLayout(dialog)
    label = QLabel(f"{job.job_id} · {job.name}\nWork: {plan.root}\n"
                   f"{len(plan.entries)} kontrollerte objekter · {len(plan.candidates)} forslag · "
                   f"{len(plan.errors)} sperrer")
    label.setWordWrap(True)
    layout.addWidget(label)
    info_label = QLabel("Kun kjente publiserte A260- og avleveringsfiler. Forslag om arv er ikke "
                        "bevis på feil tilgang. Kontroller at foreldrenes DACL er depotets ønskede "
                        "tilgangspolicy før reparasjon. Ingen filinnhold, Source eller kontrollstatus endres.")
    info_label.setWordWrap(True)
    layout.addWidget(info_label)
    details = QPlainTextEdit()
    details.setReadOnly(True)
    lines = []
    proposed = {e.relative for e in plan.candidates}
    for e in plan.entries:
        action = "FORESLÅTT" if e.relative in proposed else "Ingen endring"
        lines += [f"{action}: {e.relative}", "  " + ("; ".join(e.reasons) or
                   ("Barn av foreslått mappe" if e.relative in proposed else "Ingen indikasjon på avvik")),
                   f"  DACL: {e.acl.sddl}", f"  Forelders DACL: {e.parent.sddl}"]
    lines += ["SPERRET: " + error for error in plan.errors]
    if plan.errors:
        lines.append("Ingen reparasjon ved sperre. Prøv på opprinnelig klient med "
                     "autorisert bruker som kan lese filene og endre DACL.")
    if not lines:
        lines = ["Ingen kjente publiserte filsett funnet. Ingen reparasjon utført."]
    details.setPlainText("\n".join(lines))
    layout.addWidget(details, 1)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    do_repair = buttons.addButton("Reparer foreslåtte DACL-er…", QDialogButtonBox.ButtonRole.AcceptRole)
    do_repair.setEnabled(bool(plan.candidates) and not plan.errors)
    buttons.rejected.connect(dialog.reject)
    do_repair.clicked.connect(dialog.accept)
    buttons.button(QDialogButtonBox.StandardButton.Close).setDefault(True)
    layout.addWidget(buttons)
    dialog.resize(900, 620)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return
    if QMessageBox.question(window, "Bekreft reparasjon",
            "Jeg har kontrollert at foreldrenes tilgangspolicy skal arves. "
            "DACL-er sikkerhetskopieres til lokal AppData før endring. "
            "Dette endrer ikke eier eller filinnhold. Fortsette?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
        return
    if api.running or api.workspace().active_job_id != active:
        QMessageBox.warning(window, "Work-tilgang", "Jobb eller kjøringsstatus endret. Kontroller på nytt.")
        return
    journal = operation("Reparer Work-tilgang", lambda: repair(plan, backend, log_dir))
    if journal:
        QMessageBox.information(window, "Work-tilgang",
            f"Reparasjon og SHA-256-kontroll utført.\nJournal: {journal}\n\n"
            "Test lesing og pakking på kollegaens klient før overlevering. "
            "Denne kontrollen er ikke en ny validering av uttrekket.")
