"""Annual count visualization using the existing Qt bar painter."""
from types import SimpleNamespace
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QComboBox,QCheckBox,
    QLabel,QScrollArea,QTreeWidget,QTreeWidgetItem,QHeaderView,QSplitter)
from app.combined_review_v031_a16 import annual_projection, METRICS
from app.review_context_v031_a15 import SERIES
from .result_center_v018_a13 import YearBarChart


class AnnualCounts(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        layout=QVBoxLayout(self);layout.setContentsMargins(0,0,0,0)
        bar=QHBoxLayout();layout.addLayout(bar)
        self.mode=QComboBox(self)
        self.mode.addItems(('Diagram + tabell','Diagram','Tabell'));bar.addWidget(self.mode)
        self.checks={}
        for key,title in zip(METRICS,('Mapper','Registreringer','Journalposter','Dok.beskr.','Dok.obj.')):
            check=QCheckBox(title,self);check.setChecked(True)
            self.checks[key]=check;bar.addWidget(check)
            check.toggled.connect(self.render)
        bar.addStretch(1)
        note=QLabel('Separate datofelt: opprettet, journaldato og dokumentobjektets forelderdato. '
                    '– = ikke dokumentert; 0 = lagret null. Sum gjelder registrerte år, ikke kontrollert total.',self)
        note.setWordWrap(True);layout.addWidget(note)
        splitter=QSplitter(Qt.Orientation.Vertical,self);layout.addWidget(splitter,1)
        self.area=QScrollArea(splitter);self.area.setWidgetResizable(True)
        self.chart=YearBarChart();self.chart.metric_titles=dict(zip(METRICS,('Mapper (oppr.)','Reg. (oppr.)','Journal (dato)','Dok.beskr.','Dok.obj. (forelder)')));self.area.setWidget(self.chart)
        self.table=QTreeWidget(splitter);self.table.setRootIsDecorated(False)
        self.table.setAlternatingRowColors(True)
        self.table.setHeaderLabels(['År']+[label for _,label,_ in SERIES[:5]])
        for i in range(6):self.table.header().setSectionResizeMode(i,QHeaderView.ResizeMode.ResizeToContents)
        splitter.addWidget(self.area);splitter.addWidget(self.table)
        self.mode.currentIndexChanged.connect(self.render)
        self.rows=();self.totals={}
        self.render()

    def set_rows(self,rows):
        self.rows,self.totals=annual_projection(rows)
        self.render()

    def render(self,*_):
        if not hasattr(self,'rows'):return
        keys=tuple(k for k,c in self.checks.items() if c.isChecked())
        self.chart.set_data(SimpleNamespace(rows=self.rows),keys)
        self.table.clear()
        def fmt(n):return '–' if n is None else f'{n:,}'.replace(',',' ')
        if self.rows:
            self.table.addTopLevelItem(QTreeWidgetItem(['Sum registrerte år']+[fmt(self.totals.get(k)) for k in METRICS]))
        for row in self.rows:
            self.table.addTopLevelItem(QTreeWidgetItem([row['year']]+[fmt(row.get(k)) for k in METRICS]))
        for i,k in enumerate(METRICS,1):self.table.setColumnHidden(i,k not in keys)
        self.area.setVisible(self.mode.currentIndex()!=2)
        self.table.setVisible(self.mode.currentIndex()!=1)
