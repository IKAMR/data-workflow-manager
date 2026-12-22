"""Mandatory desktop registration using the existing user profile editor."""
from __future__ import annotations


def require_startup_registration(application) -> bool:
    from PySide6.QtWidgets import QDialog, QMessageBox
    from app.user_profile import require_registered_profile

    def register():
        # Import the shared editor only when the user actually needs it.
        from gui_qt.depot_review_v019_a2 import ReviewUserProfileDialog
        dialog = ReviewUserProfileDialog(startup=True)
        return dialog.exec_policy() == QDialog.DialogCode.Accepted

    # A parentless startup modal is the first window. Prevent its closure
    # from quitting Qt before the main window can be created.
    previous = application.quitOnLastWindowClosed()
    application.setQuitOnLastWindowClosed(False)
    try:
        return require_registered_profile(register)
    except (OSError, ValueError, RuntimeError) as exc:
        QMessageBox.critical(None, "DWM – Brukerregistrering",
                             "DWM kan ikke starte uten en gyldig brukerprofil.\n\n" + str(exc))
        return False
    finally:
        application.setQuitOnLastWindowClosed(previous)
