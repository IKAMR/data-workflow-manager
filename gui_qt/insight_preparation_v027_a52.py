"""Ordinary job entry, explicit metadata afterwork and saved root-XML search.

The portable reader still has no mutable operational job or build action.
"""
from __future__ import annotations

from pathlib import Path
from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog,
    QFileDialog, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMessageBox,
    QPlainTextEdit, QPushButton, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from app import insight_preparation_v027_a52 as prep
from app import portable_insight_v027_a52 as access
from .detail_viewer_v027_a48 import plain, settings
from .index_windows_v030_a17 import open_dialog as open_index_dialog, allowed, active, bring_forward


def _button(parent, layout, title, callback):
    button = QPushButton(title, parent)
    # A search field handles Return itself. Never let QDialog promote
    # an unrelated action (Source selection, index build, close) to default.
    button.setAutoDefault(False)
    button.setDefault(False)
    button.clicked.connect(callback)
    layout.addWidget(button)
    return button


def _run(parent, title, task):
    from .portable_insight_v027_a52 import _run as run
    return run(parent, title, task)


def _idle(window, parent=None):
    if not allowed(parent or window):
        bring_forward(active(window)); return False
    from .navigation_v027_a45 import busy
    if busy(window):
        QMessageBox.information(window, 'Innsyn', 'Avslutt pågående kjøring før innsyn eller indeksklargjøring.')
        return False
    return True


def _selected(window):
    from .navigation_v027_a45 import selected
    return selected(window)


def _selection(window, job_id):
    if not job_id:
        raise access.AccessError('Velg en registrert jobb')
    if job_id in getattr(window.api, '_unavailable_work_ids', ()):
        raise access.AccessError('Valgt Work er frakoblet')
    view = window.api.job_details(job_id).job
    selection = prep.selection_from_view(view)
    refs = getattr(window.api, '_work_references', {})
    if refs:
        ref = refs.get(job_id)
        if ref is None or Path(ref).parent.resolve(strict=False) != selection.work.resolve(strict=False):
            raise access.AccessError('Work-identiteten stemmer ikke med valgt jobb')
    return selection


def _metric_text(object_metrics, metadata_metrics):
    def mib(n): return f'{n/1048576:.2f} MiB'
    lines=[]
    if object_metrics:
        m=object_metrics
        lines.append(f"Arkivstruktur (A37): {m['rows']:,} objekter · {mib(m['bytes'])} · {m['seconds']:.2f} s for denne åpningen/klargjøringen · " + ('gjenbrukt' if m.get('reused') else 'ny indeks'))
    if metadata_metrics:
        m=metadata_metrics
        timing=(f"gjenbrukt; oppslag/verifisering {m.get('lookup_seconds',0):.2f} s; opprinnelig bygging {m['seconds']:.2f} s" if m.get('reused') else f"klargjøring {m['seconds']:.2f} s")
        lines.append(f"Rot-XML: {m['rows']:,} metadatafelt · {mib(m['bytes'])} indeks / {mib(m['source_bytes'])} XML · {timing}")
    lines.append('Dokumentfulltekst: ikke lest / ikke indeksert.')
    return '\n'.join(lines)


def open_job(parent, selection):
    """Normal entry: current job's report and registered Source, no reimport."""
    from .portable_insight_v027_a52 import AccessDialog
    result = _run(parent,'Finn innsynsgrunnlag',lambda c,p: prep.prepare_job(selection,cancelled=c,progress=p))
    if result is None: return
    if result.context is None:
        if not result.can_build:
            QMessageBox.warning(parent,'Innsyn',result.message); return
        from .index_batch_v027_a54 import approve_one
        approved=approve_one(parent,selection,metadata=True)
        if approved is None: return
        selection=approved.selection
        from app.index_execution_v027_a55 import A270,run_afterwork
        from settings import load_config
        outcome=_run(parent,'Klargjør innsyn som etterarbeid',lambda c,p:run_afterwork(approved,A270,settings=load_config(),cancelled=c,progress=p))
        if outcome is None: return
        if not outcome.ok: QMessageBox.warning(parent,'Metadataindekser',outcome.message); return
        result=_run(parent,'Åpne klargjort innsyn',lambda c,p:prep.prepare_job(selection,cancelled=c,progress=p))
        if result is None or result.context is None: return
        QMessageBox.information(parent,'Metadataindekser',_metric_text(outcome.data.get('object_metrics'),outcome.data.get('metadata_metrics')))
    elif result.context.source is None:
        QMessageBox.information(parent,'Lagret innsyn',result.message+'\nViser lagret indeks uten dokumenttilgang.')
    open_index_dialog(AccessDialog(result.context,parent,live_selection=selection))


def open_registered_work(parent):
    work=QFileDialog.getExistingDirectory(parent,'Velg eksisterende arbeidsjobb (Work med job.json)',str(Path.home()))
    if not work: return
    reply=QMessageBox.question(parent,'Eksisterende arbeidsjobb',
        'Bruk jobbens registrerte Source og depotrapport. Ingen jobb importeres i den aktive jobblisten. '
        'Eventuell klargjøring skriver bare avledede indekser til valgt Work etter bekreftelse. '
        'For en bevart/flyttet kopi, velg heller «Åpne bevart innsynskopi». Fortsette?',
        QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
    if reply==QMessageBox.StandardButton.Yes:
        open_job(parent,prep.JobSelection(Path(work)))


def open_selector(window):
    """Both working modes and a standalone, explicit read-only alternative."""
    if not _idle(window): return
    from .portable_insight_v027_a52 import open_preserved
    dialog=QDialog(window); dialog.setWindowTitle('Innsyn'); dialog.resize(660,330)
    outer=QVBoxLayout(dialog)
    outer.addWidget(plain('Søk og les arkivinnhold fra en eksisterende jobb. Ingen ny Noark-kontroll.',dialog))
    combo=QComboBox(dialog); combo.addItem('Velg uttrekk i gjeldende jobbliste…','')
    views=window.api.workspace().jobs
    for view in views:
        combo.addItem(f'{view.job_id} · {view.name or view.job_id}',view.job_id)
    current=_selected(window)
    combo.setCurrentIndex(max(0,combo.findData(current or '')))
    if not current and len(views)==1: combo.setCurrentIndex(1)
    outer.addWidget(combo)
    route={'kind':'','job':''}
    def choose(kind):
        route.update(kind=kind,job=str(combo.currentData() or ''))
        if kind=='job' and not route['job']: return
        dialog.accept()
    button=_button(dialog,outer,'Åpne innsyn i valgt uttrekk',lambda: choose('job'))
    button.setEnabled(bool(combo.currentData())); combo.currentIndexChanged.connect(lambda *_: button.setEnabled(bool(combo.currentData())))
    _button(dialog,outer,'Indeksstatus og klargjøring…',lambda: choose('prepare')).setEnabled(bool(views))
    doc_button=_button(dialog,outer,'Dokumentindeksering / fulltekstsøk…',lambda: choose('documents'))
    doc_button.setEnabled(bool(combo.currentData()))
    combo.currentIndexChanged.connect(lambda *_: doc_button.setEnabled(bool(combo.currentData())))
    outer.addWidget(plain('Uten å åpne en jobbliste:',dialog))
    _button(dialog,outer,'Åpne eksisterende arbeidsjobb fra Work…',lambda: choose('work'))
    _button(dialog,outer,'Åpne bevart innsynskopi (portabelt, kun lesing)…',lambda: choose('preserved'))
    _button(dialog,outer,'Avbryt',dialog.reject)
    from app.resource_survey_v027_a59 import scope
    try:
        snapshot=scope(window.api)
    except (OSError, ValueError, RuntimeError, AttributeError) as exc:
        dialog.deleteLater()
        QMessageBox.warning(window,'Innsyn',str(exc)); return
    if open_index_dialog(dialog)!=QDialog.DialogCode.Accepted or not _idle(window): return
    try:
        if scope(window.api)!=snapshot:
            raise ValueError('Jobblisten ble endret. Velg uttrekk på nytt.')
        if route['kind']=='job': open_job(window,_selection(window,route['job']))
        elif route['kind']=='prepare': open_prepare(window,selected_ids=(route['job'],) if route['job'] else ())
        elif route['kind']=='documents':
            from .document_index_v027_a53 import open_selection
            open_selection(window,_selection(window,route['job']))
        elif route['kind']=='work': open_registered_work(window)
        elif route['kind']=='preserved': open_preserved(window)
    except (OSError,ValueError,RuntimeError,AttributeError) as exc:
        QMessageBox.warning(window,'Innsyn',str(exc))


class PreparationDialog(QDialog):
    """Opt-in post-processing of selected completed Work jobs, not a test runner."""
    def __init__(self,window,selected_ids=(),parent=None):
        super().__init__(parent or window); self.window=window
        self.setWindowTitle('Etterarbeid – klargjør metadataindekser til innsyn'); self.resize(860,560)
        outer=QVBoxLayout(self)
        outer.addWidget(plain('Velg uttrekk. Klargjøringen gjenbruker A37 når mulig og indekserer metadata i arkivstruktur.xml, '
            'loependeJournal.xml, offentligJournal.xml og endringslogg.xml når de finnes. '
            'Ingen ny kontroll, ingen endring av hovedjobb eller originalfiler.',self))
        outer.addWidget(plain('Dokumentfulltekst er en separat, valgfri jobb via Innsyn. Dokumenter leses ikke ved denne metadataindekseringen.',self))
        self.jobs=tuple(window.api.workspace().jobs)
        self.table=QTableWidget(len(self.jobs),3,self)
        self.table.setHorizontalHeaderLabels(('Velg','Uttrekk','Work'))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setColumnWidth(0,58); self.table.setColumnWidth(1,300); self.table.horizontalHeader().setStretchLastSection(True)
        ids=set(selected_ids)
        for i,view in enumerate(self.jobs):
            item=QTableWidgetItem(); item.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if view.job_id in ids else Qt.CheckState.Unchecked)
            self.table.setItem(i,0,item)
            self.table.setItem(i,1,QTableWidgetItem(f'{view.job_id} · {view.name or view.job_id}'))
            self.table.setItem(i,2,QTableWidgetItem(str(view.effective_work_operations or 'Work mangler')))
        self.split=QSplitter(Qt.Orientation.Vertical,self); self.split.setChildrenCollapsible(False)
        upper=QWidget(self.split); top=QVBoxLayout(upper); top.setContentsMargins(0,0,0,0)
        top.addWidget(self.table,1)
        row=QHBoxLayout()
        _button(self,row,'Velg alle',lambda: self._mark(True)); _button(self,row,'Fjern alle',lambda: self._mark(False))
        row.addStretch(1); self.go=_button(self,row,'Klargjør valgte metadataindekser',self._start); top.addLayout(row)
        self.split.addWidget(upper)
        self.result=QPlainTextEdit(self.split); self.result.setReadOnly(True); self.result.setPlaceholderText('Faktisk tidsbruk, indekserte felt og diskplass vises her etter klargjøring.'); self.split.addWidget(self.result)
        self.split.setStretchFactor(0,2); self.split.setStretchFactor(1,1); outer.addWidget(self.split,1)
        previous=settings().value('insight_preparation/a53/splitter')
        if isinstance(previous,QByteArray): self.split.restoreState(previous)
        _button(self,outer,'Lukk',self.reject)

    def done(self,result):
        settings().setValue('insight_preparation/a53/splitter',self.split.saveState())
        super().done(result)

    def _mark(self,value):
        for i in range(len(self.jobs)):
            self.table.item(i,0).setCheckState(Qt.CheckState.Checked if value else Qt.CheckState.Unchecked)

    def _start(self):
        if not _idle(self.window,self): return
        selected=[v.job_id for i,v in enumerate(self.jobs) if self.table.item(i,0).checkState()==Qt.CheckState.Checked]
        if not selected:
            QMessageBox.information(self,'Etterarbeid','Velg minst ett uttrekk.'); return
        try: selections=[_selection(self.window,jid) for jid in selected]
        except (OSError,ValueError,RuntimeError,AttributeError) as exc:
            QMessageBox.warning(self,'Etterarbeid',str(exc)); return
        answer=QMessageBox.question(self,'Klargjør metadataindekser',f'Bygg eller gjenbruk metadataindekser for {len(selections)} valgte uttrekk? '
            'Nye avledede indeksfiler kan kreve ekstra diskplass i Work. Ingen dokumentfulltekst.',
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
        if answer!=QMessageBox.StandardButton.Yes: return
        self.result.setPlainText('Klargjøring pågår…')
        completed=[]
        def task(cancelled,progress):
            for selection in selections:
                access._check(cancelled)
                try:
                    p=prep.prepare_job(selection,build=True,metadata=True,cancelled=cancelled,
                        progress=lambda text: progress(selection.job_id+' · '+text))
                    completed.append(selection.job_id+' · FULLFØRT\n'+_metric_text(p.object_metrics,p.metadata_metrics))
                except (OSError,ValueError,RuntimeError) as exc:
                    access._check(cancelled)
                    completed.append(selection.job_id+' · IKKE FULLFØRT\n'+str(exc))
            return tuple(completed)
        result=_run(self,'Klargjør metadataindekser',task)
        self.result.setPlainText('\n\n'.join(completed)+('\n\nAvbrutt eller feilet. Fullførte indekser beholdes.' if result is None else ''))


def open_prepare(window,selected_ids=None,parent=None):
    if not _idle(window,parent): return
    if selected_ids is None:
        ident=_selected(window); selected_ids=(ident,) if ident else ()
    from .index_batch_v027_a54 import IndexBatchDialog
    dialog=IndexBatchDialog(window,selected_ids,parent)
    open_index_dialog(dialog,started=dialog.initial_status)


class MetadataDialog(QDialog):
    def __init__(self,index,parent=None):
        super().__init__(parent); self.index=index; self.page=0; self.rows=[]; self.filters=None
        self.setWindowTitle('Søk i lagrede XML-metadata – skrivebeskyttet'); self.resize(1240,750)
        outer=QVBoxLayout(self)
        outer.addWidget(plain('Søker i lagrede skalarelementer og attributter i valgt rot-XML-revisjon. '
            'Ikke dokumentfulltekst, ikke normativ test. XML-tilgang krever samme kildebytes; '
            'journal/endringslogg er observert ved indeksering, ikke attestert mot tidligere kontroll.',self))
        summary=[]
        for src in index.sources:
            if src['state']=='missing': summary.append(prep.LABELS[src['key']]+': ikke funnet ved bygging')
            else: summary.append(f"{src['relative']}: {src['rows']:,} felt · {src['source_bytes']/1048576:.2f} MiB · {src.get('seconds',0):.2f} s")
        outer.addWidget(plain('\n'.join(summary)+'\n'+_metric_text(None,index.metrics),self))
        row=QHBoxLayout()
        self.file=QComboBox(self); self.file.addItem('Alle rot-XML-filer','')
        for src in index.sources:
            if src['state']=='observed': self.file.addItem(prep.LABELS[src['key']],src['key'])
        row.addWidget(self.file)
        self.field=QLineEdit(self); self.field.setMaxLength(240); self.field.setPlaceholderText('XML-feltnavn (valgfritt)'); row.addWidget(self.field,1)
        self.text=QLineEdit(self); self.text.setMaxLength(512); self.text.setClearButtonEnabled(True); self.text.setPlaceholderText('Søk i metadataverdier…'); row.addWidget(self.text,2)
        self.exact=QCheckBox('Eksakt verdi',self); row.addWidget(self.exact)
        _button(self,row,'Søk',self._search); outer.addLayout(row)
        self.text.returnPressed.connect(self._search); self.field.returnPressed.connect(self._search)
        self.status=plain('Velg filter og trykk Søk.',self); outer.addWidget(self.status)
        self.table=QTableWidget(0,5,self); self.table.setHorizontalHeaderLabels(('Kilde','XML-felt','Verdi (forhåndsvisning)','Linje','Feltsti (ikke XPath)'))
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); self.table.setAlternatingRowColors(True); self.table.verticalHeader().hide()
        from .window_layout_v030_a17 import fit_window, fit_table
        fit_window(self,'metadata_search',width=1350,height=720)
        fit_table(self.table,'metadata_search',flexible=2,compact=(0,1,3),numeric=(3,),limits={4:(200,420)})
        outer.addWidget(self.table,1)
        self.detail=QPlainTextEdit(self); self.detail.setReadOnly(True); self.detail.setMaximumHeight(115); outer.addWidget(self.detail)
        nav=QHBoxLayout(); self.prev=_button(self,nav,'« Forrige side',lambda:self._move(-1)); self.next=_button(self,nav,'Neste side »',lambda:self._move(1))
        from .action_priority_v031_a20 import navigation as emphasize_navigation
        emphasize_navigation(self.prev,self.next)
        nav.addStretch(1); self.xml=_button(self,nav,'Vis XML-linje…',self._xml); _button(self,nav,'Lukk',self.reject); outer.addLayout(nav)
        self.prev.setEnabled(False); self.next.setEnabled(False); self.xml.setEnabled(False)
        self.table.itemSelectionChanged.connect(self._selected); self.table.cellDoubleClicked.connect(lambda *_: self._xml())
        for signal in (self.file.currentIndexChanged,self.field.textChanged,self.text.textChanged,self.exact.toggled): signal.connect(self._dirty)

    def _dirty(self,*_):
        self.filters=None; self.rows=[]; self.table.setRowCount(0); self.detail.clear()
        self.prev.setEnabled(False); self.next.setEnabled(False); self.xml.setEnabled(False); self.status.setText('Filter endret – trykk Søk.')

    def _search(self):
        self.filters={'file':str(self.file.currentData() or ''),'field':self.field.text(),'text':self.text.text(),'exact':self.exact.isChecked()}
        self._load(0)

    def _move(self,delta):
        if self.filters is not None: self._load(max(0,self.page+delta))

    def _load(self,page):
        filters=dict(self.filters)
        result=_run(self,'Søk i rot-XML-indeks',lambda c,p:prep.search_metadata(self.index,**filters,page=page,cancelled=c))
        self.rows=[]; self.table.setRowCount(0); self.detail.clear(); self.xml.setEnabled(False)
        if result is None:
            self.filters=None; self.prev.setEnabled(False); self.next.setEnabled(False); self.status.setText('Søk avbrutt eller grunnlag utilgjengelig.'); return
        self.rows=result['rows']; self.page=result['page']; self.table.setRowCount(len(self.rows))
        for i,r in enumerate(self.rows):
            values=(prep.LABELS[r['file']],r['field'].rsplit('}',1)[-1],r['value']+(' [forkortet]' if r['value_length']>len(r['value']) else ''),r['line'],r['path'])
            for col,value in enumerate(values): self.table.setItem(i,col,QTableWidgetItem(str(value)))
        self.status.setText(f"{result['total']:,} treff · side {self.page+1 if result['pages'] else 0} av {result['pages']}")
        self.prev.setVisible(result['pages']>1); self.next.setVisible(result['pages']>1)
        self.prev.setEnabled(self.page>0); self.next.setEnabled(self.page+1<result['pages'])
        if self.rows: self.table.setCurrentCell(0,0); self.table.selectRow(0)
        self._selected()

    def _selected(self):
        i=self.table.currentRow(); r=self.rows[i] if 0<=i<len(self.rows) else None
        self.detail.setPlainText((r['path']+' · XML-linje '+str(r['line'])+'\n'+r['value']) if r else '')
        self.xml.setEnabled(bool(r and r['line'] and self.index.context.source))

    def _xml(self):
        if not self.xml.isEnabled(): return
        i=self.table.currentRow()
        if not 0<=i<len(self.rows): return
        r=self.rows[i]
        try:
            from .portable_insight_v027_a52 import open_ref
            open_ref(self,prep.metadata_xml_ref(self.index,r['file']),line=r['line'],context='Valgt lagret metadatarevisjon')
        except (OSError,ValueError,RuntimeError) as exc: QMessageBox.warning(self,'XML-innsyn',str(exc))


def open_metadata_search(parent,ctx,live_selection=None):
    choices=_run(parent,'Finn lagrede rot-XML-indekser',lambda c,p:prep.metadata_choices(ctx,c))
    if choices is None: return
    if not choices:
        if live_selection is not None and ctx.source is not None:
            answer=QMessageBox.question(parent,'Metadataindeks mangler','Klargjør rot-XML-indeksen i denne arbeidsjobben? '
                'Ingen dokumentfulltekst eller ny kontroll.',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
            if answer==QMessageBox.StandardButton.Yes:
                return build_metadata_search(parent,ctx,live_selection)
        else: QMessageBox.information(parent,'Metadataindeks mangler','Ingen lagret rot-XML-indeks for valgt rapport. Bevarte kopier endres ikke; klargjør indeksen i ordinær Work før ny kopi.')
        return
    if len(choices)==1: choice=choices[0]
    else:
        labels=[f"{Path(r['relative']).stem} · {r['metrics'].get('rows','?')} felt · "+', '.join(s['key']+': '+str(s.get('sha256','mangler'))[:8] for s in r['sources']) for r in choices]
        label,ok=QInputDialog.getItem(parent,'Velg rot-XML-revisjon','Flere lagrede revisjoner; velg eksakt indeks:',labels,0,False)
        if not ok: return
        choice=choices[labels.index(label)]
    index=_run(parent,'Verifiser lagret rot-XML-indeks',lambda c,p:prep.open_metadata(ctx,choice['relative'],c))
    if index is not None: open_index_dialog(MetadataDialog(index,parent))


def build_metadata_search(parent,ctx,live_selection):
    from .index_batch_v027_a54 import approve_one
    approved=approve_one(parent,live_selection,metadata=True)
    if approved is None: return
    live_selection=approved.selection
    if (live_selection.report_relative!=ctx.report.relative or live_selection.report_sha256!=ctx.report.digest
            or live_selection.job_uid!=ctx.job_uid or ctx.source is None):
        QMessageBox.warning(parent,'Metadataindekser','Gjeldende rapport eller Source er endret. Åpne Innsyn på nytt.'); return
    def prepare_logged(c,p):
        from app.index_execution_v027_a55 import A270,run_afterwork
        from settings import load_config
        attached,notice=prep.bind_registered_source(ctx,cancelled=c,progress=p)
        if notice or attached.source_root!=ctx.source_root:
            raise access.AccessError('Klargjør bare fra jobbens registrerte Source')
        result=run_afterwork(approved,A270,settings=load_config(),cancelled=c,progress=p)
        if not result.ok: raise access.AccessError(result.message)
        metrics=result.data['metadata_metrics']
        return prep.open_metadata(attached,metrics['relative'][:-7]+'.json',c),metrics
    result=_run(parent,'Klargjør rot-XML-indeks',prepare_logged)
    if result is None: return
    index,metrics=result
    QMessageBox.information(parent,'Klargjort metadataindeks',_metric_text(None,metrics))
    open_index_dialog(MetadataDialog(index,parent))


def install_afterwork(window):
    if getattr(window,'_a52_afterwork_installed',False): return
    from . import additional_subjobs_v027_a14 as module
    base=module.AdditionalSubjobsDialog
    if not getattr(base,'_a52_afterwork_installed',False):
        class WithInsightPreparation(base):
            _a52_afterwork_installed=True
            def __init__(self,*args,**kwargs):
                super().__init__(*args,**kwargs)
                button=QPushButton('Indeksstatus og klargjøring…',self)
                button.setObjectName('v027_a52_afterwork_metadata')
                button.setToolTip('Valgfri metadata- og dokumentindeksering; ingen ny teknisk kontroll')
                def launch():
                    ids=tuple(jid for i,jid in enumerate(self._job_ids) if self.table.item(i,0).checkState()==Qt.CheckState.Checked)
                    open_prepare(self.window,ids,self)
                button.clicked.connect(launch)
                self.layout().insertWidget(max(0,self.layout().count()-1),button)
                from .document_index_v027_a53 import open_for_jobs
                doc=QPushButton('Dokumentindeksering / fortsett…',self)
                doc.setObjectName('v027_a53_afterwork_document_text')
                doc.setAutoDefault(False); doc.setDefault(False)
                def launch_documents():
                    ids=tuple(jid for i,jid in enumerate(self._job_ids) if self.table.item(i,0).checkState()==Qt.CheckState.Checked)
                    if not ids:
                        QMessageBox.information(self,'Dokumentindeksering','Velg minst ett uttrekk.'); return
                    open_for_jobs(self.window,ids,self)
                doc.clicked.connect(launch_documents)
                self.layout().insertWidget(max(0,self.layout().count()-1),doc)
        module.AdditionalSubjobsDialog=WithInsightPreparation
    action=QAction('Indeksstatus og klargjøring…',window)
    action.triggered.connect(lambda:open_prepare(window))
    for top in window.menuBar().actions():
        menu=top.menu()
        if menu is not None and menu.title().replace('&','').strip()=='Kjør':
            menu.addAction(action); break
    window.a52_afterwork_action=action
    from .document_index_v027_a53 import open_for_jobs
    doc_action=QAction('Dokumentindeksering / fortsett…',window)
    doc_action.triggered.connect(lambda:open_for_jobs(window))
    for top in window.menuBar().actions():
        menu=top.menu()
        if menu is not None and menu.title().replace('&','').strip()=='Kjør':
            menu.addAction(doc_action); break
    window.a53_document_index_action=doc_action
    window._a52_afterwork_installed=True
