"""Shared two-pane preference: placement and ratios are local GUI settings."""
from PySide6.QtCore import Qt, QSettings, QSignalBlocker


class PanelOrientation:
    def __init__(self, splitter, combo, reset, key, *, default='below'):
        self.splitter,self.combo,self.key,self.default=splitter,combo,key,default
        self.settings=QSettings('IKAMR','Data Workflow Manager')
        self.active=''
        self.switching=False
        saved=str(self.settings.value(key+'/orientation',default))
        preferred=str(self.settings.value('detail_viewer/a48/orientation','last'))
        if preferred in ('below','right'):
            saved=preferred
        with QSignalBlocker(combo):
            pos=combo.findData(saved)
            combo.setCurrentIndex(pos if pos>=0 else combo.findData(default))
        self.switch()
        combo.currentIndexChanged.connect(self.switch)
        splitter.splitterMoved.connect(self.save)
        reset.clicked.connect(self.reset)

    def save(self,*_):
        if self.active and not self.switching:
            sizes=self.splitter.sizes()
            if len(sizes)==2 and min(sizes)>0:
                self.settings.setValue(self.key+'/sizes/'+self.active,sizes)

    def switch(self,*_):
        self.save()
        self.switching=True
        try:
            self.active=str(self.combo.currentData() or self.default)
            self.splitter.setOrientation(Qt.Orientation.Horizontal if self.active=='right' else Qt.Orientation.Vertical)
            self.settings.setValue(self.key+'/orientation',self.active)
            try:
                sizes=[int(x) for x in self.settings.value(self.key+'/sizes/'+self.active,[])]
            except (ValueError,TypeError):
                sizes=[]
            self.splitter.setSizes(sizes if len(sizes)==2 and min(sizes)>0 else [600,400])
        finally:
            self.switching=False

    def reset(self,*_):
        self.active=''
        for mode in ('below','right'):
            self.settings.remove(self.key+'/sizes/'+mode)
        with QSignalBlocker(self.combo):
            self.combo.setCurrentIndex(self.combo.findData(self.default))
        self.switch()
