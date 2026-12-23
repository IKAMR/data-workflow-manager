"""One fixed logical line, including when there is no current filename."""
from PySide6.QtCore import QEvent, Qt, QSize
from PySide6.QtWidgets import QLabel, QSizePolicy


class StableFileLine(QLabel):
    def __init__(self,parent=None):
        super().__init__(parent)
        self._path = ''
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setWordWrap(False)
        self.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._render()

    def set_path(self,path):
        value = str(path or '')
        if value != self._path:
            self._path = value
            self._render()

    def sizeHint(self):
        return QSize(0,self.fontMetrics().height()+4)

    def minimumSizeHint(self):
        return self.sizeHint()

    def _render(self):
        full = 'Aktuell fil: '+self._path if self._path else ''
        one_line = ' '.join(full.splitlines())
        visible = self.fontMetrics().elidedText(one_line,Qt.TextElideMode.ElideMiddle,
                                                max(0,self.contentsRect().width()-4))
        if self.text()!=visible:self.setText(visible)
        self.setToolTip(full)
        # The font/DPI is allowed to change height, the filename is not.
        h=self.sizeHint().height()
        if self.height()!=h or self.minimumHeight()!=h:self.setFixedHeight(h)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self._render()

    def changeEvent(self,event):
        super().changeEvent(event)
        if hasattr(self,'_path') and event.type() in (QEvent.Type.FontChange,QEvent.Type.StyleChange):
            self._render()
