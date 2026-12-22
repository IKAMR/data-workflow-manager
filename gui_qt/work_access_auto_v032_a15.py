"""Read-only automatic access checks, scheduled once per open/provision."""
from pathlib import Path
import os
from queue import SimpleQueue, Empty
from threading import Thread


def install(window, api):
    if os.name != "nt":
        return
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QMessageBox
    from app.work_access_v032_a15 import audit, probe_target
    from app.work_access_v032_a14 import WindowsACL
    incoming, finished = SimpleQueue(), SimpleQueue()
    seen = set()
    busy = False
    warnings = []

    def notify(root, uid, reason):
        if root and uid:
            incoming.put((str(root), str(uid), reason))

    def worker(root, uid, reason):
        try:
            try:
                st = Path(root).stat()
                key = (uid, root, st.st_dev, st.st_ino)
            except OSError:
                key = (uid, root, None, None)
            full = reason in ("relocated", "recovered") or (reason == "open" and key not in seen)
            result = audit(root, full=full, uid=uid)
            if not result.issues and (result.complete or reason == "provision"):
                seen.add(key)
            extra = ""
            if reason == "provision":
                try:
                    probe_target(root)
                    backend = WindowsACL()
                    p = Path(root)
                    reasons = backend.inspect(p).reasons(backend.inspect(p.parent), True)
                    extra = "; ".join(reasons)
                except (OSError, ValueError, RuntimeError) as exc:
                    extra = "Kunne ikke verifisere opprettelsestilgang eller arv: " + str(exc)
            finished.put((root, uid, result.summary, bool(result.issues), extra))
        except Exception as exc:
            finished.put((root, uid, "Kontroll ikke utført", True, str(exc)))

    def tick():
        nonlocal busy
        try:
            root, uid, summary, issue, extra = finished.get_nowait()
            busy = False
            if any(j.job_uid == uid and j.effective_work_operations == root
                   for j in api.workspace().jobs):
                message = f"Work-tilgang: {summary}\n{root}"
                if extra:
                    message += "\n" + extra
                window._append_log(message)
                if issue or extra:
                    warnings.append((uid, root, message))
        except Empty:
            pass
        if (warnings and not api.running and getattr(window, "_worker", None) is None
                and QApplication.activeModalWidget() is None):
            uid, root, message = warnings.pop(0)
            if any(j.job_uid == uid and j.effective_work_operations == root
                   for j in api.workspace().jobs):
                QMessageBox.warning(window, "Work-tilgang", message +
                    "\n\nIngen rettigheter er endret. Se Eksisterende jobber → "
                    "Kontroller og reparer Work-tilgang… for detaljer.")
        if busy:
            return
        try:
            root, uid, reason = incoming.get_nowait()
        except Empty:
            return
        if not any(j.job_uid == uid and j.effective_work_operations == root
                   for j in api.workspace().jobs):
            return
        busy = True
        Thread(target=worker, args=(root, uid, reason), daemon=True).start()

    timer = QTimer(window)
    timer.setInterval(350)
    timer.timeout.connect(tick)
    timer.start()
    window._a15_access_timer = timer
    api._work_access_notify = notify
