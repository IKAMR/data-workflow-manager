"""One application-wide owner-relative policy for every DWM Qt modal dialog.

Keep normal/modal ownership, no global always-on-top, no monkeypatch of Qt
classes; independent nonmodal resource/work windows keep existing geometry.
"""
from __future__ import annotations
import weakref


def centered_frame(anchor, available, size):
    from .window_layout_v030_a17 import owned_position
    return owned_position(anchor, available, size)


def install_dialog_ownership(application):
    from PySide6.QtCore import QEvent, QObject, Qt, QTimer
    from PySide6.QtWidgets import QApplication, QDialog, QMessageBox, QInputDialog, QFileDialog, QWidget
    from .window_layout_v030_a17 import qt_valid
    if getattr(application,'_dwm_owned_dialog_filter',None) is not None:
        return application._dwm_owned_dialog_filter
    # Static QFileDialog convenience calls must also use an actual Qt dialog.
    # Native OS dialogs do not expose Qt frame positioning.
    application.setAttribute(Qt.ApplicationAttribute.AA_DontUseNativeDialogs,True)

    def rect(q):
        return (q.x(),q.y(),q.width(),q.height())

    def alive(ref):
        obj=ref() if ref is not None else None
        return obj if qt_valid(obj) and obj.isVisible() else None

    def descendant(child, parent):
        while qt_valid(child):
            if child is parent:return True
            child=child.parentWidget()
        return False

    class OwnershipFilter(QObject):
        def __init__(self,parent):
            super().__init__(parent)
            self.last_active=None

        def choose_owner(self,dialog):
            parent=dialog.parentWidget()
            declared=QWidget.window(parent) if qt_valid(parent) else None
            if not qt_valid(declared) or declared is dialog or not declared.isVisible():declared=None
            previous=alive(self.last_active)
            if previous is dialog:previous=None
            active=QApplication.activeWindow()
            if qt_valid(active) and active.isVisible() and active is not dialog:
                previous=active
            # Front-most modal descendant of the explicitly declared parent
            # is the real caller for nested confirmations.
            if declared and isinstance(previous,QDialog) and previous.isModal() and descendant(previous,declared):
                return previous
            return declared or previous

        def position(self,dialog,owner):
            if not qt_valid(dialog) or not qt_valid(owner) or not dialog.isVisible() or not owner.isVisible():return
            if dialog.isFullScreen() or dialog.isMaximized() or dialog.isMinimized():return
            screen=owner.screen() or QApplication.primaryScreen()
            if screen is None:return
            area=screen.availableGeometry()
            frame=dialog.frameGeometry()
            # Respect previously chosen size unless it cannot fit this screen.
            # Only shrink where actually needed; never resize the caller.
            w=max(1,area.width()-(frame.width()-dialog.width()))
            h=max(1,area.height()-(frame.height()-dialog.height()))
            if dialog.width()>w or dialog.height()>h:
                dialog.resize(min(dialog.width(),w),min(dialog.height(),h))
                frame=dialog.frameGeometry()
            x,y=centered_frame(rect(owner.frameGeometry()),rect(area),(frame.width(),frame.height()))
            # move() addresses the frame origin for a top-level QWidget.
            dialog.move(x,y)
            # Do not take focus back from another active app.
            if QApplication.activeWindow() is not None:
                dialog.raise_()
                dialog.activateWindow()

        def eventFilter(self,watched,event):
            kind=event.type()
            if kind==QEvent.Type.WindowActivate and hasattr(watched,'isWindow') and watched.isWindow():
                self.last_active=weakref.ref(watched)
            if not isinstance(watched,QDialog):
                return False
            # Qt convenience dialogs (message boxes etc.) normally enter exec
            # as application-modal. In the two-screen workflow, scope them to
            # their declared top-level owner before native Show.
            if kind==QEvent.Type.Polish and watched.parentWidget() is not None:
                if any(getattr(w,'_a35_review_window',None) is not None for w in QApplication.topLevelWidgets()):
                    if watched.windowModality()!=Qt.WindowModality.NonModal or isinstance(watched,(QMessageBox,QInputDialog,QFileDialog)):
                        watched.setWindowModality(Qt.WindowModality.WindowModal)
            # QDialog.exec/open set modal before Show. Nonmodal independent
            # index/resource windows must not be handled as modal dialogs.
            if kind==QEvent.Type.Show and (watched.isModal() or watched.windowModality()!=Qt.WindowModality.NonModal):
                if getattr(watched,'_dwm_a21_position_pending',False):return False
                owner=self.choose_owner(watched)
                if owner is None:return False  # no visible caller at startup
                watched._dwm_a21_owner=weakref.ref(owner)
                # Qt handles explicit QWidget parent relationships; for a
                # parentless dialog set native transient owner, not global flag.
                win=watched.windowHandle(); parent_win=owner.windowHandle()
                if watched.parentWidget() is not owner and win is not None and parent_win is not None:
                    win.setTransientParent(parent_win)
                watched._dwm_a21_position_pending=True
                timer=QTimer(watched);timer.setSingleShot(True)
                watched._dwm_a21_position_timer=timer
                dref=weakref.ref(watched);oref=weakref.ref(owner)
                def place():
                    dialog=alive(dref); caller=alive(oref)
                    if dialog is not None:
                        dialog._dwm_a21_position_pending=False
                        dialog._dwm_a21_position_timer=None
                        if caller is not None:self.position(dialog,caller)
                    if qt_valid(timer):timer.deleteLater()
                timer.timeout.connect(place);timer.start(0)
            elif kind==QEvent.Type.Hide:
                pending=getattr(watched,'_dwm_a21_position_timer',None)
                if qt_valid(pending):pending.stop();pending.deleteLater()
                watched._dwm_a21_position_timer=None
                watched._dwm_a21_position_pending=False
                oref=getattr(watched,'_dwm_a21_owner',None)
                owner=alive(oref)
                if owner is not None:
                    watched._dwm_a21_owner=None
                    timer=QTimer(owner);timer.setSingleShot(True)
                    def restore_focus():
                        caller=alive(oref)
                        active=QApplication.activeModalWidget()
                        if caller is not None and QApplication.activeWindow() is not None and (active is None or active is caller):
                            caller.raise_();caller.activateWindow()
                        if qt_valid(timer):timer.deleteLater()
                    timer.timeout.connect(restore_focus);timer.start(0)
            return False

    installed=OwnershipFilter(application)
    application.installEventFilter(installed)
    application._dwm_owned_dialog_filter=installed
    return installed
