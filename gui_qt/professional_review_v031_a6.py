"""Focused guided review, launched from extraction overview; original views remain."""
from __future__ import annotations
import json
import sqlite3

from PySide6.QtCore import Qt, QSignalBlocker, QTimer, Slot
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QComboBox, QPushButton, QPlainTextEdit, QCheckBox, QMessageBox, QDialogButtonBox,
    QWidget, QHeaderView)
from app import professional_review_v031_a6 as data
from app import validation_workspace_v030_a1 as validation
from app import document_workflow_v031_a7 as documents
from app.validation_presentation_v030_a2 import finding_detail
from noark5_workflow.reporting.qa_review_v021_a13 import STATUSES
from .validation_workspace_v030_a1 import LoadTask, Rows, label, button


class GuidedReview(QDialog):
    def __init__(self, target, format_source, parent, *, guard, mode=None, part='', settings=None, expected_report_sha=''):
        super().__init__(parent, Qt.WindowType.Window)
        self.setWindowTitle('DWM – 6. Faglig gjennomgang')
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint,True)
        self.resize(1320,850)
        self.setMinimumSize(650,460)
        self.target=target;self.format_source=format_source;self.guard=guard
        self.settings=settings;self.prefs=getattr(parent,'config',None)
        self.session=None;self.worker=None;self.callback=None;self.saving=False;self.closing=False
        self.initial_mode=mode;self.initial_part=part;self.expected_report_sha=expected_report_sha
        self.group='';self.page=0;self._page_result=None;self._filling=False;self._ready=False
        self.doc_summaries={}
        self._last_group_key='';self._group_page=0;self._table_schema=None
        root=QVBoxLayout(self)
        self.identity=label(f'{target.job_id} · {target.name}',self);root.addWidget(self.identity)
        self.status=label('Leser lagret rapport og KS-grunnlag …',self);root.addWidget(self.status)
        self.controls=QWidget(self);grid=QGridLayout(self.controls);root.addWidget(self.controls)
        self.mode=self.combo(grid,0,0,'Arbeidsvei',(('Strukturorientert','structure'),('Avviksorientert','findings')))
        self.part=self.combo(grid,0,2,'Omfang',(('Hele uttrekket',''),))
        self.level=self.combo(grid,1,0,'Hovedområde',(('Alle hovedområder',0),('Tverrgående / uten entydig nivå',-1),
                               *((name,i) for i,name in enumerate(validation.LEVELS) if i)))
        self.status_filter=self.combo(grid,1,2,'Vurderingsstatus',data.REVIEW_FILTERS)
        self.severity=self.combo(grid,2,0,'Kildestatus',data.SEVERITIES)
        self.order=self.combo(grid,2,2,'Rekkefølge',data.ORDERS)
        grid.setColumnStretch(1,1);grid.setColumnStretch(3,1)
        self.summary=label('',self);root.addWidget(self.summary)
        self.scope_actions=QWidget(self);sr=QHBoxLayout(self.scope_actions);sr.setContentsMargins(0,0,0,0)
        self.prev_level=button('← Forrige område',sr,self.scope_actions,lambda:self.move_level(-1))
        self.next_level=button('Neste område →',sr,self.scope_actions,lambda:self.move_level(1))
        self.metrics=button('Måleverdier / typer …',sr,self.scope_actions,self.open_metrics)
        self.objects=button('Utforsk objekter …',sr,self.scope_actions,self.open_objects)
        root.addWidget(self.scope_actions)
        self.doc_actions=QWidget(self);dr=QHBoxLayout(self.doc_actions);dr.setContentsMargins(0,0,0,0)
        self.references=button('Dokumentreferanser (A29) …',dr,self.doc_actions,self.open_references)
        self.puids=button('PUID / formatprofil …',dr,self.doc_actions,self.open_formats)
        root.addWidget(self.doc_actions)
        self.coverage_note=label('',self);root.addWidget(self.coverage_note)
        self.heading=label('',self);root.addWidget(self.heading)
        self.table=Rows(('Alvorlighet','Kilde / test','Funngruppe','Funnposter'),self)
        self.table.currentItemChanged.connect(self.changed_row)
        self.table.itemDoubleClicked.connect(lambda *_:self.open_selected())
        root.addWidget(self.table,1)
        self.progress=label('',self);root.addWidget(self.progress)
        self.detail=QPlainTextEdit(self);self.detail.setReadOnly(True);self.detail.setMaximumHeight(155)
        self.detail.hide();root.addWidget(self.detail)
        nav=QGridLayout();root.addLayout(nav)
        self.back_groups=self.nav_button(nav,0,0,'← Funngrupper',self.back_to_groups)
        self.prev=self.nav_button(nav,0,1,'← Forrige',lambda:self.move_finding(-1))
        self.next=self.nav_button(nav,0,2,'Neste / hopp over →',lambda:self.move_finding(1))
        self.open_btn=self.nav_button(nav,1,0,'Åpne funngruppe',self.open_selected)
        self.details=self.nav_button(nav,1,0,'Vis / skjul detaljer',self.toggle_details)
        self.save_btn=self.nav_button(nav,1,1,'Vurder / lagre …',lambda:self.review(False))
        self.save_next=self.nav_button(nav,1,2,'Vurder / lagre og neste …',lambda:self.review(True))
        footer=QHBoxLayout();root.addLayout(footer)
        self.reload=button('Oppdater grunnlag',footer,self,self.load)
        self.coverage=button('Kontrolldekning …',footer,self,self.show_coverage)
        footer.addStretch(1)
        self.close_btn=button('Avslutt / fortsett senere',footer,self,self.reject)
        for combo in (self.mode,self.part,self.level,self.status_filter,self.severity,self.order):
            combo.currentIndexChanged.connect(self.filter_changed)
        self._actions()
        self.start_timer=QTimer(self);self.start_timer.setSingleShot(True)
        self.start_timer.timeout.connect(self.load);self.start_timer.start(0)

    def nav_button(self,grid,row,col,title,action):
        b=QPushButton(title,self);b.setAutoDefault(False);b.clicked.connect(action);grid.addWidget(b,row,col)
        return b

    def combo(self,grid,row,col,title,items):
        grid.addWidget(QLabel(title,self),row,col)
        combo=QComboBox(self);combo.setMinimumContentsLength(8)
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        for name,value in items:combo.addItem(name,value)
        grid.addWidget(combo,row,col+1);return combo

    def _actions(self):
        idle=self.worker is None and not self.closing
        ready=idle and self.session is not None
        available=ready and bool(self.session.qa_index)
        row=self.table.selected() if available and self._page_result is not None else None
        grouped=not self.group
        self.controls.setEnabled(ready)
        structure=self.mode.currentData()=='structure'
        self.scope_actions.setVisible(structure)
        self.level.setEnabled(ready)
        lev=int(self.level.currentData() or 0)
        self.prev_level.setEnabled(ready and structure and lev>1)
        self.next_level.setEnabled(ready and structure and lev<9)
        self.objects.setEnabled(ready and structure and 1<=lev<=9)
        self.metrics.setEnabled(ready and structure)
        self.doc_actions.setVisible(lev in (7,8,9))
        self.references.setEnabled(ready)
        self.puids.setEnabled(ready)
        self.coverage.setEnabled(ready)
        self.reload.setEnabled(idle)
        self.table.setEnabled(available)
        self.back_groups.setVisible(not grouped);self.back_groups.setEnabled(available)
        self.open_btn.setVisible(grouped);self.open_btn.setEnabled(bool(row) and grouped)
        self.details.setVisible(not grouped);self.details.setEnabled(bool(row) and not grouped)
        self.save_btn.setVisible(not grouped);self.save_next.setVisible(not grouped)
        self.save_btn.setEnabled(bool(row) and not grouped);self.save_next.setEnabled(bool(row) and not grouped)
        pos=self.position()
        self.prev.setEnabled(available and self._page_result is not None and pos>0)
        self.next.setEnabled(available and self._page_result is not None and pos+1<self._page_result['total'])
        self.close_btn.setEnabled(not self.saving)

    def start(self,operation,callback,*,saving=False):
        if self.worker is not None:return
        self.callback=callback;self.saving=saving
        self.worker=LoadTask(operation,self)
        self.worker.progress.connect(self.status.setText,Qt.ConnectionType.QueuedConnection)
        self.worker.finished.connect(self.finished_task,Qt.ConnectionType.QueuedConnection)
        self._actions();self.worker.start()

    @Slot()
    def finished_task(self):
        w=self.worker
        if w is None or self.sender() is not w:return
        w.wait();self.worker=None
        cb=self.callback;self.callback=None;was_save=self.saving;self.saving=False
        value,error,cancelled=w.result,w.error,w.cancelled
        w.deleteLater()
        if self.closing:
            self.remember_columns();super().reject();return
        if value is None or cancelled:
            self.status.setText(('Lagring ikke bekreftet: ' if was_save else 'Grunnlag utilgjengelig: ')+(error or 'avbrutt'))
            if was_save:
                # On ambiguous failure never present the old status as current.
                self._page_result=None;self.table.fill([])
            self._actions();return
        try:cb(value)
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:self.status.setText(str(exc))
        self._actions()

    def load(self,*_):
        if self.worker is not None or self.closing:return
        self.remember()
        self.session=None;self.doc_summaries.clear();self._page_result=None;self.table.fill([]);self.detail.clear()
        self.status.setText('Leser og verifiserer lagret grunnlag …')
        t=self.target
        self.start(lambda c,p:validation.load_session(t.work,t.job_id,t.name,t.uid,cancelled=c,progress=p,
                    format_source=self.format_source),self.loaded)

    def loaded(self,session):
        if (self.expected_report_sha and session.report_sha!=self.expected_report_sha or
                self.initial_part and self.initial_part not in dict(session.choices)):
            self.status.setText('Rapport eller valgt arkivdel er endret. Lukk og oppdater uttrekksoversikten.')
            return
        self.session=session
        self.identity.setText(f'{self.target.job_id} · {self.target.name} · Noark {session.version or "ukjent"}')
        profile=session.qa_index.get('format_assessment') or {}
        if profile:self.identity.setText(self.identity.text()+' · '+str(profile.get('label',''))+
            ('' if profile.get('available') else ' (formatgrunnlag utilgjengelig)'))
        self.identity.setToolTip(f'{session.report_rel}\nSHA-256: {session.report_sha}')
        key=data.preference_key(session)
        cursor=data.safe_cursor(self.prefs.value(key) if self.prefs is not None else None,dict(session.choices))
        if not self._ready and self.initial_mode:
            cursor.update(mode=self.initial_mode,level=1 if self.initial_mode=='structure' else 0,
                          group='',key='',page=0,index=0)
            if self.initial_part in dict(session.choices):
                cursor['part']=self.initial_part
                if self.initial_mode=='structure':cursor['level']=2
        self._filling=True
        try:
            self.part.clear();self.part.addItem('Hele uttrekket','')
            names=[name for _,name in session.choices]
            for ident,name in session.choices:
                self.part.addItem(name if names.count(name)==1 else name+' | '+ident,ident)
                self.part.setItemData(self.part.count()-1,ident,Qt.ItemDataRole.ToolTipRole)
            for combo,key in ((self.mode,'mode'),(self.part,'part'),(self.level,'level'),
                              (self.status_filter,'status'),(self.severity,'severity'),(self.order,'order')):
                combo.setCurrentIndex(max(0,combo.findData(cursor[key])))
        finally:self._filling=False
        self._ready=True
        self.group=cursor['group'];self._last_group_key=self.group
        self._group_page=0
        self.show_summary()
        if session.qa_index:self.refresh(cursor['page'],key=cursor['key'],index=cursor['index'])
        else:self.status.setText('KS-grunnlag utilgjengelig – ingen konklusjon: '+session.qa_error)

    def show_summary(self):
        if not self.session:return
        part=self.part.currentData() or ''
        lev=self.level.currentData()
        if self.mode.currentData()=='structure':
            self.summary.setText(data.structure_summary(self.session,part,lev) or 'Tverrgående funn; ingen egen objektopptelling.')
        else:self.summary.setText('Prioritert gjennomgang av eksisterende KS-funn. Kildestatus er ikke faglig konklusjon.')
        if self.mode.currentData()=='structure' and lev in (7,8,9):
            coverage=self.doc_summaries.get(part)
            ref_note='A29: ikke verifisert i denne visningen.'
            if coverage is not None:
                ref_note=documents.reference_note(coverage)
            if part:ref_note+=' Kun entydig arkivdelkobling.'
            self.summary.setText(documents.chain_summary(self.session,part)+
                '\n'+ref_note+' Ulike objekttyper og fysiske filer; forskjell i antall er ikke i seg selv et avvik.')
        self.coverage_note.setText(documents.coverage_summary(self.session))
        self.heading.setText('Valgt funngruppe · enkeltposter' if self.group else 'Funngrupper – kilde, test og verdi')
        self.scope_actions.setVisible(self.mode.currentData()=='structure')

    def filter_changed(self,*_):
        if self._filling or self.session is None or self.worker is not None:return
        if self.sender() is self.mode:
            with QSignalBlocker(self.level):self.level.setCurrentIndex(self.level.findData(1 if self.mode.currentData()=='structure' else 0))
        self.group='';self._last_group_key='';self._group_page=0
        self.detail.hide();self.show_summary()
        if self.session.qa_index:self.refresh(0)
        else:self._actions()

    def refresh(self,page=0,*,key='',index=0,advance_after=''):
        if self.worker is not None or not self.session or not self.session.qa_index:return
        self._page_result=None;self.table.fill([]);self.detail.clear()
        params=dict(part=self.part.currentData() or '',level=self.level.currentData(),status=self.status_filter.currentData(),
                    severity=self.severity.currentData(),order=self.order.currentData(),group=self.group,
                    grouped=not self.group,page=page,anchor=key)
        session=self.session
        self.status.setText('Leser sidevis fra eksisterende KS-indeks …')
        doc_scope=self.mode.currentData()=='structure' and params['level'] in (7,8,9)
        part=params['part'];needs_summary=doc_scope and part not in self.doc_summaries
        def operation(c,p):
            result=data.page(session,cancelled=c,**params)
            summary=None
            if needs_summary:
                try:
                    ref=documents.reference_summary(session,part,cancelled=c,progress=p)
                    summary={'counts':ref[2]} if ref is not None else {'counts':None}
                except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
                    summary={'counts':None,'error':str(exc)}
            return result,summary
        def completed(value):
            result,summary=value
            if summary is not None:self.doc_summaries[part]=summary
            self.show_summary()
            self.show_page(result,key,index,advance_after)
        self.start(operation,completed)

    def show_page(self,result,key='',index=0,advance_after=''):
        self._page_result=result;self.page=result['page']
        rows=result['rows']
        schema='groups' if result['grouped'] else 'findings'
        change_schema=schema!=self._table_schema
        if change_schema:self.remember_columns()
        if result['grouped']:
            self.table.setColumnCount(4)
            self.table.setHeaderLabels(('Kildestatus','Kilde / test-ID','Funngruppe / verdi','Funnposter'))
            items=[((r['group'][4], ' | '.join(r['group'][:2]),' | '.join(x for x in (*r['group'][2:4],r['group'][5]) if x),r['count']),r) for r in rows]
            keys=[r['key'] for r in rows]
        else:
            self.table.setColumnCount(5)
            self.table.setHeaderLabels(('Kildestatus','Melding','Arkivdel','Faglig vurdering','Kilde / test-ID'))
            items=[((r['severity'],r['message'],dict(self.session.choices).get(r['_validation_part_id'],'Ikke entydig'),
                     STATUSES.get(r['review_status'],'Ikke vurdert'),r['source']+' | '+r['test_id']),r) for r in rows]
            keys=[r['finding_key'] for r in rows]
        self.table.fill(items)
        if change_schema:
            self._table_schema=schema
            header=self.table.header();header.setStretchLastSection(False)
            for c in range(self.table.columnCount()):
                header.setSectionResizeMode(c,QHeaderView.ResizeMode.Interactive)
            header.setSectionResizeMode(2 if result['grouped'] else 1,QHeaderView.ResizeMode.Stretch)
            header.resizeSection(0,105)
            if result['grouped']:header.resizeSection(3,100)
            else:
                header.resizeSection(2,150);header.resizeSection(3,210);header.resizeSection(4,160)
            if self.prefs is not None:
                from PySide6.QtCore import QByteArray
                saved=self.prefs.value('qt/v031_a6_columns/'+schema)
                if isinstance(saved,QByteArray):header.restoreState(saved)
        if key in keys:index=keys.index(key)
        if advance_after and advance_after in keys:index=keys.index(advance_after)+1
        if index>=len(rows) and rows and (self.page+1)*data.PAGE_SIZE<result['total']:
            self.refresh(self.page+1);return
        if advance_after and self.group and (not rows or index>=len(rows)):
            # At the end of a group return to the filtered list of groups.
            self.back_to_groups();return
        if rows:self.table.setCurrentItem(self.table.topLevelItem(min(max(0,index),len(rows)-1)))
        self.progress.setText(f"{result['reviewed']} av {result['scope_total']} funnposter med vurdering i valgt område/omfang/kildestatus · "
            f"{result['unreviewed']} ikke vurdert · {result['clarification']} krever avklaring. "
            f"Viser {self.page*data.PAGE_SIZE+1 if rows else 0}–{self.page*data.PAGE_SIZE+len(rows)} av {result['total']} "+('grupper' if result['grouped'] else 'funnposter'))
        codes=result['severity']
        self.status.setText(f"Kildestatus: {codes.get('ERROR',0)} feil · {codes.get('WARNING',0)} advarsler · "
            f"{result['scope_total']-codes.get('ERROR',0)-codes.get('WARNING',0)} øvrige. "
            "Ingen ny kontroll; null funn er ikke dokumentert kravdekning.")
        self.coverage_note.setText(documents.coverage_summary(self.session,result))
        if not rows and self.group:self.status.setText(self.status.text()+' Velg Funngrupper for å fortsette.')
        self.changed_row();self._actions()

    def position(self):
        item=self.table.currentItem()
        return self.page*data.PAGE_SIZE+max(0,self.table.indexOfTopLevelItem(item) if item is not None else 0)

    def move_finding(self,direction):
        if self.worker is not None or not self._page_result:return
        target=self.position()+direction
        if not 0<=target<self._page_result['total']:return
        page,index=divmod(target,data.PAGE_SIZE)
        if page==self.page:self.table.setCurrentItem(self.table.topLevelItem(index))
        else:self.refresh(page,index=index)

    def move_level(self,direction):
        lev=self.level.currentData()
        target=max(1,min(9,lev+direction))
        self.level.setCurrentIndex(self.level.findData(target))

    def changed_row(self,*_):
        row=self.table.selected()
        if row and self.group:
            ctx=row.get('_a4_context') or {}
            self.detail.setPlainText(finding_detail(row,STATUSES)+'\nKontrolltype: '+str(ctx.get('kind',''))+
                '\nHovedområde: '+', '.join(validation.LEVELS[n] for n in ctx.get('levels',[]))+
                '\nM-ID: '+str(ctx.get('source_metadata_id') or ctx.get('field_metadata_id') or 'Ikke oppgitt'))
        else:self.detail.clear()
        self.remember();self._actions()

    def remember_columns(self):
        if self.prefs is not None and self._table_schema:
            self.prefs.setValue('qt/v031_a6_columns/'+self._table_schema,self.table.header().saveState())

    def remember(self):
        if self.prefs is None or self.session is None or self._page_result is None or self._filling:return
        row=self.table.selected() or {}
        state=dict(mode=self.mode.currentData(),part=self.part.currentData(),level=self.level.currentData(),
            status=self.status_filter.currentData(),severity=self.severity.currentData(),order=self.order.currentData(),
            group=self.group,key=row.get('finding_key') or row.get('key') or '',page=self.page,
            index=self.position()%data.PAGE_SIZE)
        self.prefs.setValue(data.preference_key(self.session),json.dumps(state,ensure_ascii=False))

    def open_selected(self):
        if self.worker is not None:return
        row=self.table.selected()
        if not row:return
        if not self.group:
            self._last_group_key=row['key'];self._group_page=self.page
            self.group=row['key'];self.show_summary();self.refresh(0)
        else:self.toggle_details()

    def back_to_groups(self):
        self.group='';self.detail.hide();self.show_summary()
        self.refresh(self._group_page,key=self._last_group_key)

    def toggle_details(self):
        if self.group:self.detail.setVisible(not self.detail.isVisible())

    def review(self,advance):
        row=self.table.selected()
        if not row or not self.group or self.worker is not None or not self.guard():return
        from app.ks_workshop_v022_a12 import actor_from_profile
        from app.user_profile import load_user_profile
        from app.validation_findings_v031_a4 import save_existing
        d=QDialog(self);d.setWindowTitle('Faglig vurdering av eksisterende KS-funn');d.resize(720,440)
        l=QVBoxLayout(d);info=QPlainTextEdit(d);info.setReadOnly(True)
        info.setPlainText(finding_detail(row,STATUSES));l.addWidget(info,1)
        status=QComboBox(d);status.addItem('Velg faglig vurdering','')
        for code,title in STATUSES.items():status.addItem(title,code)
        status.setCurrentIndex(max(0,status.findData(row['review_status'])));l.addWidget(status)
        comment=QPlainTextEdit(d);comment.setPlainText(row.get('review_comment') or '')
        comment.setPlaceholderText('Begrunnelse (påkrevd)');l.addWidget(comment,1)
        ks=QCheckBox('Ta med i KS-rapport',d);ks.setChecked(row['include_in_ks']);l.addWidget(ks)
        depot=QCheckBox('Ta med i depotrapport',d);depot.setChecked(row['include_in_depot']);l.addWidget(depot)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel,d);l.addWidget(buttons)
        def confirm():
            if not status.currentData() or not comment.toPlainText().strip():
                QMessageBox.warning(d,'Vurdering','Velg status og skriv begrunnelse.');return
            d.accept()
        buttons.accepted.connect(confirm);buttons.rejected.connect(d.reject)
        if d.exec()!=QDialog.DialogCode.Accepted:return
        try:
            profile=load_user_profile()
            if profile is None or not profile.is_complete:
                from .depot_review_v019_a2 import ReviewUserProfileDialog
                if ReviewUserProfileDialog(self).exec()!=QDialog.DialogCode.Accepted:return
                profile=load_user_profile()
            actor=actor_from_profile(profile)
        except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
            QMessageBox.warning(self,'Vurdering',str(exc));return
        if not self.guard():return
        session=self.session;position=self.position();key=row['finding_key']
        values=dict(status=status.currentData(),comment=comment.toPlainText(),user=actor,
                    include_in_ks=ks.isChecked(),include_in_depot=depot.isChecked())
        self.status.setText('Verifiserer og lagrer eksisterende KS-vurdering …')
        def done(_):
            p,i=divmod(position,data.PAGE_SIZE)
            self.refresh(p,key=key,index=i,advance_after=key if advance else '')
        self.start(lambda c,p:save_existing(session,row,**values),done,saving=True)

    def open_metrics(self):
        if not self.session or self.worker is not None:return
        s=self.session;part=self.part.currentData() or '';lev=self.level.currentData()
        self.status.setText('Leser måleverdier i valgt omfang …')
        self.start(lambda c,p:validation.load_scope(s,part,cancelled=c,progress=p,include_documents=lev in (7,8,9)),
                   lambda rows:self.show_rows('Måleverdier / typer – '+validation.LEVELS[max(0,lev)],rows.get(max(0,lev),[])))

    def open_references(self):
        if not self.session or self.worker is not None or not self.guard():return
        session=self.session;part=self.part.currentData() or ''
        self.status.setText('Leser lagret A29-referanseregister …')
        def operation(c,p):
            result=documents.reference_summary(session,part,cancelled=c,progress=p)
            return (result,)  # None is a valid absent register, not a failed worker.
        def completed(result):
            if result[0] is None:
                self.doc_summaries[part]={'counts':None};self.show_summary()
                self.status.setText('A29 ikke tilgjengelig – referanseavvik kan ikke avkreftes.')
                if QMessageBox.question(self,'Dokumentreferanser',
                    'Ingen verifisert A29-referansedetalj i valgt grunnlag. Klargjøre registeret for hele uttrekket fra lagret Siegfried og kildeverifisert XML? Ingen ny Siegfried- eller A280-kjøring.') == QMessageBox.StandardButton.Yes:
                    self.prepare_references()
                return
            meta,db,counts=result[0]
            self.session.document_meta=meta
            self.doc_summaries[part]={'counts':counts};self.show_summary()
            from .document_references_v031_a3 import ReferenceDialog
            self.status.setText('A29-referanseregister verifisert for valgt omfang.')
            dialog=ReferenceDialog(self,session,part,meta,db,counts=counts)
            dialog.exec()
            if dialog.saved:self.load()
        self.start(operation,completed)

    def prepare_references(self):
        if self.worker is not None or not self.guard():return
        from app.document_index_v027_a29 import build_document_index
        session=self.session
        # Existing A29 engine: immutable Source and existing Work register.
        def operation(c,p):
            validation.check_revision(session,c)
            p('Klargjør A29 fra lagret inventar og kildeverifisert XML …')
            meta=build_document_index(session.snapshot,cancelled=c,progress=lambda n:p(f'A29 – filer: {n}'))
            validation.check_revision(session,c)
            return meta
        def completed(meta):
            session.document_meta=meta
            from app.document_scope_v027_a29 import REFERENCE_MODEL
            if meta.get('reference_model')!=REFERENCE_MODEL or (meta.get('reconciliation') or {}).get('state')!='work_sha256_verified':
                self.status.setText('A29 klargjort, men referanseavstemming er ikke verifisert. Ingen konklusjon om avvik.')
                return
            self.open_references()
        self.start(operation,completed)

    def open_formats(self):
        if not self.session or self.worker is not None:return
        if self.part.currentData():
            QMessageBox.information(self,'PUID / formatprofil',
                'Den valgte PRONOM-statistikken gjelder hele uttrekket, ikke valgt arkivdel. Velg Hele uttrekket for profilvurdering. Bruk Dokumentreferanser for arkivdelens A29-observasjoner.')
            return
        session=self.session
        self.status.setText('Leser formatprofil og KS-vurderinger …')
        self.start(lambda c,p:documents.format_table(session,cancelled=c,progress=p),self.show_formats)

    def show_formats(self,rows):
        from app.format_policy_v0110_a4 import STATUS_ACCEPTED
        d=QDialog(self);d.setWindowTitle('PUID og valgt formatprofil – hele uttrekket')
        d.resize(1200,720);l=QVBoxLayout(d)
        profile=self.session.qa_index['format_assessment']
        l.addWidget(label(profile['label']+' · Hele uttrekket · lagret Arkade PRONOM-statistikk',d))
        accepted=sum(r['count'] for r in rows if r['profile_status']==STATUS_ACCEPTED)
        total=sum(r['count'] for r in rows)
        l.addWidget(label(f'{len(rows)} PUID-grupper · {total:,} filobservasjoner · {accepted:,} i valgt profil · {total-accepted:,} til avklaring / uidentifisert. Ikke unike filer eller depotgodkjenning.'.replace(',',' '),d))
        filters=QHBoxLayout();l.addLayout(filters)
        combo=QComboBox(d)
        for title,key in (('Til avklaring / uidentifisert','open'),('Alle PUID-er','all'),('I valgt profil','accepted'),
                          ('Ikke vurdert (KS)','new'),('Krever avklaring (KS)','clarification'),('Vurdert (KS)','reviewed'),('KS-grunnlag mangler','unavailable')):
            combo.addItem(title,key)
        filters.addWidget(combo,1)
        order=QComboBox(d)
        for title,key in (('Flest filobservasjoner først','count'),('PUID','puid'),('Formatnavn','name')):
            order.addItem(title,key)
        filters.addWidget(order,1)
        table=Rows(('PUID','Format','Versjon','Filobservasjoner','Valgt profil','Faglig KS-status'),d)
        l.addWidget(table,1)
        for i,width in enumerate((115,260,105,135,210,190)):table.header().resizeSection(i,width)
        footer=QHBoxLayout();l.addLayout(footer)
        counter=label('',d);footer.addWidget(counter,1)
        chosen=[]
        def review_selected():
            row=table.selected()
            if row and row['key']:
                chosen.append(row);d.accept()
        review_btn=button('Åpne / vurder KS-funn …',footer,d,review_selected)
        button('Lukk',footer,d,d.reject)
        detail=label('',d);l.addWidget(detail)
        def selection(*_):
            row=table.selected();review_btn.setEnabled(bool(row and row['key']))
            detail.setText(row['explanation'] if row else '')
        def fill(*_):
            filt=combo.currentData()
            visible=[r for r in rows if {
                'all':True,'open':r['profile_status']!=STATUS_ACCEPTED,'accepted':r['profile_status']==STATUS_ACCEPTED,
                'new':r['review_status']=='','clarification':r['review_status']=='requires_clarification',
                'reviewed':bool(r['key'] and r['review_status']),'unavailable':r['review_status']=='unavailable'}[filt]]
            visible.sort(key=lambda r:(-r['count'],r['puid']) if order.currentData()=='count' else (r[order.currentData()].casefold(),r['puid']))
            def review_label(r):
                return {'not_required':'Ikke KS-funn','unavailable':'Grunnlag mangler','':'Ikke vurdert'}.get(
                    r['review_status'],STATUSES.get(r['review_status'],r['review_status']))
            table.fill([((r['puid'],r['name'],r['version'],f"{r['count']:,}".replace(',',' '),
                          r['profile_label'],review_label(r)),r) for r in visible])
            counter.setText(f'{len(visible)} av {len(rows)} PUID-grupper')
            selection()
        combo.currentIndexChanged.connect(fill);order.currentIndexChanged.connect(fill)
        table.currentItemChanged.connect(selection);table.itemDoubleClicked.connect(lambda *_:review_selected())
        fill();d.exec()
        self.status.setText('Formatprofil lest fra lagret statistikk.')
        if chosen:
            row=chosen[0]
            self._filling=True
            try:
                self.level.setCurrentIndex(self.level.findData(9))
                self.part.setCurrentIndex(self.part.findData(''))
                self.status_filter.setCurrentIndex(self.status_filter.findData('all'))
                self.severity.setCurrentIndex(self.severity.findData('all'))
            finally:self._filling=False
            self.group=row['group'];self._last_group_key=self.group;self._group_page=0
            self.detail.show();self.show_summary();self.refresh(0,key=row['key'])

    def show_coverage(self):
        s=self.session
        if not s:return
        self.show_rows('Lagret kontrolldekning – ikke full normativ kravdekning',
            validation.control_rows(s.coverage,s.report_rel,s.report_sha,s.coverage_error,s.control_refs))

    def show_rows(self,title,rows):
        d=QDialog(self);d.setWindowTitle(title);d.resize(1050,630);l=QVBoxLayout(d)
        l.addWidget(label(title,d));table=Rows(('Område','Egenskap','Verdi','Status'),d)
        table.fill([((r.group,r.label,r.value,r.status),r) for r in rows]);l.addWidget(table,1)
        detail=QPlainTextEdit(d);detail.setReadOnly(True);detail.setMaximumHeight(160);l.addWidget(detail)
        def selected(*_):
            r=table.selected()
            if r:detail.setPlainText(r.detail+'\n'+r.source+'\n'+r.sha)
        table.currentItemChanged.connect(selected);selected()
        button('Lukk',l,d,d.reject);d.exec()

    def open_objects(self):
        if not self.session or self.worker is not None or not self.guard():return
        lev=self.level.currentData();part=self.part.currentData() or ''
        if lev==9 and part:
            QMessageBox.information(self,'Dokumentfiler','Bruk dokumentobjekter for valgt arkivdel. Eksisterende formatvisning gjelder hele uttrekket.');return
        if QMessageBox.question(self,'Utforsk objekter',
            'Åpner eksisterende spesialistvisning. Ved behov kan denne klargjøre en objekt-/dokumentindeks. Fortsette?')!=QMessageBox.StandardButton.Yes:return
        try:
            # Existing UI validates bound snapshot and supplies its own comments.
            if lev in range(1,9):
                from .workshop_v027_a37 import ObjectBrowserV37
                d=ObjectBrowserV37(self.session.snapshot,self,initial_kind=validation.CODES[lev-1],archive_part=part)
            elif lev==9:
                from .individual_analysis_v027_a46 import Noark5ControlWorkspaceV46
                d=Noark5ControlWorkspaceV46(self.session.snapshot,self.settings,self)
            else:return
            d.showMaximized();d.exec()
            self.refresh(self.page,key=(self.table.selected() or {}).get('finding_key',''),index=self.position()%data.PAGE_SIZE)
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            QMessageBox.warning(self,'Utforsk objekter',str(exc))

    def reject(self):
        if self.saving:
            self.status.setText('Avventer bekreftet KS-lagring …');return
        if self.worker is not None:
            self.closing=True;self.worker.requestInterruption();self.status.setText('Avventer avslutning av innlasting …')
            self._actions();return
        self.closing=True;self.start_timer.stop();self.remember_columns();self.remember();super().reject()

    def closeEvent(self,event):
        if self.worker is not None:
            event.ignore();self.reject();return
        self.start_timer.stop();self.remember_columns();self.remember();super().closeEvent(event)
