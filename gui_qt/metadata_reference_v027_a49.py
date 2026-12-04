"""Read-only, version-specific catalogue and requirement overview for Analyse."""
from __future__ import annotations

from PySide6.QtCore import Qt, QSignalBlocker
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPlainTextEdit, QPushButton, QSplitter, QTabWidget, QVBoxLayout, QWidget)

from app.metadata_reference_v027_a49 import ReferenceContext, VERSIONS
from .metadata_distribution_v027_a47 import Table, _label


class CatalogueDialog(QDialog):
    def __init__(self, reference, parent=None, *, initial=None):
        super().__init__(parent,Qt.WindowType.Window)
        self.job_reference=reference; self.reference=reference
        self.setWindowTitle('Noark 5 – metadatakatalog og krav')
        self.resize(1220,760); self.setMinimumSize(780,500)
        outer=QVBoxLayout(self)
        outer.addWidget(_label('Jobbens versjon fra A250: '+(reference.version or 'ukjent')+
            '. Andre versjoner er kun referanseoppslag. Ingen ny kontrollkjøring eller faglig godkjenning.',self))
        bar=QHBoxLayout(); bar.addWidget(QLabel('Referanseversjon:',self))
        self.version=QComboBox(self)
        if reference.version not in VERSIONS:
            self.version.addItem('Ukjent / ikke støttet',reference.version)
        for v in VERSIONS: self.version.addItem(v,v)
        self.version.setCurrentIndex(max(0,self.version.findData(reference.version)))
        bar.addWidget(self.version); self.search=QLineEdit(self); self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText('Søk M-ID, feltnavn, krav eller objekt…'); bar.addWidget(self.search,1)
        outer.addLayout(bar); self.status=_label('',self); outer.addWidget(self.status)
        self.tabs=QTabWidget(self); outer.addWidget(self.tabs,1)
        self.types,self.type_detail=self._page('XSD-metadatakatalog',('M-ID','XSD-type','Basetype','Strukturstier','Verdikoblinger'),(75,210,115,100,105))
        self.req,self.req_detail=self._page('Krav og kontrollkobling',('Kravreferanse','M-ID','Objekt','Dokumentert status'),(300,75,120,300))
        self.types.currentItemChanged.connect(self._show_type); self.req.currentItemChanged.connect(self._show_requirement)
        self.version.currentIndexChanged.connect(self._version_changed); self.search.textChanged.connect(self._fill)
        close=QPushButton('Lukk',self); close.clicked.connect(self.reject); outer.addWidget(close)
        if initial and initial.reference: self.search.setText(initial.identifier)
        self._fill()

    def _page(self,title,headers,widths):
        page=QWidget(self.tabs); layout=QVBoxLayout(page); split=QSplitter(Qt.Orientation.Horizontal,page)
        table=Table(headers,widths,split); table.sortByColumn(0,Qt.SortOrder.AscendingOrder)
        detail=QPlainTextEdit(split); detail.setReadOnly(True)
        split.addWidget(table); split.addWidget(detail); split.setSizes([550,650]); layout.addWidget(split)
        self.tabs.addTab(page,title); return table,detail

    def _version_changed(self,*_):
        v=self.version.currentData()
        try:
            self.reference=self.job_reference if v==self.job_reference.version else ReferenceContext(v)
        except (OSError,ValueError,KeyError,TypeError) as exc:
            self.reference=None
            QMessageBox.warning(self,'Kataloggrunnlag',str(exc))
        self._fill()

    def _fill(self,*_):
        ref=self.reference; needle=self.search.text().strip().casefold()
        self.type_detail.clear(); self.req_detail.clear()
        type_rows=[]; req_rows=[]
        if ref and ref.schema:
            for mid,name,base,facets in ref.schema.type_rows():
                paths=ref.schema.paths_for_type(name)
                if needle and needle not in (' '.join((mid,name,base,*(' '.join(x) for x in paths)))).casefold(): continue
                type_rows.append(((mid,name,base,len(paths),len(ref.links.get(mid+'_'+name,()))),(mid,name)))
            for ident,mid,subject,status,r in ref.requirement_rows():
                if not needle or needle in (' '.join((ident,mid,subject,status,str(r.get('normative_summary') or '')))).casefold():
                    req_rows.append(((ident,mid,subject,status),r))
        with QSignalBlocker(self.types),QSignalBlocker(self.req):
            self.types.fill(type_rows); self.req.fill(req_rows)
            for table in (self.types,self.req):
                if table.topLevelItemCount(): table.setCurrentItem(table.topLevelItem(0))
        if not ref or not ref.schema:
            self.status.setText('Ingen støttet katalog for valgt versjon. Ingen M-ID eller kravstatus utledet.')
        else:
            text=f'Noark 5 {ref.version}: {len(type_rows)} av {len(ref.schema.types)} M-merkede XSD-typer; '+ \
                f'{len(req_rows)} av {len(ref.requirements)} registrerte krav. Delvis normativ dekning, ikke en komplett kravrevisjon.'
            if ref is self.job_reference and ref.report_ref: text+=' Lagret testgrunnlag: '+ref.report_ref
            if ref.evidence_note: text+=' '+ref.evidence_note
            if ref.warnings: text+=' Ett eller flere referanseregistre er utilgjengelige; se detaljene.'
            self.status.setText(text)
        self._show_type(); self._show_requirement()

    def _show_type(self,*_):
        row=self.types.selected(); ref=self.reference
        if not row or not ref or not ref.schema: self.type_detail.clear(); return
        mid,name=row
        paths=ref.schema.paths_for_type(name)
        self.type_detail.setPlainText(ref.type_detail(mid,name)+'\n\nDeklarerte stier i arkivstruktur.xsd:\n'+
            ('\n'.join(owner+' / '+path for owner,path in paths) if paths else 'Ingen sti i denne arkivstrukturprojeksjonen. Typen kan tilhøre andre skjemaer.'))

    def _show_requirement(self,*_):
        r=self.req.selected(); ref=self.reference
        if not r or not ref:
            self.req_detail.setPlainText('Ingen krav registrert for dette utvalget. Det betyr ikke at standarden ikke har krav.'); return
        validation=r.get('extract_validation') or {}
        lines=[str(r.get('requirement_id') or ''),str(r.get('normative_summary') or ''),'',
               'ID-rolle: '+str(r.get('id_role') or 'ukjent'), 'Kildereferanse: '+str(r.get('source_id') or ''),
               'Kildeplassering: '+str(r.get('source_location') or ''), 'Verifikasjon: '+str(r.get('verification_status') or 'ukjent'),
               'Relevans: '+str(r.get('validation_relevance') or ''),
               'Begrunnelse: '+str(validation.get('reason') or 'Ikke dokumentert'),'',
               'Direkte testbart fra uttrekk: '+{True:'Ja',False:'Nei'}.get(validation.get('directly_testable_from_extract'),'Ikke dokumentert'),
               'Implementert som DWM-kontroll: '+{True:'Ja',False:'Nei'}.get(validation.get('implemented_as_dwm_control'),'Ikke dokumentert')]
        name=r.get('xml_field_name') or ''
        if name:
            lines+=['','Feltkandidater, ikke verifisert kravdekning: '+(', '.join(sorted(ref.candidates.get(name,()))) or 'Ingen')]
        lines+=['','Ingen automatisk godkjenning eller ny teststatus utledes fra kravregisteret.']
        self.req_detail.setPlainText('\n'.join(lines))
