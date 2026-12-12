"""Shared entry point for selected Work artifacts and operation logs."""
from pathlib import Path
from types import SimpleNamespace
from PySide6.QtWidgets import QMessageBox
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from app.context_log_v030_a18 import safe_path
from app import detail_viewer_v027_a48 as detail
from app import portable_insight_v027_a52 as access


def open_registered(parent, file, *, root=None, expected='', protected=(), context='Valgt evidensfil'):
    try:
        candidate=Path(file)
        if safe_path(candidate,directory=True) is not None:
            if root and not candidate.resolve().is_relative_to(Path(root).resolve()):
                raise ValueError('Mappen ligger utenfor valgt område')
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(candidate)))
            return
        path=safe_path(candidate)
        if path is None: raise ValueError('Filen er utilgjengelig eller en lenke')
        root=Path(root or path.parent).resolve(strict=True)
        relative=path.resolve().relative_to(root).as_posix()
        if detail.supported(path):
            from .detail_viewer_v027_a48 import open_ref
            open_ref(parent,detail.work_ref(root,relative,expected,label=context),protected=protected)
            return
        if path.suffix.lower() in access.BINARY_SUFFIXES:
            from app.file_insight_v030_a20 import copy_artifact
            from .portable_insight_v027_a52 import _run,show_verified_copy
            copy=_run(parent,'Kontroller resultatkopi',lambda c,p:copy_artifact(root,relative,expected,cancelled=c,progress=p))
            if copy is not None:
                show_verified_copy(parent,copy,SimpleNamespace(work=root,source_root=None,source_attested=False))
            return
        # Unknown binaries are never sent to shell/file associations. Full
        # properties and location are available without executing contents.
        from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QPlainTextEdit,QApplication
        from .portable_insight_v027_a52 import _button
        from .index_windows_v030_a17 import open_dialog
        dialog=QDialog(parent);dialog.setWindowTitle('Filegenskaper');dialog.resize(720,260)
        layout=QVBoxLayout(dialog);field=QPlainTextEdit(dialog);field.setReadOnly(True)
        field.setPlainText(f'{path}\n{path.stat().st_size:,} byte\nFiltypen har ingen støttet sikker forhåndsvisning. Ingen fil ble startet.')
        layout.addWidget(field);row=QHBoxLayout()
        _button(dialog,row,'Kopier sti',lambda:QApplication.clipboard().setText(str(path)))
        _button(dialog,row,'Åpne mappe',lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent))))
        _button(dialog,row,'Lukk',dialog.reject);layout.addLayout(row);open_dialog(dialog)
    except (OSError,ValueError,RuntimeError) as exc:
        QMessageBox.warning(parent,'Filinnsyn',str(exc))
