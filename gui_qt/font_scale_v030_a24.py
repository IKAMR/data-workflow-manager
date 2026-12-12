"""Qt equivalent of the legacy SIARD-like A-/A+ FontRegistry.

One per-user offset, no job/project changes; original sizes are retained.
"""
from __future__ import annotations

import re
from weakref import WeakKeyDictionary

MIN_OFFSET,MAX_OFFSET=-3,8
KEY='appearance/global_font_offset'
_QSS_SIZE=re.compile(r'(\bfont-size\s*:\s*)(\d+(?:\.\d+)?)(px|pt)\b',re.IGNORECASE)


def clamp(value):
    try: return max(MIN_OFFSET,min(MAX_OFFSET,int(value)))
    except (TypeError,ValueError,OverflowError): return 0


def scale_size(size,offset):
    return max(min(8,size),size+clamp(offset))


def scale_stylesheet(css,offset):
    def replace(match):
        unit=match[3]
        delta=clamp(offset)*(4/3 if unit.lower()=='px' else 1)
        size=float(match[2])
        return f'{match[1]}{max(min(8,size),size+delta):g}{unit}'
    return _QSS_SIZE.sub(replace,css) if offset else css


def install(application,window):
    """Called after main-window construction; lazy imports keep headless tests safe."""
    if not hasattr(application,'allWidgets'):
        return
    from PySide6.QtCore import QObject,QEvent,Qt,QSettings,QTimer
    from PySide6.QtGui import QFont
    from PySide6.QtWidgets import QWidget,QAbstractItemView,QHeaderView,QPushButton
    if not isinstance(window,QWidget) or not hasattr(application,'allWidgets'):
        return
    if getattr(application,'_dwm_global_font_controller',None):
        return application._dwm_global_font_controller

    class Controller(QObject):
        def __init__(self):
            super().__init__(application)
            self.settings=QSettings()
            self.offset=0
            self.fonts=WeakKeyDictionary()
            self.styles=WeakKeyDictionary()
            self.base=QFont(application.font())
            self.app_css=application.styleSheet()
            self.applied_css=self.app_css
            self.busy=False
            self.pending=False
            self.controls=[]
            self.apply(clamp(self.settings.value(KEY,0)))
            application.installEventFilter(self)

        def eventFilter(self,obj,event):
            if self.busy: return False
            if event.type() in (QEvent.Type.KeyPress,QEvent.Type.ShortcutOverride):
                modifiers=event.modifiers()
                if modifiers & Qt.KeyboardModifier.ControlModifier and not modifiers & (
                        Qt.KeyboardModifier.AltModifier|Qt.KeyboardModifier.MetaModifier):
                    key=event.key()
                    if key in (Qt.Key.Key_Plus,Qt.Key.Key_Equal,Qt.Key.Key_Minus,Qt.Key.Key_0):
                        if event.type()==QEvent.Type.ShortcutOverride:
                            event.accept();return True
                        self.apply(0 if key==Qt.Key.Key_0 else self.offset+(-1 if key==Qt.Key.Key_Minus else 1))
                        return True
            if event.type() in (QEvent.Type.Show,QEvent.Type.StyleChange) and isinstance(obj,QWidget):
                if not self.pending:
                    self.pending=True
                    QTimer.singleShot(0,self.refresh)
            return False

        def refresh(self):
            self.pending=False
            self.apply(self.offset,persist=False)

        @staticmethod
        def sized(font,offset):
            f=QFont(font)
            if f.pointSizeF()>0: f.setPointSizeF(scale_size(f.pointSizeF(),offset))
            elif f.pixelSize()>0: f.setPixelSize(max(1,round(f.pixelSize()+offset*4/3)))
            return f

        def apply(self,offset,persist=True):
            if self.busy:return
            self.busy=True
            try:
                offset=clamp(offset)
                widgets=application.allWidgets()
                # Capture before propagation so inherited fonts never compound.
                for widget in widgets:
                    css=widget.styleSheet()
                    prev=self.styles.get(widget)
                    if css and (prev is None or css!=prev[1]):
                        self.styles[widget]=(css,css)
                    elif not css and prev is not None:
                        self.styles.pop(widget,None)
                    if widget.testAttribute(Qt.WidgetAttribute.WA_SetFont):
                        current=QFont(widget.font())
                        previous=self.fonts.get(widget)
                        if previous is None:
                            parent=widget.parentWidget()
                            inherited=parent.font() if parent is not None else application.font()
                            # Explicitly copying a parent font should inherit the global offset.
                            base=self.sized(current,-self.offset) if current==inherited else current
                            self.fonts[widget]=(base,current)
                        elif current!=previous[1] and not css:
                            # Locally changed text zoom stays a separate relative preference.
                            self.fonts[widget]=(self.sized(current,-self.offset),current)
                css=application.styleSheet()
                if css!=self.applied_css:self.app_css=css
                self.applied_css=scale_stylesheet(self.app_css,offset)
                if css!=self.applied_css:application.setStyleSheet(self.applied_css)
                desired=self.sized(self.base,offset)
                if application.font()!=desired:application.setFont(desired)
                for widget in widgets:
                    try:
                        css_pair=self.styles.get(widget)
                        if css_pair:
                            raw=css_pair[0];styled=scale_stylesheet(raw,offset)
                            if widget.styleSheet()!=styled:widget.setStyleSheet(styled)
                            self.styles[widget]=(raw,styled)
                        pair=self.fonts.get(widget)
                        if pair and not (css_pair and _QSS_SIZE.search(css_pair[0])):
                            f=self.sized(pair[0],offset)
                            if widget.font()!=f:widget.setFont(f)
                            self.fonts[widget]=(pair[0],QFont(widget.font()))
                        if isinstance(widget,QAbstractItemView):
                            # Preserve manual column widths; recompute row size/layout.
                            schedule=getattr(widget,'scheduleDelayedItemsLayout',None)
                            if callable(schedule):schedule()
                        widget.updateGeometry()
                    except RuntimeError:
                        # A widget can be destroyed during Qt propagation.
                        continue
                for widget,pair in list(self.fonts.items()):
                    try:self.fonts[widget]=(pair[0],QFont(widget.font()))
                    except RuntimeError:continue
                self.offset=offset
                for control in self.controls:
                    control.setToolTip(f'Global skriftstørrelse: {offset:+d} pt. Ctrl + / Ctrl - / Ctrl 0')
                if persist:
                    self.settings.setValue(KEY,offset);self.settings.sync()
            finally:self.busy=False

    controller=Controller()
    application._dwm_global_font_controller=controller
    for name,delta in (('A−',-1),('A+',1),('A0',0)):
        callback=lambda checked=False,d=delta:controller.apply(controller.offset+d if d else 0)
        if hasattr(window,'_toolbar'):
            action=window._toolbar.addAction(name);action.triggered.connect(callback)
            controller.controls.append(action)
        if hasattr(window,'_a2_step_groups') and hasattr(window,'basic_new_control_button'):
            header=window._a2_step_groups['source'].parentWidget().layout().itemAt(0).layout()
            button=QPushButton(name);button.clicked.connect(callback)
            header.insertWidget(header.indexOf(window.basic_new_control_button),button)
            controller.controls.append(button)
    controller.refresh()
    return controller
