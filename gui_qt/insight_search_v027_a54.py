"""Common source-aware search tab; all reads use existing A52/A53 services."""
from PySide6.QtCore import Qt, QByteArray
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QCheckBox,QComboBox,
    QLineEdit,QTableWidget,QTableWidgetItem,QPlainTextEdit,QSplitter,QAbstractItemView,
    QMessageBox,QInputDialog,QDialog,QGridLayout)
from app import insight_search_v027_a54 as search
from app import insight_preparation_v027_a52 as prep
from app import document_index_v027_a53 as docs
from app import portable_insight_v027_a52 as access
from app.index_policy_v027_a54 import current
from .detail_viewer_v027_a48 import plain, settings


class SearchPanel(QWidget):
    def __init__(self, host):
        super().__init__(host); self.host=host; self.basis=None; self.groups={}; self.rows=[]; self.active=None
        from .portable_insight_v027_a52 import _button
        layout=QVBoxLayout(self)
        layout.addWidget(plain('Velg hva du søker i. Objekter, XML-felt og dokumentfiler har ulike treff-enheter. Ingen treffsummer blandes.',self))
        self.checks={}; grid=QGridLayout(); self.labels={}
        for i,key in enumerate(search.SOURCES):
            box=QCheckBox(search.LABELS[key],self); box.setChecked(key in (search.OBJECTS,*prep.ROOTS))
            box.setObjectName('a54_source_'+key); self.checks[key]=box; grid.addWidget(box,i//3*2,i%3)
            label=plain('Ikke undersøkt',self); self.labels[key]=label; grid.addWidget(label,i//3*2+1,i%3)
            box.toggled.connect(self.invalidate_results)
        layout.addLayout(grid)
        row=QHBoxLayout(); self.refresh=_button(self,row,'Oppdater indeksstatus',lambda:self.load(documents=self.checks[search.DOCUMENTS].isChecked()))
        self.revision=_button(self,row,'Velg XML-revisjon…',self.choose_revision); self.revision.setEnabled(False)
        if host.live_selection is not None:
            _button(self,row,'Klargjør metadata…',self.metadata)
            _button(self,row,'Dokumentindeks / status…',self.documents)
        row.addStretch(); layout.addLayout(row)
        row=QHBoxLayout(); self.query=QLineEdit(self); self.query.setMaxLength(240); self.query.setClearButtonEnabled(True)
        self.query.setPlaceholderText('Søk i valgte kilder…'); self.query.setObjectName('a54_common_query'); row.addWidget(self.query,1)
        self.exact=QCheckBox('Eksakt verdi / ordfrase',self); row.addWidget(self.exact)
        self.find=_button(self,row,'Søk',self.run_search); layout.addLayout(row)
        self.query.returnPressed.connect(self.run_search); self.query.textChanged.connect(self.invalidate_results); self.exact.toggled.connect(self.invalidate_results)
        row=QHBoxLayout()
        self.part=QComboBox(self); self.part.addItem('Alle arkivdeler',0); row.addWidget(self.part,1)
        self.level=QComboBox(self); self.level.addItem('Alle objektnivåer','')
        for kind in access.KINDS: self.level.addItem(kind,kind)
        row.addWidget(self.level,1); layout.addLayout(row)
        self.part.currentIndexChanged.connect(self.invalidate_results); self.level.currentIndexChanged.connect(self.invalidate_results)
        try:
            for part in access.parts(host.ctx):
                self.part.addItem(part['title'] or part['native_id'] or str(part['id']),part['id'])
        except (OSError,ValueError,RuntimeError):
            self.part.setToolTip('Arkivdelene kunne ikke leses')
        layout.addWidget(plain('Arkivdel krever faktisk dokumentreferanse; nivå gjelder objektkilden. XML-felttreff uten eksakt kobling vises kun uten disse filtrene.',self))
        layout.addWidget(plain('Vanlig søk: delstreng i metadata; alle søkeord i dokumenttekst. Eksakt: hel XML-verdi eller dokumentordfrase (ikke globalt objektsøk).',self))
        self.summary=plain('Velg Oppdater indeksstatus eller Søk.',self); layout.addWidget(self.summary)
        row=QHBoxLayout(); self.group=QComboBox(self); row.addWidget(self.group,1); self.group.currentIndexChanged.connect(self.render)
        self.prev=_button(self,row,'Forrige side',lambda:self.page(-1)); self.next=_button(self,row,'Neste side',lambda:self.page(1)); layout.addLayout(row)
        from .action_priority_v031_a20 import navigation as emphasize_navigation
        emphasize_navigation(self.prev,self.next)
        self.split=QSplitter(Qt.Orientation.Vertical,self); self.split.setChildrenCollapsible(False)
        self.table=QTableWidget(0,7,self); self.table.setObjectName('a54_common_hits')
        self.table.setHorizontalHeaderLabels(('Kilde','Arkivdel','Saks-ID / nummer','Journalpost / ID','Tittel / felt','Treffutdrag','Kobling / fil'))
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setAlternatingRowColors(True); self.table.verticalHeader().hide()
        for i,w in enumerate((130,155,130,150,220,350,230)): self.table.setColumnWidth(i,w)
        self.split.addWidget(self.table); self.detail=QPlainTextEdit(self); self.detail.setReadOnly(True); self.split.addWidget(self.detail)
        self.split.setSizes([440,170]); layout.addWidget(self.split,1)
        saved=settings().value('insight/a54/search_split');
        if isinstance(saved,QByteArray): self.split.restoreState(saved)
        self.split.splitterMoved.connect(lambda *_:settings().setValue('insight/a54/search_split',self.split.saveState()))
        row=QHBoxLayout(); self.open_doc=_button(self,row,'Åpne dokument…',self.document)
        self.open_physical=_button(self,row,'Åpne fysisk fil…',self.physical)
        self.locate=_button(self,row,'Vis i arkivstruktur',self.navigate); self.xml=_button(self,row,'Vis XML-linje…',self.show_xml)
        self.text=_button(self,row,'Les indeksert tekst…',self.read_text); row.addStretch(); _button(self,row,'Lukk',host.reject); layout.addLayout(row)
        self.table.itemSelectionChanged.connect(self.select); self.table.cellDoubleClicked.connect(lambda *_:self.activate())
        self.invalidate_results()

    def invalidate_results(self,*_):
        self.groups={}; self.active=None; self.rows=[]; self.group.blockSignals(True); self.group.clear(); self.group.blockSignals(False)
        self.table.setRowCount(0); self.detail.clear(); self.summary.setText('Skriv søketekst og velg Søk.'); self.select()
        self.prev.hide(); self.next.hide()

    def invalidate(self):
        self.basis=None; self.revision.setEnabled(False); self.invalidate_results()
        for label in self.labels.values(): label.setText('Må oppdateres')

    def show_historical(self):
        # AccessDialog already verified its object context; no source or index
        # probing here. Historical projection must match this exact Work/report.
        from .index_windows_v030_a17 import root
        from app.index_execution_v027_a55 import A270,A280
        from app.index_observation_v030_a19 import display
        from .index_projection_v027_a55 import current_key
        from app.subjob_history_v018_a9 import format_run_timestamp
        owner=root(self); selection=self.host.live_selection
        self.labels[search.OBJECTS].setText('Objektgrunnlag tilgjengelig')
        if selection is None:
            self.labels[search.DOCUMENTS].setText('Dokumentfulltekst krever ordinær Work')
            return
        cache=getattr(owner,'_a55_index_cache',{})
        key=(str(selection.job_uid),str(selection.work))
        policy=current_key(owner)
        for op,keys in ((A270,prep.ROOTS),(A280,(search.DOCUMENTS,))):
            obs=cache.get((key,op))
            text='Ikke undersøkt – historikk mangler for valgt Work/rapport'
            if obs and obs.report_sha256==self.host.ctx.report.digest:
                from dataclasses import replace
                text=display(replace(obs,historical=True),policy)+' · '+format_run_timestamp(obs.checked_at)
            for source in keys:self.labels[source].setText(text)

    def load(self,*_,relative='',documents=False):
        from .portable_insight_v027_a52 import _run
        self.invalidate_results(); ctx=self.host.ctx
        def task(c,p):
            live=False
            if self.host.live_selection is not None and ctx.source is not None:
                registered,notice=prep.bind_registered_source(ctx,cancelled=c,progress=p)
                live=not notice and registered.source_root==ctx.source_root and registered.source==ctx.source
            return search.load_basis(ctx,live=live,metadata_relative=relative,limits=current() if live else None,cancelled=c,progress=p,documents=documents)
        self.basis=_run(self,'Les indeksstatus',task)
        if self.basis is None:
            for label in self.labels.values(): label.setText('Utilgjengelig / avbrutt')
            return False
        for key,cov in self.basis.coverage.items():
            n=cov.get('count'); self.labels[key].setText(cov['label']+(f' ({n:,})' if n is not None else ''))
        self.revision.setEnabled(len(self.basis.metadata_choices)>1)
        return True

    def choose_revision(self):
        if not self.basis: return
        choices=[x['relative'] for x in self.basis.metadata_choices]
        value,ok=QInputDialog.getItem(self,'Velg eksakt XML-indeksrevisjon','Manifest i Work:',choices,0,False)
        if ok: self.load(relative=value)

    def metadata(self):
        from .insight_preparation_v027_a52 import build_metadata_search
        build_metadata_search(self,self.host.ctx,self.host.live_selection); self.load()

    def documents(self):
        from .document_index_v027_a53 import open_context
        open_context(self,self.host.ctx,self.host.live_selection); self.load()

    def run_search(self):
        from .portable_insight_v027_a52 import _run
        query=self.query.text().strip(); sources=tuple(k for k,b in self.checks.items() if b.isChecked()); exact=self.exact.isChecked()
        part=int(self.part.currentData() or 0); kind=str(self.level.currentData() or '')
        if not query or not sources:
            self.summary.setText('Skriv søketekst og velg minst én kilde.'); return
        need_documents=search.DOCUMENTS in sources
        if self.basis is None or (need_documents and self.basis.coverage[search.DOCUMENTS]['state']=='deferred'):
            relative=self.basis.metadata.manifest.relative if self.basis and self.basis.metadata else ''
            if not self.load(relative=relative,documents=need_documents): return
        self.invalidate_results()
        result=_run(self,'Søk i valgte indekser',lambda c,p:search.search_all(self.basis,sources,query,exact=exact,part=part,kind=kind,cancelled=c,progress=p))
        if result is None: self.summary.setText('Søk avbrutt / utilgjengelig.'); return
        self.groups=result; self.active=(query,exact,part,kind); self.group.blockSignals(True)
        for key,g in result.items():
            title=search.LABELS[key]+': '+(f"{g['total']:,} {g['unit']}" if g['total'] is not None else g['coverage']['label'])
            self.group.addItem(title,key)
        self.group.blockSignals(False)
        self.summary.setText(' · '.join(search.LABELS[k]+': '+(str(g['total'])+' '+g['unit'] if g['total'] is not None else g['coverage']['label']) for k,g in result.items()))
        # Prefer the first nonempty source, not a missing or zero-hit group.
        chosen=next((k for k,g in result.items() if g['total']),next(iter(result)))
        self.group.setCurrentIndex(max(0,self.group.findData(chosen))); self.render()

    def render(self,*_):
        g=self.groups.get(self.group.currentData()); self.rows=[] if not g else g['rows']; self.table.blockSignals(True)
        self.table.setRowCount(len(self.rows))
        for i,r in enumerate(self.rows):
            values=(search.LABELS[r['source']],r.get('part',''),r.get('case',''),r.get('journal',''),r.get('title',''),r.get('snippet',''),r.get('link_status','')+' '+r.get('relative',''))
            for j,v in enumerate(values):
                item=QTableWidgetItem(str(v or '–')); item.setToolTip(str(v)); self.table.setItem(i,j,item)
        if self.rows: self.table.setCurrentCell(0,0); self.table.selectRow(0)
        self.table.blockSignals(False); self.select()
        self.prev.setVisible(bool(g and g['pages']>1)); self.next.setVisible(bool(g and g['pages']>1))
        self.prev.setEnabled(bool(g and g['page']>0)); self.next.setEnabled(bool(g and g['page']+1<g['pages']))

    def page(self,delta):
        from .portable_insight_v027_a52 import _run
        key=self.group.currentData(); g=self.groups.get(key)
        if not g or not self.active: return
        page=g['page']+delta
        if not 0<=page<g['pages']: return
        query,exact,part,kind=self.active
        result=_run(self,'Søk neste treffside',lambda c,p:search.search_source(self.basis,key,query,exact=exact,page=page,part=part,kind=kind,cancelled=c))
        if result is not None: self.groups[key]=result; self.render()

    def chosen(self):
        selected=self.table.selectionModel().selectedRows(0)
        i=selected[0].row() if len(selected)==1 else -1
        return self.rows[i] if 0<=i<len(self.rows) else None

    def select(self):
        r=self.chosen(); self.detail.clear(); source=r['source'] if r else ''
        context=r.get('contexts',()) if r else (); document=bool(r and (source==search.DOCUMENTS and context or source==search.OBJECTS and r.get('kind')=='dokumentobjekt'))
        self.open_doc.setEnabled(document and self.host.ctx.source is not None); self.open_physical.setEnabled(bool(r and source==search.DOCUMENTS and self.basis and self.basis.plan)); self.locate.setEnabled(bool(context))
        self.xml.setEnabled(bool(r and self.host.ctx.source is not None and (source in prep.ROOTS or context)))
        self.text.setEnabled(source==search.DOCUMENTS)
        if r:
            lines=[search.LABELS[source],r.get('relative',''),r.get('path',''),r.get('snippet',''),r.get('link_status','')]
            if r.get('line'): lines.append('XML-linje: '+str(r['line']))
            for obj in context:
                lines.append(' / '.join(str(obj.get(k) or '–') for k in ('part','case','journal','title'))+' · objekt #'+str(obj['object_id']))
            self.detail.setPlainText('\n'.join(x for x in lines if x))

    def object_id(self,verified=False):
        from .portable_insight_v027_a52 import _run
        r=self.chosen()
        if not r: return 0
        contexts=r.get('contexts',())
        if r['source']==search.DOCUMENTS and verified:
            found=_run(self,'Verifiser dokument og XML-referanser',lambda c,p:docs.linked_objects(self.basis.plan,r['id'],c))
            if found is None: return 0
            ids={x['id'] for x in found}; contexts=tuple(x for x in contexts if x['object_id'] in ids)
        if not contexts: return 0
        if len(contexts)==1: return contexts[0]['object_id']
        labels=[f"#{x['object_id']} · {x.get('part','')} · {x.get('case','')} · {x.get('title','')}" for x in contexts]
        value,ok=QInputDialog.getItem(self,'Flere dokumentreferanser','Velg eksakt objekt',labels,0,False)
        return contexts[labels.index(value)]['object_id'] if ok else 0

    def physical(self):
        r=self.chosen()
        if r and self.basis and self.basis.plan and r['source']==search.DOCUMENTS:
            from .document_index_v027_a53 import open_physical
            open_physical(self,self.basis.plan,r)

    def document(self):
        from .portable_insight_v027_a52 import show_document
        ident=self.object_id(verified=True)
        if ident: show_document(self,self.host.ctx,ident)

    def navigate(self):
        ident=self.object_id()
        if ident:
            try:
                self.host._push(access.locate(self.host.ctx,ident),ident); self.host.tabs.setCurrentWidget(self.host.hierarchy_tab)
            except (OSError,ValueError,RuntimeError) as exc: QMessageBox.warning(self,'Arkivstruktur',str(exc))

    def activate(self):
        if self.open_doc.isEnabled(): self.document()
        elif self.open_physical.isEnabled(): self.physical()
        elif self.locate.isEnabled(): self.navigate()
        elif self.xml.isEnabled(): self.show_xml()
        else: self.select()

    def show_xml(self):
        from .portable_insight_v027_a52 import open_ref
        r=self.chosen()
        if not r: return
        try:
            if r['source'] in prep.ROOTS:
                ref=prep.metadata_xml_ref(self.basis.metadata,r['source']); line=r['line']
            else:
                ident=self.object_id()
                if not ident: return
                obj=access.object_detail(self.host.ctx,ident); ref=self.host.ctx.xml_ref(); line=obj['line']
            open_ref(self,ref,line=line,context='Eksakt lagret kilde / XML-linje')
        except (OSError,ValueError,RuntimeError) as exc: QMessageBox.warning(self,'XML-innsyn',str(exc))

    def read_text(self):
        from .portable_insight_v027_a52 import _run,_button
        r=self.chosen()
        if not r or r['source']!=search.DOCUMENTS: return
        result=_run(self,'Les indeksert tekst',lambda c,p:docs.text_for_file(self.basis.plan,r['id'],c))
        if result is None: return
        dialog=QDialog(self); dialog.setWindowTitle('Indeksert tekst (ikke originalfil)'); dialog.resize(850,600)
        layout=QVBoxLayout(dialog); layout.addWidget(plain(result['relative'],dialog)); field=QPlainTextEdit(dialog); field.setReadOnly(True); field.setPlainText(result['text']); layout.addWidget(field,1)
        from .index_windows_v030_a17 import open_dialog
        _button(dialog,layout,'Lukk',dialog.reject); open_dialog(dialog)
