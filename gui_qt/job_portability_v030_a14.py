"""Visible access to drive compatibility and existing Work recovery."""
from pathlib import Path

from app.client_drive_mapping_v030_a14 import connect_previous_drive, drive_letter
from noark5_workflow.core.work_job_store import WorkJobStore


def _drive_preferences():
    from app.joblist_drive_preferences_v032_a19 import DrivePreferences
    from app.user_profile import user_data_dir
    return DrivePreferences(user_data_dir() / "joblist-drive-preferences")


def install_open_preflight(window):
    """Common API entrance covers startup, recent lists and both work modes."""
    api = getattr(window, "api", None)
    if not hasattr(api, "_joblist_open_preflight"):
        return
    from PySide6.QtWidgets import QMessageBox
    from app.joblist_drive_detection_v032_a14 import prepare_joblist_open
    from app.joblist_drive_preferences_v032_a19 import ONCE, REMEMBER

    def confirm(pairs):
        mappings = "\n".join(f"{old} → {current}" for old, current in pairs)
        box = QMessageBox(QMessageBox.Icon.Question, "Tidligere stasjon oppdaget",
            "Eksisterende Work-identitet er funnet på en annen stasjon:\n"
            + mappings + "\n\n"
            "Bekreft at dette er riktig disk. DWM bruker de faktiske stiene "
            "på den nye stasjonen. Ingen Windows-alias opprettes, og historiske "
            "resultatfiler omskrives ikke. Ingen ny kontroll startes.\n\n"
            "Du kan huske valget lokalt for denne jobblisten. Work-identiteten "
            "kontrolleres på nytt ved hver åpning.", parent=window)
        yes = box.addButton("Bekreft for denne åpningen", QMessageBox.ButtonRole.AcceptRole)
        remember = box.addButton("Husk stasjon for denne jobblisten", QMessageBox.ButtonRole.AcceptRole)
        no = box.addButton("Avbryt", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(no)
        from .window_layout_v030_a17 import exec_owned
        exec_owned(box)
        return REMEMBER if box.clickedButton() == remember else (ONCE if box.clickedButton() == yes else False)


    api._joblist_open_preflight = lambda path: prepare_joblist_open(
        path, confirm=confirm, preferences=_drive_preferences())
    from .work_access_auto_v032_a15 import install as install_access
    install_access(window, api)


def install(window):
    # Startup test doubles and reduced windows do not have the Work API.
    api = getattr(window, "api", None)
    if not callable(getattr(api, "recover_job_from_work", None)):
        return
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import (
        QFileDialog, QInputDialog, QMessageBox, QMenu, QPushButton, QToolButton,
    )

    def idle():
        from .index_windows_v030_a17 import blocked
        if blocked(window): return False
        if api.running or getattr(window, "_worker", None) is not None:
            QMessageBox.warning(window, "Jobbliste", "Vent til kjøringen er ferdig.")
            return False
        return True

    def refresh():
        active = api.workspace().active_job_id
        window._active_id = active
        if hasattr(window, "_v022_draft"):
            window._v022_draft = not bool(active)
            window._basic_job_id = active
            window._a2_pending_dirty = False
            window._a3_work_approval = None
        window._render_key = None
        if active and getattr(window, "_basic_active", False):
            window._load_basic_active_job()
        window._refresh(force=True)
        if hasattr(window, "_v022_refresh_selector"):
            window._v022_refresh_selector(force=True)
        if getattr(window, "_basic_active", False) and active:
            status = next((item.status for item in api.workspace().jobs if item.job_id == active), "")
            if status in ("Ferdig", "Fullført med avvik"):
                window._a2_set_step("overview")
            window._sync_basic_status()

    def pending_basic():
        if not getattr(window, "_basic_active", False):
            return False
        return bool(getattr(window, "_a2_pending_dirty", False) or
                    (getattr(window, "_v022_draft", False) and
                     (window.basic_source_path.text().strip() or
                      window.basic_work_path.text().strip())))

    def recover():
        if not idle():
            return
        if pending_basic():
            QMessageBox.warning(window, "Ulagret uttrekk",
                                "Lagre eller avslutt det pågående uttrekksoppsettet først.")
            return
        filename, _ = QFileDialog.getOpenFileName(
            window, "Velg eksisterende Work-jobb (job.json)", "",
            "DWM Work-jobb (job.json)")
        if not filename:
            return
        try:
            path = Path(filename)
            if path.name != "job.json":
                raise ValueError("Velg job.json fra den eksisterende DWM-arbeidsmappen.")
            job = WorkJobStore(path.parent).load()
            source = job.source_extraction or job.source_root
            if not source or not source.is_dir():
                raise ValueError("Source er ikke tilgjengelig: " + str(source) +
                                 "\nKoble til tidligere stasjon først.")
            if QMessageBox.question(
                    window, "Legg til eksisterende jobb",
                    f"{job.job_id} · {job.name}\nUID: {job.job_uid}\n"
                    f"Status: {job.status.value}\nSource: {source}\nWork: {path.parent}\n\n"
                    "Gjenbruk lagret jobb og historikk. Ingen ny kjøring. "
                    "Lagre jobblisten etterpå. Fortsette?") != QMessageBox.StandardButton.Yes:
                return
            view = api.recover_job_from_work(path, expected_uid=job.job_uid)
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(window, "Kunne ikke hente Work-jobb", str(exc))
            return
        refresh()
        QMessageBox.information(window, "Jobb hentet",
                                f"{view.job_id} er lagt til i aktiv jobbliste. "
                                "Lagre jobblisten som vanlig.")

    def remap():
        if not idle():
            return
        old, ok = QInputDialog.getText(window, "Tidligere stasjon",
                                      "Tidligere stasjonsbokstav (f.eks. F:):")
        if not ok:
            return
        new, ok = QInputDialog.getText(window, "Nåværende stasjon",
                                      "Nåværende stasjonsbokstav (f.eks. G:):")
        if not ok:
            return
        try:
            old, new = drive_letter(old), drive_letter(new)
            if QMessageBox.question(
                    window, "Bekreft klientmapping",
                    f"Gjør tidligere {old} tilgjengelig som en ekstra alias til {new}.\n\n"
                    "Bekreft at dette er samme disk eller nettverksområde med samme "
                    "mappestruktur. Ingen historiske stier omskrives. En opptatt "
                    "stasjonsbokstav erstattes aldri. Mappingen gjelder denne "
                    "Windows-økten. Fortsette?") != QMessageBox.StandardButton.Yes:
                return
            kind = connect_previous_drive(old, new)
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(window, "Kunne ikke koble til stasjon", str(exc))
            return
        current = api.workspace().job_list_path
        if current and not api.dirty and not pending_basic():
            if QMessageBox.question(
                    window, "Stasjon tilgjengelig",
                    f"{old} er tilgjengelig ({kind}). Åpne aktiv jobbliste på nytt?") == QMessageBox.StandardButton.Yes:
                try:
                    api.open_job_list(current)
                    refresh()
                except (OSError, ValueError, RuntimeError) as exc:
                    QMessageBox.warning(window, "Åpne jobbliste på nytt", str(exc))
                return
        QMessageBox.information(window, "Stasjon tilgjengelig",
                                f"{old} er tilgjengelig. Åpne eksisterende jobbliste, "
                                "eller hent en Work-jobb. Lagre eventuelle endringer først.")

    def work_access():
        if not idle() or pending_basic():
            if pending_basic():
                QMessageBox.warning(window, "Work-tilgang", "Avslutt ulagret uttrekksoppsett først.")
            return
        from .work_access_v032_a14 import open_work_access
        open_work_access(window, api)

    def forget_drive():
        if not idle():
            return
        current = api.workspace().job_list_path
        if not current:
            QMessageBox.information(window, "Husket stasjon", "Ingen jobbliste er åpen.")
            return
        try:
            removed = _drive_preferences().forget(current)
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(window, "Husket stasjon", str(exc))
            return
        QMessageBox.information(window, "Husket stasjon",
            "Valget er glemt. DWM spør ved neste åpning dersom stasjonen er flyttet."
            if removed else "Ingen husket stasjon for denne jobblisten.")

    menu = QMenu("Eksisterende jobber", window)
    action = menu.addAction("Koble til tidligere stasjon…")
    action.triggered.connect(remap)
    action = menu.addAction("Glem husket stasjon for jobblisten…")
    action.triggered.connect(forget_drive)
    action = menu.addAction("Hent jobb fra Work…")
    action.triggered.connect(recover)
    action = menu.addAction("Kontroller og reparer Work-tilgang…")
    action.triggered.connect(work_access)
    from .volume_registry_v030_a24 import open_registry
    action = menu.addAction("Diskregister…")
    action.triggered.connect(lambda: open_registry(window))
    def physical_workspace():
        from .verified_transfer_v030_a25 import open_workspace
        open_workspace(window)
    action = menu.addAction("Fysisk arbeidsområde / overføring…")
    action.triggered.connect(physical_workspace)
    # Advanced has a visible toolbar; Basic hides it, so also use its
    # always-visible header, not the selector that disappears on empty lists.
    toolbar_action = QAction("Eksisterende jobber…", window)
    toolbar_action.setMenu(menu)
    window._toolbar.addAction(toolbar_action)
    tool = window._toolbar.widgetForAction(toolbar_action)
    if isinstance(tool, QToolButton):
        tool.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
    if hasattr(window, "_a2_step_groups") and hasattr(window, "basic_new_control_button"):
        content = window._a2_step_groups["source"].parentWidget()
        header = content.layout().itemAt(0).layout()
        button = QPushButton("Eksisterende jobber…", content)
        button.setMenu(menu)
        header.insertWidget(header.indexOf(window.basic_new_control_button), button)
        window._a14_job_portability_button = button
    window._a14_job_portability_menu = menu
    window._a14_job_portability_action = toolbar_action
