"""Annual count visualization using the existing Qt bar painter."""
from types import SimpleNamespace
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QComboBox,QCheckBox,
    QLabel,QScrollArea,QTreeWidget,QTreeWidgetItem,QHeaderView,QSplitter,QGridLayout)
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
        bar.addStretch(1)
        series_grid=QGridLayout();layout.addLayout(series_grid)
        self.checks={}
        for i,(key,title) in enumerate(zip(METRICS,('Mapper','Registreringer','Journalposter','Dok.beskr.','Dok.obj.'))):
            check=QCheckBox(title,self);check.setChecked(True)
            self.checks[key]=check;series_grid.addWidget(check,i//3,i%3)
            check.toggled.connect(self.render)
        note=QLabel('Separate datofelt: opprettet, journaldato og dokumentobjektets forelderdato. '
                    '– = ikke dokumentert; 0 = lagret null. Sum gjelder registrerte år, ikke kontrollert total.',self)
        note.setWordWrap(True);layout.addWidget(note)
        self.sum_note=QLabel('',self);self.sum_note.setWordWrap(True)
        self.sum_note.setTextFormat(Qt.TextFormat.PlainText);layout.addWidget(self.sum_note)
        splitter=QSplitter(Qt.Orientation.Vertical,self);layout.addWidget(splitter,1)
        self.area=QScrollArea(splitter);self.area.setWidgetResizable(True)
        self.chart=YearBarChart();self.chart.metric_titles=dict(zip(METRICS,('Mapper (oppr.)','Reg. (oppr.)','Journal (dato)','Dok.beskr.','Dok.obj. (forelder)')));self.area.setWidget(self.chart)
        self.table=QTreeWidget(splitter);self.table.setRootIsDecorated(False)
        self.table.setAlternatingRowColors(True)
        self.table.setHeaderLabels(['År','Mapper','Registreringer','Journalposter','Dok.beskr.','Dok.obj.'])
        for i in range(6):self.table.header().setSectionResizeMode(i,QHeaderView.ResizeMode.ResizeToContents)
        splitter.addWidget(self.area);splitter.addWidget(self.table)
        self.mode.currentIndexChanged.connect(self.render)
        self.rows=();self.totals={}
        self.render()

    def set_rows(self,rows):
        rows=tuple(rows)
        self.rows,self.totals=annual_projection(rows)
        for i,(key,(_,label,_)) in enumerate(zip(METRICS,SERIES[:5]),1):
            matches=[r for r in rows if r.label==label]
            details=[label]
            if len(matches)==1:
                r=matches[0]
                details.extend(x for x in (r.status,r.source,'SHA-256: '+r.sha if r.sha else '') if x)
            tooltip='\n'.join(details)
            self.table.headerItem().setToolTip(i,tooltip)
            self.checks[key].setToolTip(tooltip)
        self.render()

    def render(self,*_):
        if not hasattr(self,'rows'):return
        keys=tuple(k for k,c in self.checks.items() if c.isChecked())
        self.chart.set_data(SimpleNamespace(rows=self.rows),keys)
        self.table.clear()
        def fmt(n):return '–' if n is None else f'{n:,}'.replace(',',' ')
        self.sum_note.setText(
            'Sum registrerte år: '+ ' · '.join(self.checks[k].text()+': '+fmt(self.totals.get(k)) for k in keys)
            if self.rows and keys else 'Ingen lagret årsfordeling for valgt omfang.' if not self.rows
            else 'Velg minst ett måltall.')
        if self.rows:
            self.table.addTopLevelItem(QTreeWidgetItem(['Sum registrerte år']+[fmt(self.totals.get(k)) for k in METRICS]))
        for row in self.rows:
            self.table.addTopLevelItem(QTreeWidgetItem([row['year']]+[fmt(row.get(k)) for k in METRICS]))
        for i,k in enumerate(METRICS,1):self.table.setColumnHidden(i,k not in keys)
        self.area.setVisible(self.mode.currentIndex()!=2)
        self.table.setVisible(self.mode.currentIndex()!=1)
