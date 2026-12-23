"""A47: readable, paged metadata distribution and occurrence browsing."""
from __future__ import annotations

from .action_priority_v031_a20 import navigation as emphasize_navigation
from collections import Counter
import traceback

from PySide6.QtCore import Qt, QThread, Signal, Slot, QSignalBlocker
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QPlainTextEdit, QPushButton, QSplitter, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget)

from app import metadata_distribution_v027_a47 as data
from app.individual_analysis_v027_a46 import LEVELS
from app import metadata_reference_v027_a49 as references
from . import observed_assessments_v027_a50 as assessments


def _label(value, parent):
    label = QLabel(str(value),parent)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    return label


def _num(value):
    return f'{value:,}'.replace(',',' ')


def _value(state,value):
    if state == 'value':
        return value.replace('\n',' ↵ ').replace('\r',' ␍ ').replace('\t',' ⇥ ')
    if state == 'whitespace':
        return '(bare blanktegn: ' + repr(value[:80]) + ('…' if len(value)>80 else '') + ')'
    if state == 'nil' and value:
        return '(xsi:nil oppgitt) ' + value
    return {'empty':'(tom tekst)','whitespace':'(bare blanktegn)','nil':'(xsi:nil oppgitt)',
            'container':'(understruktur)','relation':'(underobjekt finnes)',
            'missing':'(ingen forekomst)'}.get(state,value)


def _short(text, limit=500):
    return text if len(text)<=limit else text[:limit]+'…'


class Table(QTreeWidget):
    def __init__(self, headers, widths, parent):
        super().__init__(parent)
        self._payloads = {}
        self.setHeaderLabels(headers)
        self.setRootIsDecorated(False)
        self.setAlternatingRowColors(True)
        self.setUniformRowHeights(True)
        self.setSortingEnabled(True)
        self.header().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.header().setStretchLastSection(True)
        for i,width in enumerate(widths): self.setColumnWidth(i,width)

    def clear(self):
        self._payloads.clear()
        super().clear()

    def fill(self, rows):
        # Native Qt item comparison with typed DisplayRole values. Do not
        # re-enter Python (or treeWidget/data virtual calls) during C++ sort.
        # Keep Python row payloads out of QVariant; only a local integer key
        # crosses the native item boundary. Clear signals cannot select a row
        # belonging to the previous page.
        sorting = self.isSortingEnabled()
        updates = self.updatesEnabled()
        with QSignalBlocker(self):
            self.setUpdatesEnabled(False)
            self.setSortingEnabled(False)
            try:
                self.clear()
                for key, (cells, payload) in enumerate(rows):
                    item = QTreeWidgetItem()
                    for col, value in enumerate(cells):
                        item.setData(col, Qt.ItemDataRole.DisplayRole,
                                     value if type(value) is int else str(value))
                        item.setToolTip(col, _short(str(value), 1500))
                    item.setData(0, Qt.ItemDataRole.UserRole, key)
                    self._payloads[key] = payload
                    self.addTopLevelItem(item)
            finally:
                self.setSortingEnabled(sorting)
                self.setUpdatesEnabled(updates)

    def selected(self):
        item = self.currentItem()
        if item is None:
            return None
        key = item.data(0, Qt.ItemDataRole.UserRole)
        return self._payloads.get(key)


class Paging(QWidget):
    changed = Signal(int)
    def __init__(self,parent):
        super().__init__(parent)
        row=QHBoxLayout(self); row.setContentsMargins(0,0,0,0)
        self.prev=QPushButton('← Forrige side',self); self.next=QPushButton('Neste side →',self)
        emphasize_navigation(self.prev,self.next)
        self.label=QLabel('',self)
        row.addWidget(self.prev); row.addWidget(self.label,1); row.addWidget(self.next)
        self.page=self.total=0
        self.prev.clicked.connect(lambda: self.changed.emit(self.page-1))
        self.next.clicked.connect(lambda: self.changed.emit(self.page+1))
        self.update_page(0,0)

    def update_page(self,page,total):
        self.page,self.total=page,total
        low=page*data.PAGE_SIZE+1 if total else 0
        high=min((page+1)*data.PAGE_SIZE,total)
        self.label.setText(f'{_num(low)}–{_num(high)} av {_num(total)}')
        self.prev.setEnabled(page>0); self.next.setEnabled(high<total)
        self.prev.setVisible(total>data.PAGE_SIZE); self.next.setVisible(total>data.PAGE_SIZE)


class Worker(QThread):
    progress = Signal(str)

    def __init__(self, task, parent):
        super().__init__(parent)
        self.task = task
        self.result = None
        self.error = None
        self.error_trace = ''

    def run(self):
        # Publish one completion, not two independently queued result/finished
        # events. The GUI consumes these attributes only after finished + wait.
        try:
            result = self.task(self.isInterruptionRequested, self.progress.emit)
            if not self.isInterruptionRequested():
                self.result = result
        except Exception as exc:
            if not self.isInterruptionRequested():
                self.error = str(exc) or type(exc).__name__
                self.error_trace = traceback.format_exc()


class MetadataDialog(QDialog):
    """All eight XML levels; physical document/PUID remains in existing view."""
    def __init__(self,snapshot,parent=None,*,kind='registrering',part_id='',initial_search='',initial_value=None,initial_field_path='',open_initial_occurrences=False,review_session=None,review_guard=None):
        super().__init__(parent,Qt.WindowType.Window)
        self.snapshot=snapshot; self.index=None; self.worker=None; self._done=None
        self.close_later=False; self.cancel_requested=False; self.field_id=None; self.group_result=None
        self._a48_preferred_field = None
        self._a32_preferred_value=initial_value
        self._a32_value=initial_value; self._a32_mid=initial_search
        self._a34_field_path=initial_field_path
        self._a34_auto=bool(open_initial_occurrences and initial_value is not None)
        self._a34_initial=(kind,part_id,initial_search)
        self._a34_exact_field_count=False
        self.review_session=review_session;self.review_guard=review_guard
        self.reference = None
        self.reference_error = ""
        self.setObjectName('dwm_metadata_observations_v027_a47')
        self.setWindowTitle('Metadata og verdier – '+str(snapshot.job_id))
        self.resize(1320,810); self.setMinimumSize(780,520)
        outer=QVBoxLayout(self)
        outer.addWidget(_label(str(snapshot.job_id)+' | '+str(getattr(snapshot,'job_name','') or '')+
                              ' | Observerte XML-verdier – ingen ny kontrollkjøring',self))
        bar=QHBoxLayout()
        bar.addWidget(QLabel('Nivå:',self)); self.level=QComboBox(self)
        for n,k in enumerate(data.KINDS,1): self.level.addItem(f'{n} {dict(LEVELS)[n]}',k)
        self.level.setCurrentIndex(max(0,self.level.findData(kind)))
        bar.addWidget(self.level,2); bar.addWidget(QLabel('Omfang:',self))
        self.scope=QComboBox(self); self.scope.addItem('Hele uttrekket','')
        parts=[p.get('archive_part') or {} for p in snapshot.parts]
        counts=Counter(p.get('system_id') for p in parts if p.get('system_id'))
        for p in parts:
            ident=p.get('system_id')
            if isinstance(ident,str) and ident and counts[ident]==1:
                self.scope.addItem(str(p.get('title') or 'Arkivdel')+' | '+ident,ident)
        if part_id:
            selected=self.scope.findData(part_id)
            if selected<0:
                self.scope.addItem('Valgt arkivdel – ikke entydig',part_id); selected=self.scope.count()-1
            self.scope.setCurrentIndex(selected)
        bar.addWidget(self.scope,3)
        self.reload=QPushButton('Last grunnlag',self); self.reload.clicked.connect(self._prepare); bar.addWidget(self.reload)
        self.cancel=QPushButton('Avbryt',self); self.cancel.clicked.connect(self._cancel); self.cancel.setEnabled(False); bar.addWidget(self.cancel)
        outer.addLayout(bar)
        self.status=_label('Leser og verifiserer valgt Work og Source…',self); outer.addWidget(self.status)
        tool=QHBoxLayout(); self.search=QLineEdit(self); self.search.setClearButtonEnabled(True)
        self.search.setText(initial_search)
        self.search.setPlaceholderText('Finn M-ID eller egenskap, f.eks. M053, journalstatus, avskrivning…')
        self.search_button=QPushButton('Søk',self); self.search_button.clicked.connect(self._new_fields)
        self.search.returnPressed.connect(self._new_fields)
        tool.addWidget(self.search,3); tool.addWidget(self.search_button)
        self.catalogue_button=QPushButton("Katalog / krav…",self)
        self.catalogue_button.clicked.connect(self._open_catalogue); self.catalogue_button.setEnabled(False)
        tool.addWidget(self.catalogue_button)
        self.layout_choice=QComboBox(self); self.layout_choice.addItem('Detaljer til høyre','right'); self.layout_choice.addItem('Detaljer under','below')
        tool.addWidget(QLabel('Visning:',self)); tool.addWidget(self.layout_choice)
        reset=QPushButton('Standardoppsett',self); tool.addWidget(reset)
        outer.addLayout(tool)
        self.split=QSplitter(self); self.split.setChildrenCollapsible(False)
        fields=QWidget(self.split); fl=QVBoxLayout(fields); fl.setContentsMargins(0,0,0,0)
        fl.addWidget(_label('1. Velg egenskap',fields))
        self.fields=Table(('M-ID','Egenskap','XML-felt','Forekomster','Eiere med felt','Eiere uten felt'),(75,200,210,90,100,100),fields)
        self.fields.sortByColumn(1,Qt.SortOrder.AscendingOrder)
        fl.addWidget(self.fields,1); self.field_pages=Paging(fields); fl.addWidget(self.field_pages)
        self.field_pages.changed.connect(self._load_fields)
        self.fields.currentItemChanged.connect(self._field_selected)
        values=QWidget(self.split); vl=QVBoxLayout(values); vl.setContentsMargins(0,0,0,0)
        self.value_heading=_label('2. Verdier – velg en egenskap',values); vl.addWidget(self.value_heading)
        self.values=Table(('Observert verdi','Tilstand','Forekomster','Eiere','Standardliste','Avleveringsliste','Faglig status','💬'),(245,105,85,70,110,115,170,95),values)
        self.values.sortByColumn(2,Qt.SortOrder.DescendingOrder)
        vl.addWidget(self.values,1); self.value_pages=Paging(values); vl.addWidget(self.value_pages)
        self.value_pages.changed.connect(self._load_groups)
        self.values.currentItemChanged.connect(self._value_selected)
        self.values.itemDoubleClicked.connect(self._open_occurrences)
        self.values.itemClicked.connect(self._a50_group_clicked)
        self.detail=QPlainTextEdit(values); self.detail.setReadOnly(True); self.detail.setMaximumHeight(150); vl.addWidget(self.detail)
        buttons=QHBoxLayout()
        self.occurrences=QPushButton('Vis forekomster…',values); self.occurrences.clicked.connect(self._open_occurrences); self.occurrences.setEnabled(False)
        self.missing=QPushButton('Vis eiere uten felt…',values); self.missing.clicked.connect(self._open_missing); self.missing.setEnabled(False)
        self.review_button=QPushButton('Faglige vurderinger…',values); self.review_button.setEnabled(False)
        self.review_button.clicked.connect(self._a50_group_review)
        buttons.addWidget(self.occurrences);
        self.reported_value=QPushButton('Vis rapportert verdi …',values); self.reported_value.setVisible(initial_value is not None); self.reported_value.setEnabled(False)
        self.reported_value.clicked.connect(self._open_reported_value); buttons.addWidget(self.reported_value)
        buttons.addWidget(self.missing); buttons.addWidget(self.review_button); vl.addLayout(buttons)
        self.split.addWidget(fields); self.split.addWidget(values); outer.addWidget(self.split,1)
        from .panel_orientation_v027_a47 import PanelOrientation
        self.panel_layout=PanelOrientation(self.split,self.layout_choice,reset,'metadata/a47',default='right')
        self.footer=_label('Eiere uten felt er en observasjon, ikke et normbrudd. En eier kan ha flere forekomster. '
                           'For fysiske filer og PUID, bruk Noark 5-kontroller.',self); outer.addWidget(self.footer)
        close=QPushButton('Lukk',self); close.clicked.connect(self.reject); outer.addWidget(close)
        self.level.currentIndexChanged.connect(self._new_fields); self.scope.currentIndexChanged.connect(self._new_fields)
        self._prepare()

    def _busy(self,busy):
        for w in (self.level,self.scope,self.reload,self.search,self.search_button,self.fields,self.values,self.field_pages,self.value_pages): w.setEnabled(not busy)
        self.cancel.setEnabled(busy)
        self.catalogue_button.setEnabled(not busy and self.reference is not None)
        self.occurrences.setEnabled(not busy and bool(self.values.selected()) and self.group_result is not None)
        self.reported_value.setEnabled(not busy and self._a32_exact_field())
        self.missing.setEnabled(not busy and bool(self.group_result and self.group_result['missing']))
        self.review_button.setEnabled(not busy and bool(self.values.selected()) and self.group_result is not None)

    def _run(self, task, done):
        if self.worker is not None:
            return
        self._busy(True)
        self.cancel_requested = False
        worker = Worker(task, self)
        self.worker = worker
        self._done = done
        worker.progress.connect(self._notice, Qt.ConnectionType.QueuedConnection)
        worker.finished.connect(self._finished, Qt.ConnectionType.QueuedConnection)
        worker.start()

    @Slot(str)
    def _notice(self, message):
        if self.sender() is self.worker and self.worker is not None and not self.worker.isInterruptionRequested():
            self.status.setText(message)

    @Slot()
    def _finished(self):
        worker = self.worker
        if worker is None or self.sender() is not worker:
            return
        # finished can precede native thread teardown. Keep a strong reference
        # and join before releasing it or starting the next query worker.
        worker.wait()
        done, self._done = self._done, None
        self.worker = None
        aborted = self.cancel_requested
        result, error, error_trace = worker.result, worker.error, worker.error_trace
        worker.deleteLater()
        self._busy(False)
        if self.close_later:
            super().reject()
            return
        if aborted:
            self.status.setText('Innlasting avbrutt. Velg Last grunnlag for å fortsette.')
            return
        if error is not None or result is None:
            self._error(error or 'Innlastingen ga ikke noe resultat.', error_trace)
            return
        try:
            if done is not None:
                done(result)
        except Exception as exc:
            # A presentation exception must be visible, not propagate through
            # a Qt callback and terminate the application.
            self._error('Kan ikke vise resultat: ' + (str(exc) or type(exc).__name__),
                        traceback.format_exc())

    def _error(self, message, error_trace=''):
        self._clear_fields()
        self.status.setText('Grunnlag utilgjengelig: ' + message)
        if error_trace:
            print(error_trace, end='')

    def _cancel(self):
        if self.worker:
            self.cancel_requested = True
            self.worker.requestInterruption()
            self.status.setText('Avbryter…')
            self.cancel.setEnabled(False)

    def _clear_groups(self):
        self.group_result=None
        with QSignalBlocker(self.values): self.values.clear()
        self.value_pages.update_page(0,0); self.detail.clear()
        self.value_heading.setText('2. Verdier – velg en egenskap')
        self.occurrences.setEnabled(False); self.missing.setEnabled(False); self.review_button.setEnabled(False); self.reported_value.setEnabled(False)

    def _clear_fields(self):
        self.field_id=None
        with QSignalBlocker(self.fields): self.fields.clear()
        self.field_pages.update_page(0,0); self._clear_groups()

    def _prepare(self,*_):
        if self.worker: return
        self.index=None; self.reference=None; self.reference_error=''; self._clear_fields()
        self.status.setText('Kontrollerer lagret kildeattest. Første åpning kan bygge en metadataindeks i Work…')
        def load(cancel,notice):
            if self.review_session is not None:
                from app.validation_workspace_v030_a1 import check_revision
                check_revision(self.review_session,cancel)
            index=data.prepare_index(self.snapshot,cancelled=cancel,
                   progress=lambda owners,facts: notice(f'Indekserer {_num(owners)} objekter og {_num(facts)} forekomster…'))
            if self.review_session is not None and index.binding.report_sha!=self.review_session.report_sha:
                raise ValueError('Metadataindeksen tilhører en annen rapportrevisjon.')
            notice('Leser versjonsspesifikke katalogreferanser…')
            try:
                reference=references.for_index(index,cancelled=cancel)
                return index,reference,''
            except (OSError,ValueError) as exc:
                data.cancel_check(cancel)
                return index,None,str(exc)
        self._run(load,self._prepared)

    def _prepared(self,result):
        index,self.reference,self.reference_error=result
        self.index=index
        self.catalogue_button.setEnabled(self.reference is not None)
        self.footer.setText(f'Lagret XML-grunnlag: Noark-versjon {index.binding.version or "ukjent"} fra A250. '
            f'{_num(index.owners)} objekter i indeksen. SHA-256 verifisert ved bygging; ingen ny kontroll eller faglig godkjenning. '
            + (f'{_num(index.ignored)} strukturtagger uten forventet eier er ikke egne objekter. ' if index.ignored else '') +
            'Eiere uten felt er ikke normbrudd. Kolonnesortering gjelder synlig side. Filer/PUID: eksisterende Noark 5-kontroller.' +
            (' M-ID: valgt XSD-versjon, eksakt feltsti.' if self.reference and self.reference.schema else
             ' M-ID-grunnlag utilgjengelig eller versjon ikke støttet: '+self.reference_error))
        self._load_fields(0)

    def _new_fields(self,*_):
        if (self.level.currentData(),str(self.scope.currentData() or ''),self.search.text())!=self._a34_initial:
            self._a34_auto=False;self._a34_field_path=''
        self._load_fields(0)

    def _load_fields(self,page=0):
        if self.worker or self.index is None: return
        selected=self.fields.selected()
        if selected is not None: self._a48_preferred_field=selected['id']
        self._clear_fields(); self.status.setText('Leser egenskaper i valgt omfang…')
        index,kind,part,needle=self.index,self.level.currentData(),str(self.scope.currentData() or ''),self.search.text().strip()
        reference=self.reference
        self._run(lambda cancel,_: data.field_page(index,kind,part,search=needle,page=page,cancelled=cancel,reference=reference), self._fields_loaded)

    def _fields_loaded(self,result):
        self.status.setText(f'{self.scope.currentText()} | {_num(result["owners"])} eierobjekter | {_num(result["total"])} egenskaper. '
                            + ('Velg en egenskap for å se verdiene.' if result['owners'] else 'Ingen eierobjekter i valgt omfang; dette er ikke en feltkontroll.'))
        self._a34_exact_field_count=result['total']==1
        with QSignalBlocker(self.fields):
            self.fields.fill(((r.get('metadata_id') or '—',r['label'],r['path'],r['occurrences'],r['present'],r['missing']),r) for r in result['rows'])
            for i in range(self.fields.topLevelItemCount()):
                item=self.fields.topLevelItem(i)
                payload=self.fields._payloads[item.data(0,Qt.ItemDataRole.UserRole)]
                state=payload.get('reference_state','unavailable')
                item.setToolTip(0,references.STATES.get(state,state))
            if self.fields.topLevelItemCount():
                preferred = self._a48_preferred_field
                items = [self.fields.topLevelItem(i) for i in range(self.fields.topLevelItemCount())]
                exact=[item for item in items if self._a34_field_path and
                       self.fields._payloads[item.data(0,Qt.ItemDataRole.UserRole)]['qualified_path']==self._a34_field_path]
                chosen = exact[0] if len(exact)==1 else next((item for item in items if self.fields._payloads[item.data(0, Qt.ItemDataRole.UserRole)]['id']==preferred),items[0])
                self._a34_exact_field_count=self._a34_exact_field_count or len(exact)==1
                self.fields.setCurrentItem(chosen)
        self.field_pages.update_page(result['page'],result['total'])
        if self.fields.currentItem() is not None:
            self._field_selected()

    def _field_selected(self,*_):
        if self.worker or self.index is None: return
        row=self.fields.selected()
        self.field_id=row['id'] if isinstance(row,dict) else None
        if self.field_id is not None: self._a48_preferred_field=self.field_id
        self._clear_groups()
        if self.field_id is not None: self._load_groups(0)

    def _load_groups(self,page=0,*,preserve=False):
        if self.worker or self.field_id is None or self.index is None: return
        selected=self.values.selected() if preserve else None
        self._a50_preferred_group=(selected['state'],selected['sample']) if selected else None
        self._clear_groups(); self.value_heading.setText('Leser verdifordeling…')
        index,kind,ident,part=self.index,self.level.currentData(),self.field_id,str(self.scope.currentData() or '')
        self._run(lambda cancel,_: assessments.group_page(data,index,kind,ident,part,page,cancel),self._groups_loaded)

    def _groups_loaded(self,result):
        self.group_result=result
        self.value_heading.setText(f'{result["label"]} – {_num(result["occurrences"])} forekomster hos {_num(result["present"])} av '
                                   f'{_num(result["owners"])} eiere. {_num(result["missing"])} eiere uten felt. '
                                   f'{_num(result["total"])} verdigrupper.')
        lookup=self._reference_lookup()
        with QSignalBlocker(self.values):
            self.values.fill(((_short(_value(r['state'],r['value'])),data.STATE_LABELS[r['state']],r['occurrences'],r['owners'],
                               *(self.reference.relations(lookup,r['state'],r['value'],r['value_length']==len(r['value'])) if self.reference else ('Ikke koblet','Ikke koblet')),r.get('status',''),r.get('badge','')),r) for r in result['rows'])
            wanted=self._a32_preferred_value
            if wanted is not None:
                self._a32_preferred_value=None
                for i in range(self.values.topLevelItemCount()):
                    item=self.values.topLevelItem(i)
                    row=self.values._payloads[item.data(0,Qt.ItemDataRole.UserRole)]
                    if row['value']==wanted and row['value_length']==len(wanted):
                        self.values.setCurrentItem(item);break
            preferred=getattr(self,'_a50_preferred_group',None)
            if preferred is not None:
                for i in range(self.values.topLevelItemCount()):
                    item=self.values.topLevelItem(i)
                    row=self.values._payloads[item.data(0,Qt.ItemDataRole.UserRole)]
                    if (row['state'],row['sample'])==preferred:
                        self.values.setCurrentItem(item); break
        self.value_pages.update_page(result['page'],result['total']); self.missing.setEnabled(result['missing']>0)
        if result.get('review_error'):
            self.value_heading.setText(self.value_heading.text()+' | Vurderinger utilgjengelige: '+result['review_error'])
        elif result.get('review_old'):
            self.value_heading.setText(self.value_heading.text()+f" | {result['review_old']} historiske/ikke verifiserte vurderinger")
        self.detail.setPlainText(self._field_reference_text()+'\n\nXML-felt: '+result['path']+'\nIngen verdi er automatisk vurdert som riktig eller feil. '
                                 'Manglende felt gjelder alle eiere på valgt nivå, også der feltet kan være irrelevant.')
        if self.values.currentItem() is not None: self._value_selected()
        self.reported_value.setEnabled(self._a32_exact_field() and self.worker is None)
        if self._a34_auto:
            self._a34_auto=False
            if self._a34_exact_field_count and self._a32_exact_field():
                self._open_reported_value()
            else:
                self.status.setText(self.status.text()+' · Velg eksakt felt før visning av rapportert verdi.')

    def _value_selected(self,*_):
        r=self.values.selected(); self.occurrences.setEnabled(bool(r) and self.worker is None)
        self.review_button.setEnabled(bool(r) and self.worker is None and self.group_result is not None)
        if not self.group_result: return
        if not r:
            self.detail.setPlainText(self._field_reference_text()); return
        lookup=self._reference_lookup()
        standard,delivery=self.reference.relations(lookup,r['state'],r['value'],r['value_length']==len(r['value'])) if self.reference else ('Ikke koblet','Ikke koblet')
        self.detail.setPlainText('Observert verdi: '+_short(_value(r['state'],r['value']),8000)+'\n'+
            f'{_num(r["occurrences"])} forekomster · {_num(r["owners"])} unike eierobjekter\n'+
            'XML-felt: '+self.group_result['path']+'\n'+
            ('Lang verdi er forkortet i visningen; eksakt verdi beholdes i indeksen.\n' if r['value_length']>len(r['value']) else '')+
            'Standardliste: '+standard+' · Avleveringsliste: '+delivery+' (listeoppslag, ikke kontrollutfall)\n'+
            self._field_reference_text()+'\nVelg Vis forekomster for eierens system-ID og XML-linje.')

    def _a50_group_clicked(self,item,column):
        if column==7 and self.values.selected() and self.values.selected().get('badge'):
            self._a50_group_review()

    def _a50_group_review(self,*_):
        row=self.values.selected()
        if self.worker or not row or self.group_result is None: return
        lookup=self._reference_lookup()
        if assessments.open_group(self,self.index,self.level.currentData(),self.field_id,str(self.scope.currentData() or ''),
                row['state'],row['sample'],lookup.identifier or ''):
            self._load_groups(self.value_pages.page,preserve=True)

    def _reference_lookup(self):
        if self.reference is not None and self.group_result:
            return self.reference.lookup(self.level.currentData(),self.group_result['qualified_path'])
        return references.Lookup('unavailable')

    def _field_reference_text(self):
        lookup=self._reference_lookup()
        if self.reference is None:
            return references.STATES['unavailable']+' '+self.reference_error
        return self.reference.field_detail(lookup)

    def _open_catalogue(self,*_):
        if self.worker or self.reference is None:
            return
        from .metadata_reference_v027_a49 import CatalogueDialog
        lookup=self._reference_lookup()
        from .window_layout_v030_a17 import exec_guided
        exec_guided(CatalogueDialog(self.reference,self,initial=lookup),'metadata_catalogue',owner=self)

    def _open_occurrences(self,*_):
        r=self.values.selected()
        if r and not self.worker and self.group_result: self._occurrences(r['state'],r['value'],r['sample'])

    def _open_missing(self,*_):
        if not self.worker and self.group_result and self.group_result['missing']: self._occurrences('missing','')

    def _a32_exact_field(self):
        return bool(self.group_result and self._a32_value is not None and self._a32_mid
                    and self._reference_lookup().identifier==self._a32_mid
                    and (not self._a34_field_path or (self.fields.selected() or {}).get('qualified_path')==self._a34_field_path))

    def _open_reported_value(self,*_):
        if not self.worker and self._a32_exact_field():
            v=self._a32_value; self._occurrences('empty' if not v else 'whitespace' if not v.strip() else 'value',v)

    def _occurrences(self,state,value,sample=None):
        dialog=OccurrencesDialog(self.index,self.level.currentData(),self.field_id,str(self.scope.currentData() or ''),
                          self.group_result,state,value,self,sample=sample)
        from .window_layout_v030_a17 import exec_guided
        exec_guided(dialog,'metadata_occurrences',owner=self)
        if dialog.a50_changed: self._load_groups(self.value_pages.page,preserve=True)

    def reject(self):
        if self.worker: self.close_later=True; self._cancel()
        else: super().reject()

    def closeEvent(self,event):
        if self.worker: self.close_later=True; self._cancel(); event.ignore()
        else: super().closeEvent(event)


class OccurrencesDialog(QDialog):
    """Page exact index rows, with explicit SHA-bound original XML inspection."""
    def __init__(self,index,kind,field_id,part_id,group,state,value,parent,*,sample=None):
        super().__init__(parent,Qt.WindowType.Window)
        self.index,self.kind,self.field_id,self.part_id=index,kind,field_id,part_id
        self.state,self.value,self.sample=state,value,sample; self.worker=None; self.close_later=False; self.cancel_requested=False
        self.total=0; self._target=0; self.a50_changed=False
        self.a50_metadata_id=''
        if getattr(parent,'reference',None) is not None:
            self.a50_metadata_id=parent.reference.lookup(kind,group['qualified_path']).identifier or ''
        self.setWindowTitle('Forekomster – '+group['label']); self.resize(1120,670)
        layout=QVBoxLayout(self)
        layout.addWidget(_label(group['label']+' | '+_short(_value(state,value),300),self))
        self.status=_label('Leser lagret indeks…',self); layout.addWidget(self.status)
        self.table=Table(('Eierens system-ID','Objektnr.','Eierlinje','Forekomstlinje','Type','Faglig status','💬'),(350,90,85,100,180,170,95),self)
        layout.addWidget(self.table,1); self.pages=Paging(self); self.pages.changed.connect(self._load); layout.addWidget(self.pages)
        layout.addWidget(_label('Kilde: arkivstruktur.xml | Linjer er fra de attesterte XML-bytene. '
                                'Flere forekomster kan ligge på samme linje. Objektnummer er internt i denne indeksen.',self))
        self.source=QPlainTextEdit(self); self.source.setReadOnly(True); self.source.setMaximumHeight(100); layout.addWidget(self.source)
        self.table.currentItemChanged.connect(self._selected)
        self.table.itemDoubleClicked.connect(self._open_object)
        self.table.itemClicked.connect(self._a50_owner_clicked)
        nav=QHBoxLayout(); self.occ_label=_label('',self); nav.addWidget(self.occ_label,1)
        self.occ_buttons=[]
        for label,command in (('Første forekomst','first'),('Forrige forekomst','prev'),('Neste forekomst','next'),('Siste forekomst','last')):
            b=QPushButton(label,self); b.clicked.connect(lambda _checked=False,k=command:self._navigate(k)); nav.addWidget(b); self.occ_buttons.append(b)
            emphasize_navigation(b)
        self.object_button=QPushButton('Vis arkivobjekt i kontekst …',self)
        self.object_button.clicked.connect(self._open_object);nav.addWidget(self.object_button)
        self.xml_button=QPushButton('Vis XML-linje…',self); self.xml_button.clicked.connect(self._open_xml); nav.addWidget(self.xml_button)
        layout.addLayout(nav)
        review_row=QHBoxLayout()
        self.owner_review=QPushButton('Vurder objekt…',self); self.owner_review.clicked.connect(self._a50_owner_review); review_row.addWidget(self.owner_review)
        self.group_review=QPushButton('Samlingsvurdering…',self); self.group_review.clicked.connect(self._a50_collection_review); review_row.addWidget(self.group_review)
        review_row.addStretch(1); layout.addLayout(review_row); self._nav_state()
        bar=QHBoxLayout(); self.cancel=QPushButton('Avbryt',self); self.cancel.clicked.connect(self._cancel); bar.addWidget(self.cancel)
        close=QPushButton('Lukk',self); close.clicked.connect(self.reject); bar.addWidget(close); layout.addLayout(bar)
        self._load(0)

    def _load(self, page, target=None):
        if self.worker:
            return
        self._target=page*data.PAGE_SIZE if target is None else target
        self.total=0
        self.table.clear()
        self.source.clear()
        self.pages.setEnabled(False)
        self._nav_state()
        self.cancel_requested = False
        self.cancel.setEnabled(True)
        self.status.setText('Leser forekomster…')
        worker = Worker(lambda c, _: assessments.occurrence_page(data,self.index,self.kind,self.field_id,self.part_id,
                        self.state,self.value,self.sample,page,c), self)
        self.worker = worker
        self._nav_state()
        worker.finished.connect(self._finished, Qt.ConnectionType.QueuedConnection)
        worker.start()

    @Slot()
    def _finished(self):
        worker = self.worker
        if worker is None or self.sender() is not worker:
            return
        worker.wait()
        self.worker = None
        r, error, error_trace = worker.result, worker.error, worker.error_trace
        worker.deleteLater()
        self.cancel.setEnabled(False)
        self.pages.setEnabled(True)
        if self.close_later:
            super().reject()
            return
        if self.cancel_requested:
            self.status.setText('Innlasting avbrutt.')
            return
        if error is not None or r is None:
            self.pages.update_page(0, 0)
            self.status.setText('Forekomster utilgjengelige: ' + (error or 'Ingen resultater mottatt.'))
            if error_trace:
                print(error_trace, end='')
            return
        try:
            self.total=r['total']
            rows=[dict(x,_ordinal=r['page']*data.PAGE_SIZE+i) for i,x in enumerate(r['rows'])]
            self.table.fill(((x['system_id'] or '(ikke entydig system-ID)', x['owner'], x['owner_line'],
                              '–' if self.state == 'missing' else x['line'], x['xsi_type'] or '–',x.get('status',''),x.get('badge','')), x)
                            for x in rows)
            self._select_ordinal(self._target)
            self.pages.update_page(r['page'], r['total'])
            self.status.setText(f'{_num(r["total"])} ' + ('eiere uten felt' if self.state == 'missing' else 'forekomster') +
                (' | Vurderinger utilgjengelige: '+r['review_error'] if r.get('review_error') else ''))
            self._nav_state()
        except Exception as exc:
            self.table.clear()
            self.pages.update_page(0, 0)
            self.status.setText('Kan ikke vise forekomster: ' + (str(exc) or type(exc).__name__))
            traceback.print_exc()

    def _selected(self,*_):
        r=self.table.selected()
        if r: self.source.setPlainText('System-ID: '+(r['system_id'] or '(ikke entydig)')+'\nXML-verdi: '+_short(_value(r['state'],r['value']),8000)+'\nSHA-256 (XML): '+self.index.binding.source_sha)
        else: self.source.clear()
        self._nav_state()

    def _nav_state(self):
        row=self.table.selected(); ordinal=row.get('_ordinal',-1) if row else -1
        if not hasattr(self,'occ_buttons'): return
        ready=not self.worker and ordinal>=0
        self.occ_label.setText(f'{_num(ordinal+1) if ready else 0} av {_num(self.total)}')
        for b,enabled in zip(self.occ_buttons,(ordinal>0,ordinal>0,ordinal+1<self.total,ordinal+1<self.total)):
            b.setEnabled(ready and enabled)
        self.xml_button.setEnabled(ready and bool(row.get('line') or row.get('owner_line')))
        self.object_button.setEnabled(ready and bool(row.get('owner_line') or row.get('system_id')))
        self.owner_review.setEnabled(ready)
        self.group_review.setEnabled(not self.worker and self.total>0)

    def _select_ordinal(self,ordinal):
        for i in range(self.table.topLevelItemCount()):
            item=self.table.topLevelItem(i)
            row=self.table._payloads[item.data(0,Qt.ItemDataRole.UserRole)]
            if row['_ordinal']==ordinal:
                self.table.setCurrentItem(item); return

    def _navigate(self,command):
        row=self.table.selected()
        if self.worker or not row or not self.total: return
        ordinal=row['_ordinal']
        target={'first':0,'prev':ordinal-1,'next':ordinal+1,'last':self.total-1}[command]
        if not 0<=target<self.total: return
        if target//data.PAGE_SIZE==self.pages.page: self._select_ordinal(target)
        else: self._load(target//data.PAGE_SIZE,target)

    def _a50_owner_clicked(self,item,column):
        if column==6 and self.table.selected() and self.table.selected().get('badge'):
            self._a50_owner_review()

    def _a50_owner_review(self,*_):
        row=self.table.selected()
        if self.worker or not row: return
        if assessments.open_owner(self,self.index,self.kind,row['owner'],self.a50_metadata_id):
            self.a50_changed=True; self._load(self.pages.page,row['_ordinal'])

    def _a50_collection_review(self,*_):
        if self.worker or not self.total: return
        if assessments.open_group(self,self.index,self.kind,self.field_id,self.part_id,self.state,self.sample,self.a50_metadata_id):
            self.a50_changed=True
            row=self.table.selected(); self._load(self.pages.page,row['_ordinal'] if row else None)

    def _open_object(self,*_):
        row=self.table.selected()
        if self.worker or not row:return
        parent=self.parentWidget()
        session=getattr(parent,'review_session',None)
        guard=getattr(parent,'review_guard',None)
        if session is None:
            # A47 is also embedded outside guided review. Reuse the same
            # object browser and exact metadata-index source binding.
            from .workshop_v027_a37 import ObjectBrowserV37
            cls=ObjectBrowserV37
            args=(parent.snapshot,self)
            kw={}
        else:
            from .structure_review_v031_a8 import ObjectBrowserA8
            from app.validation_workspace_v030_a1 import check_revision
            from .professional_review_v031_a6 import review_operation
            if not guard or not guard():
                QMessageBox.warning(self,'Objektinnsyn','Jobb eller Work er endret.');return
            try:review_operation(self,lambda c,p:(check_revision(session,c),True)[1],title='Objektinnsyn')
            except (OSError,ValueError,RuntimeError) as exc:
                QMessageBox.warning(self,'Objektinnsyn',str(exc));return
            cls=ObjectBrowserA8;args=(session,self);kw={'guard':guard}
        oid=str(row.get('system_id') or '')
        line=row.get('owner_line') or 0
        if len(oid)>240 or not (oid or line):
            QMessageBox.warning(self,'Objektinnsyn','Ingen brukbar objektidentitet eller eierlinje.');return
        if not self.index.binding.source_sha:
            QMessageBox.warning(self,'Objektinnsyn','Mangler verifisert XML-attest.');return
        try:
            view=cls(*args,initial_kind=self.kind,archive_part=self.part_id,
                     initial_native_id=oid,initial_source_line=line,
                     expected_source_sha=self.index.binding.source_sha,**kw)
            from .window_layout_v030_a17 import exec_guided
            exec_guided(view,'objects',owner=self)
            view.deleteLater()
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            QMessageBox.warning(self,'Objektinnsyn',str(exc))

    def _open_xml(self,*_):
        row=self.table.selected()
        if self.worker or not row: return
        line=row.get('owner_line') if self.state=='missing' else row.get('line')
        if not line: return
        from .detail_viewer_v027_a48 import open_source
        open_source(self,self.index.binding.work,self.index.binding.source_sha,line,
                    context='System-ID: '+str(row.get('system_id') or '(ikke entydig)')+' · '+
                    ('eierlinje, feltet mangler' if self.state=='missing' else 'forekomstlinje; flere elementer kan dele linjen'))

    def _cancel(self):
        if self.worker:
            self.cancel_requested = True
            self.worker.requestInterruption()
            self.cancel.setEnabled(False)

    def reject(self):
        if self.worker: self.close_later=True; self._cancel()
        else: super().reject()

    def closeEvent(self,event):
        if self.worker: self.close_later=True; self._cancel(); event.ignore()
        else: super().closeEvent(event)
