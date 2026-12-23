"""A8: focused structure review with bounded evidence and existing annotation ledger."""
from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QComboBox,QPlainTextEdit,
    QMessageBox,QInputDialog,QDialogButtonBox,QSplitter,QHeaderView)
from app import structure_review_v031_a8 as model
from app import structure_assessment_v031_a19 as assessment
from .structure_assessment_v031_a19 import edit
from .validation_workspace_v030_a1 import Rows,button,label,LoadTask
from .workshop_v027_a37 import ObjectBrowserV37

from .window_layout_v030_a17 import exec_guided


def matrix_dialog(parent, result, version, scope):
    rows,issues=result
    d=QDialog(parent);d.setWindowTitle('Krav og kontrolldekning');d.resize(1190,730);d.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint,True);d.setSizeGripEnabled(True)
    l=QVBoxLayout(d)
    l.addWidget(label(f'Noark {version or "ukjent"} · {scope} · XSD-referanse og lagrede testutfall, ikke normativ godkjenning.',d))
    if issues:l.addWidget(label('Delvis kontrollgrunnlag: '+' · '.join(issues)[:1800],d))
    info=label('',d);l.addWidget(info)
    filters=QHBoxLayout();l.addLayout(filters)
    filt=QComboBox(d)
    for name,data in (('XSD-felt / kardinalitet','XSD'),('Verifiserte kravreferanser','Krav'),('Individuelle kontrollutfall','Test'),('Alle','')):
        filt.addItem(name,data)
    filters.addWidget(filt,1)
    split=QSplitter(Qt.Orientation.Vertical,d);l.addWidget(split,1)
    t=Rows(('Område','Felt / test-ID','Kravreferanse / test','Dokumentert status'),split)
    detail=QPlainTextEdit(split);detail.setReadOnly(True)
    split.addWidget(t);split.addWidget(detail);split.setSizes([440,130])
    split.setStretchFactor(0,4);split.setStretchFactor(1,1)
    counter=label('',d);l.addWidget(counter)
    def selection(*_):
        r=t.selected();detail.setPlainText(r['detail'] if r else '')
    def fill(*_):
        visible=[r for r in rows if not filt.currentData() or r['kind']==filt.currentData()]
        key=filt.currentData()
        info.setText({'XSD':'Skjemareferanse: hva feltet kan / må inneholde. Ikke koblet til individuelle testutfall.',
           'Krav':'Verifiserte kravreferanser. Ingen automatisk påstand om kravdekning.',
           'Test':'Lagrede individuelle kontrollutfall. Omfang og kilde fremgår av detaljene.',
           '':'Referanser og testutfall er uavhengige; samme rad innebærer ikke normativ godkjenning.'}[key])
        t.fill([((r['area'],r['identifier'],r['name'],
                  'Ikke koblet til testutfall' if r['kind']=='XSD' else r['result']),r) for r in visible])
        counter.setText(f'{len(visible)} av {len(rows)} rader');selection()
    for i in range(filt.count()):
        key=filt.itemData(i)
        filt.setItemText(i,filt.itemText(i)+f" ({sum(not key or r['kind']==key for r in rows)})")
    if any(r['kind']=='Test' and r['result']!=model.UNCHECKED for r in rows):filt.setCurrentIndex(2)
    elif not any(r['kind']=='XSD' for r in rows):filt.setCurrentIndex(2)
    filt.currentIndexChanged.connect(fill);t.currentItemChanged.connect(selection)
    for i,w in enumerate((155,260,410,230)):t.header().resizeSection(i,w)
    t.header().setSectionResizeMode(2,QHeaderView.ResizeMode.Stretch)
    button('Lukk',l,d,d.reject);fill();exec_guided(d,'review_requirements',owner=parent)


class ObjectBrowserA8(ObjectBrowserV37):
    def __init__(self,session,parent,*,guard,initial_kind='',archive_part='',initial_native_id='',initial_source_line=0,expected_source_sha=''):
        self.session=session;self.guard=guard
        super().__init__(session.snapshot,parent,initial_kind=initial_kind,archive_part=archive_part,initial_native_id=initial_native_id,initial_source_line=initial_source_line,expected_source_sha=expected_source_sha)
        self.review_button=button('Vurder objekt / egenskaper …',self.comment_button.parentWidget().layout(),
                                  self,self.open_review)
        self.xml_button=button('Les XML i kontekst …',self.comment_button.parentWidget().layout(),self,self.open_xml)
        self.document_button=button('Vis dokument (verifisert kopi) …',self.comment_button.parentWidget().layout(),self,self.open_document)
        self._buttons()

    def open_xml(self):
        obj=self._chosen()
        if not self.meta or not obj or not self.guard():return
        from .detail_viewer_v027_a48 import open_source
        open_source(self,self.session.snapshot.work,self.meta.get('source_sha256',''),obj['line'],
                    context=obj['kind']+' · '+str(obj.get('native_id') or 'System-ID ikke oppgitt'))

    def open_document(self):
        obj=self._chosen()
        if not self.meta or not obj or obj['kind']!='dokumentobjekt' or not self.guard():return
        from app import portable_insight_v027_a52 as access
        from app.insight_preparation_v027_a52 import bind_registered_source
        from app.validation_workspace_v030_a1 import check_revision
        from .portable_insight_v027_a52 import _run,show_verified_copy
        # A52 reads the same A37 full projection. Use this exact manifest and
        # ordinal, never a new search by a potentially repeated system-ID.
        manifest=self.meta['index_relative_path'].removesuffix('.sqlite')+'.json'
        def prepare(c,p):
            check_revision(self.session,c)
            ctx=access.open_context(self.session.snapshot.work,self.session.report_rel,manifest,cancelled=c,progress=p)
            if ctx.report.digest!=self.session.report_sha or ctx.source_sha256!=self.meta['source_sha256']:
                raise ValueError('Dokumentinnsyn har annet rapport- eller XML-grunnlag.')
            ctx,notice=bind_registered_source(ctx,cancelled=c,progress=p)
            if notice or ctx.source is None:raise ValueError(notice or 'Registrert Source er ikke tilgjengelig.')
            return ctx
        ctx=_run(self,'Verifiser dokumentgrunnlag',prepare)
        if ctx is None or not self.guard():return
        copy=_run(self,'Verifiser dokumentkopi',lambda c,p:access.prepare_document(ctx,obj['id'],cancelled=c,progress=p))
        if copy is not None:show_verified_copy(self,copy,ctx)

    def _buttons(self):
        super()._buttons()
        if hasattr(self,'document_button'):
            chosen=self._chosen()
            self.document_button.setEnabled(bool(self.meta and chosen and chosen['kind']=='dokumentobjekt' and not (self._worker and self._worker.isRunning())))
        if hasattr(self,'xml_button'):self.xml_button.setEnabled(bool(self.meta and self._chosen() and not (self._worker and self._worker.isRunning())))
        if hasattr(self,'review_button'):
            self.review_button.setEnabled(bool(self.meta and self._chosen()
                   and not (self._worker and self._worker.isRunning())))

    def open_review(self):
        if not self.meta or not self._chosen() or not self.guard():return
        try:
            d=ObjectReview(self,self.session,self.meta,self._chosen()['id'],self.guard)
            exec_guided(d,'review_object',owner=self);self._selected()
        except (OSError,ValueError,RuntimeError,KeyError) as exc:
            QMessageBox.warning(self,'Objektvurdering',str(exc))


class ObjectReview(QDialog):
    def __init__(self,parent,session,meta,object_id,guard):
        super().__init__(parent)
        self.session=session;self.meta=meta;self.guard=guard
        self.obj=model.objects.object_details(session.snapshot,meta,object_id)
        self.counts=None;self.worker=None;self.callback=None
        self.links=model.reference_observations(session,meta,self.obj)
        self.setWindowTitle('Faglig objektvurdering');self.resize(1150,730);self.setSizeGripEnabled(True)
        l=QVBoxLayout(self)
        l.addWidget(label(f"{self.obj['kind']} · {self.obj.get('xsi_type') or 'basistype'} · {self.obj['native_id']} · XML-linje {self.obj['line']}",self))
        self.status=label('Lagrede første feltverdier. Antall ikke kontrollert før eksplisitt XML-lesing.',self);l.addWidget(self.status)
        top=QHBoxLayout();l.addLayout(top)
        self.filter=QComboBox(self)
        for title,key in (('Alle egenskaper','all'),('Ikke vurdert','new'),('Med vurdering','reviewed'),('Krever avklaring','question')):
            self.filter.addItem(title,key)
        top.addWidget(self.filter,1)
        self.verify=button('Kontroller antall i valgt objekt …',top,self,self.verify_counts)
        self.evidence=button('Filgrunnlag …',top,self,lambda:self.verify_file(False))
        self.hash=button('Beregn hash for valgt fil …',top,self,lambda:self.verify_file(True))
        self.evidence.setVisible(self.obj['kind']=='dokumentobjekt');self.hash.setVisible(self.obj['kind']=='dokumentobjekt')
        self.t=Rows(('Egenskap','Lagret verdi','XSD antall','Faktisk antall','Observasjon','Vurdering'),self)
        l.addWidget(self.t,1)
        for i,w in enumerate((180,270,110,105,200,170)):self.t.header().resizeSection(i,w)
        self.detail=QPlainTextEdit(self);self.detail.setReadOnly(True);self.detail.setMaximumHeight(145);l.addWidget(self.detail)
        self.filter.currentIndexChanged.connect(self.fill);self.t.currentItemChanged.connect(self.selection)
        nav=QHBoxLayout();l.addLayout(nav)
        self.prev=button('← Forrige',nav,self,lambda:self.step(-1))
        self.next=button('Neste / hopp over →',nav,self,lambda:self.step(1))
        from .action_priority_v031_a20 import navigation as emphasize_navigation
        emphasize_navigation(self.prev,self.next)
        self.save=button('Vurder / lagre …',nav,self,lambda:self.review(False))
        self.save_next=button('Vurder / lagre og neste …',nav,self,lambda:self.review(True))
        from .action_priority_v031_a20 import emphasize
        emphasize(self.save_next,'primary')
        self.cancel=button('← Tilbake',nav,self,self.reject)
        emphasize_navigation(self.cancel)
        self.fill()

    def fill(self,*_):
        old=self.t.selected();key=old['key'] if old else None
        notes=model.annotations(self.session,self.meta,self.obj,history=True)
        self.rows=[]
        for r in model.property_rows(self.session.version,self.obj,self.counts):
            events=notes.get(model.target(self.meta,self.obj,r['key']),[])
            annotation=events[-1] if events else None
            state=annotation.get('annotation_type','') if annotation else ''
            f=self.filter.currentData()
            if f=='new' and state or f=='reviewed' and not state or f=='question' and state!='question':continue
            r.update(annotation=annotation,history=events)
            if r['key'] in self.links:r['detail']+='\n'+self.links[r['key']]
            self.rows.append(r)
        self.t.fill([((r['label'],r['value'],r['occurrence'],str(r['count']) if r['count'] is not None else '—',
                       r['result'],assessment.STATES.get(((r['annotation'] or {}).get('assessment') or {}).get('status'),model.STATES.get((r['annotation'] or {}).get('annotation_type'),'Ikke vurdert'))),r)
                     for r in self.rows])
        for i,r in enumerate(self.rows):
            if r['key']==key:self.t.setCurrentItem(self.t.topLevelItem(i));break
        self.selection()

    def selection(self,*_):
        r=self.t.selected();i=next((i for i,x in enumerate(self.rows) if x is r),-1)
        a=(r or {}).get('annotation') or {}
        self.detail.setPlainText((r or {}).get('detail','')+('\n'+a.get('created_at','')+' · '+a.get('text','') if a else ''))
        idle=self.worker is None
        self.prev.setEnabled(idle and i>0);self.next.setEnabled(idle and 0<=i<len(self.rows)-1)
        bound=self.meta.get('source_binding')=='work_sha256_verified'
        self.save.setEnabled(idle and bool(r) and bound);self.save_next.setEnabled(idle and bool(r) and bound)
        for w in (self.verify,self.evidence,self.hash):w.setEnabled(idle and bound)
        self.filter.setEnabled(idle);self.t.setEnabled(idle)

    def step(self,amount):
        r=self.t.selected()
        i=next((i for i,x in enumerate(self.rows) if x is r),-1)+amount
        if 0<=i<len(self.rows):self.t.setCurrentItem(self.t.topLevelItem(i))

    def review(self,advance):
        r=self.t.selected()
        if not r or not self.guard():return
        from app.identity_provider import LocalUserProfileIdentityProvider
        user=LocalUserProfileIdentityProvider().current_identity()
        if user is None:
            QMessageBox.information(self,'Brukerprofil','Registrer brukerprofil i Depotvurdering først.');return
        events=r['history']
        current=(events[-1].get('assessment') or {}).get('status','') if events else ''
        legacy={'note':'context_documented','question':'requires_clarification',
                'accepted_deviation':'acceptable_deviation','deviation':'follow_up'}
        current=legacy.get(current,current)
        values=edit(self,r['label'],r['value']+'\n'+r['detail'],events,initial_state=current)
        if values is None or not self.guard():return
        state,note=values
        try:
            i=self.rows.index(r)
            model.save(self.session,self.meta,self.obj,r['key'],assessment.TYPES[state],note,user,
                       state=state,expected_event=events[-1]['annotation_id'] if events else '')
            self.fill()
            if advance and self.rows:
                still=next((j for j,x in enumerate(self.rows) if x['key']==r['key']),None)
                index=min(len(self.rows)-1,i if still is None else still+1)
                self.t.setCurrentItem(self.t.topLevelItem(index))
        except (OSError,ValueError,RuntimeError,KeyError) as exc:
            QMessageBox.warning(self,'Vurdering',str(exc))

    def start(self,op,callback):
        if self.worker is not None or not self.guard():return
        self.callback=callback;self.worker=LoadTask(op,self)
        self.worker.progress.connect(self.status.setText,Qt.ConnectionType.QueuedConnection)
        self.worker.finished.connect(self.finished_task,Qt.ConnectionType.QueuedConnection)
        from .action_priority_v031_a20 import clear_priority
        clear_priority(self.cancel)
        self.cancel.setText('Avbryt lesing');self.selection();self.worker.start()

    @Slot()
    def finished_task(self):
        w=self.worker
        if w is None or self.sender() is not w:return
        w.wait();self.worker=None;self.cancel.setText('← Tilbake')
        from .action_priority_v031_a20 import navigation as emphasize_navigation
        emphasize_navigation(self.cancel)
        try:
            if w.cancelled or w.error:self.status.setText(w.error or 'Lesing avbrutt')
            else:self.callback(w.result)
        except (OSError,ValueError,RuntimeError,KeyError) as exc:self.status.setText(str(exc))
        finally:w.deleteLater();self.callback=None;self.selection()

    def verify_counts(self):
        if QMessageBox.question(self,'Kontroller antall','Les hele arkivstruktur.xml én gang for å verifisere dette objektets direkte forekomster? Ingen ny kontrollkjøring eller indeksendring.')!=QMessageBox.StandardButton.Yes:return
        self.status.setText('Verifiserer valgt objekt i arkivstruktur.xml …')
        def done(counts):
            self.counts=counts;self.status.setText('Direkte antall verifisert mot XML-hash. Valg, datatype, rekkefølge og full kravdekning er ikke kontrollert.');self.fill()
        self.start(lambda c,p:model.selected_counts(self.session,self.meta,self.obj,cancelled=c,progress=p),done)

    def verify_file(self,hash_file):
        self.status.setText('Leser valgt dokumentgrunnlag …')
        def done(rows):
            d=QDialog(self);d.setWindowTitle('Dokumentobjekt – deklarert og observert');d.resize(1000,420)
            l=QVBoxLayout(d);t=Rows(('Egenskap','Deklarert XML','Observert','Utfall'),d)
            t.fill([(r,r) for r in rows]);l.addWidget(t,1)
            button('Lukk',l,d,d.reject);exec_guided(d,'review_document_evidence',owner=self)
            self.status.setText('Dokumentgrunnlag lest – ikke en dokumentgodkjenning.')
        self.start(lambda c,p:model.document_evidence(self.session,self.meta,self.obj,verify_hash=hash_file,cancelled=c,progress=p),done)

    def reject(self):
        if self.worker is not None:
            self.worker.requestInterruption();self.status.setText('Avventer avbrutt lesing …');return
        super().reject()

    def closeEvent(self,event):
        if self.worker is not None:
            event.ignore();self.reject();return
        super().closeEvent(event)
