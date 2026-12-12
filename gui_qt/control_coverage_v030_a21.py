"""One run at a time, one evidence-linked control row, no approval action."""
from __future__ import annotations

import json
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView,QComboBox,QDialog,QHBoxLayout,QLabel,
    QLineEdit,QPlainTextEdit,QPushButton,QSplitter,QTableWidget,QTableWidgetItem,QVBoxLayout)
from app.control_coverage_v030_a21 import build_projection, summarize, STATES
from .portable_insight_v027_a52 import _run, _button
from .index_windows_v030_a17 import open_dialog

LABELS={'performed':'Utført','not_performed':'Ikke utført','not_applicable':'Ikke relevant',
        'aborted':'Avbrutt','failed':'Feilet','unknown':'Ukjent'}
HEADERS=('Test-ID','Metadata-ID','Delresultat','Utførelse','Kildestatus','Utfall','Faglig vurdering','Evidens')


def _plain(parent,text):
    widget=QLabel(text,parent);widget.setTextFormat(Qt.TextFormat.PlainText);widget.setWordWrap(True);return widget


class ControlCoverageDialog(QDialog):
    def __init__(self,work,projection,parent=None):
        super().__init__(parent)
        self.work=Path(work); self.projection=projection;self.rows=[]
        self.setWindowTitle('Faglig kontrolldekning – '+str(projection['extraction'].get('job_id') or 'Work'))
        self.resize(1150,760);self.setMinimumSize(650,440)
        outer=QVBoxLayout(self)
        outer.addWidget(_plain(self,'Velg én kjøring. Utførelsesstatus, rapportert utfall og faglig vurdering er separate. Katalogreferanse er ikke normativ dekning.'))
        filters=QHBoxLayout()
        filters.addWidget(QLabel('Kjøring:'))
        self.run=QComboBox(self)
        for r in projection['runs']: self.run.addItem(r['engine']+' · '+r['id'],r['id'])
        filters.addWidget(self.run,3)
        self.state=QComboBox(self);self.state.addItem('Alle utførelsesstatuser','')
        for state in STATES:self.state.addItem(LABELS[state],state)
        filters.addWidget(self.state,1)
        self.query=QLineEdit(self);self.query.setPlaceholderText('Test-ID, M-ID, navn, status…')
        filters.addWidget(self.query,1);outer.addLayout(filters)
        refs=QHBoxLayout();refs.addWidget(QLabel('Referanseversjon:'))
        self.version=QComboBox(self)
        self.version.addItem('Ukjent / ikke valgt','')
        for version in ('5.0','4.0','3.1'):self.version.addItem(version,version)
        refs.addWidget(self.version)
        self.field=QComboBox(self)
        for m in projection['field_reference']:self.field.addItem(m,m)
        refs.addWidget(self.field)
        _button(self,refs,'XSD / register (separat)',self.show_field)
        _button(self,refs,'Oppdater',self.reload)
        refs.addStretch(1);outer.addLayout(refs)
        self.summary=_plain(self,'');outer.addWidget(self.summary)
        self.issues=_plain(self,'');outer.addWidget(self.issues)
        splitter=QSplitter(Qt.Orientation.Vertical,self)
        self.table=QTableWidget(0,len(HEADERS),self); self.table.setHorizontalHeaderLabels(HEADERS)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSortingEnabled(True)
        self.table.verticalHeader().setVisible(False)
        splitter.addWidget(self.table)
        self.detail=QPlainTextEdit(self);self.detail.setReadOnly(True)
        splitter.addWidget(self.detail);splitter.setStretchFactor(0,3);splitter.setStretchFactor(1,2)
        outer.addWidget(splitter,1)
        controls=QHBoxLayout()
        self.open_evidence=_button(self,controls,'Åpne individuell evidens…',self.open_selected)
        controls.addStretch(1);_button(self,controls,'Lukk',self.reject);outer.addLayout(controls)
        self.run.currentIndexChanged.connect(self.populate);self.state.currentIndexChanged.connect(self.populate)
        self.query.textChanged.connect(self.populate);self.table.itemSelectionChanged.connect(self.show_selected)
        self.table.cellDoubleClicked.connect(lambda *_:self.open_selected())
        self.version.currentIndexChanged.connect(self.reload)
        from .table_widths_v030_a8 import TableWidths
        self.widths=TableWidths(self.table)
        self.populate()

    def reload(self):
        current=self.run.currentData()
        version=self.version.currentData() or None
        data=_run(self,'Leser kontrollgrunnlag',lambda c,p:build_projection(self.work,version,cancelled=c,progress=p))
        if data is None:
            # Never show old data under a newly selected reference version.
            self.version.blockSignals(True)
            self.version.setCurrentIndex(self.version.findData(self.projection['dimensions']['selected_reference_version'] or ''))
            self.version.blockSignals(False)
            self.projection={**self.projection,'observations':[],'runs':[],
                             'issues':['Oppdatering avbrutt eller feilet; tidligere resultater er skjult.']}
            self.run.blockSignals(True);self.run.clear();self.run.blockSignals(False)
            self.populate()
            return
        self.projection=data
        self.run.blockSignals(True);self.run.clear()
        for r in data['runs']:self.run.addItem(r['engine']+' · '+r['id'],r['id'])
        index=self.run.findData(current)
        if index>=0:self.run.setCurrentIndex(index)
        self.run.blockSignals(False);self.populate()

    def populate(self,*_):
        run=self.run.currentData()
        rows=[r for r in self.projection['observations'] if r['run']==run]
        totals=summarize(rows); q=self.query.text().casefold().strip(); state=self.state.currentData()
        self.rows=[r for r in rows if (not state or r['execution']==state) and (not q or q in
                    ' '.join([r['test_id'],r['name'],*r['metadata_ids'],str(r['source_status'] or '')]).casefold())]
        self.summary.setText(' · '.join([f'Viser {len(self.rows)} av {len(rows)}',
            'Katalog: '+str(totals['performed_catalog_entries'] if totals['performed_catalog_entries'] is not None else 'ukjent')
              +' / '+str(totals['catalog_denominator'] if totals['catalog_denominator'] is not None else 'ukjent'),
            *[f'{LABELS[k]}: {n}' for k,n in totals['execution'].items()]]))
        self.issues.setText(' | '.join(self.projection['issues'][:4]))
        self.issues.setToolTip('\n'.join(self.projection['issues']))
        self.table.setSortingEnabled(False);self.table.clearContents();self.table.setRowCount(len(self.rows))
        for i,r in enumerate(self.rows):
            values=(r['test_id'],', '.join(r['metadata_ids']),r['name'],LABELS[r['execution']],
                r['source_status'] or '—',{'measurement':'Måleverdier','reported_results':'Rapportert'}.get(r['outcome'],'—'),'Ikke koblet i denne visningen',(r['evidence'] or {}).get('work_relative_path','—'))
            for j,v in enumerate(values):
                item=QTableWidgetItem(str(v));item.setToolTip(str(v))
                if j==0:item.setData(Qt.ItemDataRole.UserRole,r['id'])
                self.table.setItem(i,j,item)
        self.table.setSortingEnabled(True);self.table.clearSelection();self.show_selected()
        self.widths.apply('a21_control_coverage')

    def selected(self):
        picked=self.table.selectionModel().selectedRows()
        if len(picked)!=1:return None
        item=self.table.item(picked[0].row(),0)
        return next((r for r in self.rows if item and r['id']==item.data(Qt.ItemDataRole.UserRole)),None)

    def show_selected(self):
        row=self.selected();self.open_evidence.setEnabled(bool(row and row['evidence']))
        self.detail.setPlainText(json.dumps(row,ensure_ascii=False,indent=2) if row else '')

    def show_field(self):
        version=self.projection['dimensions']['selected_reference_version']
        if not version:
            self.detail.setPlainText('Velg eksplisitt referanseversjon. Dette er ikke automatisk uttrekksidentifikasjon.');return
        self.detail.setPlainText(json.dumps(self.projection['field_reference'].get(self.field.currentData(),[]),ensure_ascii=False,indent=2))

    def open_selected(self):
        row=self.selected()
        if not row or not row['evidence']:return
        e=row['evidence']
        from .file_insight_v030_a20 import open_registered
        open_registered(self,self.work/e['work_relative_path'],root=self.work,expected=e['sha256'],
                        context=row['test_id']+' – kontrollbevis')


def open_coverage(parent,work):
    data=_run(parent,'Leser faglig kontrolldekning',lambda c,p:build_projection(work,cancelled=c,progress=p))
    if data is None:return
    dialog=ControlCoverageDialog(work,data,parent)
    open_dialog(dialog)
    dialog.deleteLater()
