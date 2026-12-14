"""Entry panel in the existing pinned validation window."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,
    QComboBox,QSplitter,QPlainTextEdit,QTableWidget,QTableWidgetItem,QAbstractItemView)
from app.analysis_overview_v030_a22 import build_overview,COUNT_KEYS
from app.validation_workspace_v030_a1 import LEVELS
from .table_widths_v030_a8 import TableWidths


def display(value):
    return 'Ukjent' if value is None or value=='' else str(value)


def span(p,key):
    item=next(y for y in p['years'] if y['key']==key)
    if item['state']=='observed':return item['first']+' – '+item['last']
    if item['state']=='no_dated_observations':return 'Ingen daterte'
    return None


def plain(text,parent):
    w=QLabel(text,parent);w.setTextFormat(Qt.TextFormat.PlainText);w.setWordWrap(True);return w


def table(headers,parent):
    w=QTableWidget(0,len(headers),parent);w.setHorizontalHeaderLabels(headers)
    w.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    w.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    w.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    w.verticalHeader().hide();return w


def fill(widget,rows):
    widget.setSortingEnabled(False);widget.clearContents();widget.setRowCount(len(rows))
    for i,(key,values) in enumerate(rows):
        for j,value in enumerate(values):
            item=QTableWidgetItem(display(value));item.setToolTip(display(value))
            if j==0:item.setData(Qt.ItemDataRole.UserRole,key)
            if type(value) is int:
                item.setData(Qt.ItemDataRole.DisplayRole,value)
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
            widget.setItem(i,j,item)
    widget.setSortingEnabled(True);widget.clearSelection()


def selected(widget):
    rows=widget.selectionModel().selectedRows()
    if len(rows)!=1:return None
    item=widget.item(rows[0].row(),0)
    return item.data(Qt.ItemDataRole.UserRole) if item else None


class OverviewPanel(QWidget):
    def __init__(self,owner):
        super().__init__(owner)
        self.owner=owner;self.model=None
        layout=QVBoxLayout(self)
        self.title=plain('Faglig inngangsoversikt – venter på grunnlag',self);layout.addWidget(self.title)
        self.priority=plain('',self);layout.addWidget(self.priority)
        actions=QHBoxLayout()
        self.next_action=QPushButton('Neste anbefalte handling',self);self.next_action.clicked.connect(self.go_next)
        actions.addWidget(self.next_action)
        self.coverage=QPushButton('Kontrolldekning og evidens…',self)
        self.coverage.clicked.connect(self.open_coverage);actions.addWidget(self.coverage)
        self.part_filter=QComboBox(self)
        for label,key in (('Alle arkivdeler',''),('Ikke entydig ID','identity'),
                          ('Uten direkte KS-vurdering','pending'),('Krever avklaring','clarify'),
                          ('Ukjent KS-grunnlag','unknown'),('Sperrede registreringer','blocked')):
            self.part_filter.addItem(label,key)
        self.part_filter.currentIndexChanged.connect(self.show_parts);actions.addWidget(self.part_filter,1)
        layout.addLayout(actions)
        split=QSplitter(Qt.Orientation.Vertical,self);layout.addWidget(split,1)
        self.levels=table(('Nivå','Antall / verdi','Feil','Advarsler','Merknad/info','Uavklart','A29 obs.','Grunnlag'),split)
        self.levels.cellDoubleClicked.connect(self.open_level)
        self.levels.itemSelectionChanged.connect(self.level_detail)
        self.parts=table(('Arkivdel','Medium','Deklarert fra','Deklarert til','Opprettet','Avsluttet',
                          'Obs. år – registrering','Obs. år – journalpost','Mapper','Registreringer','Journalposter','Dok.beskr.','Dok.obj.',
                          'Teknisk status','KS-funn','Direkte vurdert','Ikke vurdert','Avklaring','Faglige poster'),split)
        self.parts.cellDoubleClicked.connect(self.open_part)
        self.parts.itemSelectionChanged.connect(self.part_detail)
        self.detail=QPlainTextEdit(split);self.detail.setReadOnly(True)
        for w in (self.levels,self.parts,self.detail):split.addWidget(w)
        split.setStretchFactor(0,2);split.setStretchFactor(1,3);split.setStretchFactor(2,2)
        self.level_widths=TableWidths(self.levels);self.part_widths=TableWidths(self.parts)
        layout.addWidget(plain('KS-funn kan tilhøre flere nivåer; A29-observasjoner er separate. Dobbeltklikk nivå eller entydig arkivdel. Arkivdeltabellen sammenligner hele uttrekket; nivå og faglig fremdrift gjelder valgt omfang.',self))
        self.clear()

    def clear(self):
        self.model=None;self.title.setText('Faglig inngangsoversikt – grunnlag ikke klart')
        self.priority.clear();self.levels.setRowCount(0);self.parts.setRowCount(0);self.detail.clear()
        self.next_action.setEnabled(False);self.coverage.setEnabled(False)

    def refresh(self,session,rows,part_id):
        if session is None or session.snapshot is None or not rows:
            self.clear();return
        self.model=build_overview(session,rows,part_id)
        m=self.model;r=m['review'];period=m['metadata_period']
        scope=next((p['title'] for p in m['parts'] if p['part_id']==part_id),'Hele uttrekket')
        self.title.setText(f"{m['job_id']} · {m['job_name']} | System: {display(m['system']['system'])} | "
                           f"Systemversjon: {display(m['system']['system_version'])} | Noark-referanse: {display(m['version'])} | Omfang: {scope}\n"
                           f"Deklarert depotperiode: {display(period['start'])} – {display(period['end'])} | "
                           f"Teknisk kildestatus: {display(m['technical'])}\n"
                           f"KS-funn: {display(r['finding_count'])} | Direkte vurdert: {display(r['direct_reviewed_count'])} | "
                           f"Uten direkte vurdering: {display(r['direct_unreviewed_count'])} | Krever avklaring: {display(r['clarification_count'])} | "
                           f"Direkte sjekklistestatus: {display(r['checklist_direct_control_count'])} / {display(r['checklist_total'])}")
        self.priority.setText('\n'.join('• '+text for _,text in m['priorities'])+
                              ('\nKS-grunnlag: '+m['qa_error'] if m['qa_error'] else ''))
        fill(self.levels,[(r['level'],(f"{r['level']}. {LEVELS[r['level']]}",r['value'],r['errors'],r['warnings'],r['notes'],r['unresolved'],r['a29'] if r['level'] in (8,9) else '–',r['status'])) for r in m['levels']])
        self.level_widths.apply('a22_overview_levels')
        self.show_parts()
        self.next_action.setEnabled(True);self.coverage.setEnabled(True)

    def show_parts(self,*_):
        if not self.model:return
        mode=self.part_filter.currentData()
        def match(p):
            r=p['review']
            return (not mode or mode=='identity' and not p['part_id'] or mode=='pending' and bool(r['direct_unreviewed_count'])
                    or mode=='clarify' and bool(r['clarification_count']) or mode=='unknown' and r['direct_unreviewed_count'] is None
                    or mode=='blocked' and bool(r['blocked_record_count']))
        fill(self.parts,[(p['ordinal'],(p['title'],p['medium'],p['declared_start'],p['declared_end'],p['created'],p['closed'],
                    span(p,'registration'),span(p,'journal'),*(p['counts'][k] for k in COUNT_KEYS),p['technical'],*(p['review'][k] for k in ('finding_count','direct_reviewed_count',
                    'direct_unreviewed_count','clarification_count','professional_record_count')))) for p in self.model['parts'] if match(p)])
        self.part_widths.apply('a22_overview_parts');self.part_detail()

    def level_detail(self):
        n=selected(self.levels)
        row=next((r for r in (self.model or {}).get('levels',()) if r['level']==n),None)
        if row:
            self.detail.setPlainText(f"{LEVELS[n]}: {row['value']}\n{row['status']}\n"
                                     f"Kilde: {display(row['source'])}\nSHA-256: {display(row['sha256'])}")

    def part_detail(self):
        n=selected(self.parts)
        p=next((p for p in (self.model or {}).get('parts',()) if p['ordinal']==n),None)
        if p is None:self.detail.clear();return
        lines=[p['title'],'System-ID: '+display(p['part_id']),
               'Identitet: '+('Entydig i rapport' if p['part_id'] else 'Mangler / duplikat – ingen faglig kobling'),
               'Teknisk rapportstatus: '+display(p['technical']),'Observerte perioder (separate datoegenskaper):']
        for y in p['years']:
            text=display(y['first'])+' – '+display(y['last']) if y['state']=='observed' else 'Ingen daterte observasjoner' if y['state']=='no_dated_observations' else 'Ukjent'
            lines.append(y['label']+': '+text)
        lines.extend(['Samlingskoblet (ikke direkte vurdering): '+display(p['review']['collection_linked_count']),
                      'Kilde: '+p['source'],'SHA-256: '+p['sha256']])
        self.detail.setPlainText('\n'.join(lines))

    def open_part(self,*_):
        n=selected(self.parts)
        p=next((p for p in (self.model or {}).get('parts',()) if p['ordinal']==n),None)
        if p and p['part_id'] and self.owner.worker is None:
            i=self.owner.scope.findData(p['part_id'])
            if i>=0:self.owner.scope.setCurrentIndex(i)

    def open_level(self,*_):
        n=selected(self.levels)
        if type(n) is int and self.owner.worker is None:
            self.owner.select_measurement_level(n)

    def open_coverage(self):
        if self.model and self.owner.worker is None:
            from .control_coverage_v030_a21 import open_coverage
            open_coverage(self,self.owner.args[0])

    def go_next(self):
        if not self.model or self.owner.worker is not None:return
        key=self.model['priorities'][0][0]
        if key=='reload':self.owner.reload()
        elif key=='professional':self.owner.open_professional()
        else:self.owner.open_legacy(key)
