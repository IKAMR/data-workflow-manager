"""Focused guided review, launched from extraction overview; original views remain."""
from __future__ import annotations
import json
import sqlite3
from threading import Event

from PySide6.QtCore import Qt, QSignalBlocker, QTimer, Slot
from PySide6.QtGui import QShortcut, QKeySequence, QColor, QBrush
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QComboBox, QPushButton, QPlainTextEdit, QCheckBox, QMessageBox, QDialogButtonBox,
    QWidget, QHeaderView, QTabWidget, QSplitter, QApplication, QListWidget, QProgressBar, QInputDialog)
from app import professional_review_v031_a6 as data
from app import validation_workspace_v030_a1 as validation
from app import document_workflow_v031_a7 as documents
from app import review_overview_v031_a13 as overview
from app import review_context_v031_a15 as context
from app import review_presentation_v031_a18 as presentation
from app import structure_assessment_v031_a19 as assessment
from app.validation_presentation_v030_a2 import finding_detail
from noark5_workflow.reporting.qa_review_v021_a13 import STATUSES
from .validation_workspace_v030_a1 import LoadTask, Rows, label, button
from .window_layout_v030_a17 import exec_guided
from .review_surface_layout_v032_a30 import ReviewFooterLayout, review_page


def _text_log(history):
    unique={}
    for entries in history.values():
        for entry in entries:
            unique[(entry['id'],entry['before'])]=entry
    return '\n'.join(['Tidligere tekstkorreksjoner:']+[
        f"{e['at']} · {e['author'].get('display_name') or e['author'].get('user_id')}\nFør: {e['before']}\nEtter: {e['after']}"
        for e in unique.values()]) if unique else 'Ingen tidligere tekstkorreksjoner.'


def review_values(parent,row,group_rows=None,group_summary="",*,text_only=False):
    """One existing KS editor shared by guided review and PUID."""
    from app.ks_workshop_v022_a12 import actor_from_profile
    from app.user_profile import load_user_profile
    d=QDialog(parent);d.setWindowTitle('Rediger tekst – ikke faglig revurdering' if text_only else 'Samlet faglig vurdering' if group_rows is not None else 'Faglig vurdering av eksisterende KS-funn');d.resize(900,650)
    l=QVBoxLayout(d);info=QPlainTextEdit(d);info.setReadOnly(True)
    info.setPlainText(group_summary+'\n\n'+finding_detail(row,STATUSES) if group_rows is None else
        group_summary+'\n\n'+f'{len(group_rows)} kildeposter i lagringen (ikke nødvendigvis like mange arkivobjekter). Én felles begrunnelse bindes til alle valgte kildeposter. '+
        ('Tidligere vurderinger beholdes. Kun redaksjonell tekstkorreksjon.\n\n' if text_only else 'Tidligere vurderinger beholdes. Faglig vurdering, ikke depotgodkjenning.\n\n')+
        '\n\n'.join(finding_detail(r,STATUSES)[:4096]+'\nFunn-ID: '+r['finding_key'] for r in group_rows))
    split=QSplitter(Qt.Orientation.Vertical,d);split.setChildrenCollapsible(False)
    split.addWidget(info)
    form=QWidget(split);fields=QVBoxLayout(form);fields.setContentsMargins(0,0,0,0)
    status=QComboBox(d);status.addItem('Velg faglig vurdering','')
    for code,title in STATUSES.items():
        status.addItem(title,code)
    status.setCurrentIndex(max(0,status.findData(row['review_status'])));fields.addWidget(status)
    status.setEnabled(not text_only)
    comment=QPlainTextEdit(d);comment.setPlainText(row.get('review_comment') or '')
    comment.setPlaceholderText('Begrunnelse (påkrevd)');fields.addWidget(comment,1)
    split.addWidget(form);split.setStretchFactor(0,2);split.setStretchFactor(1,1);split.setSizes([300,180]);l.addWidget(split,1)
    ks=QCheckBox('Ta med i rapport',d);ks.setChecked(row['include_in_ks'] or row['include_in_depot']);l.addWidget(ks)
    ks.setVisible(not text_only)
    buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel,d);l.addWidget(buttons)
    from .action_priority_v031_a20 import emphasize
    save=buttons.button(QDialogButtonBox.StandardButton.Save);save.setText("Lagre tekstkorreksjon" if text_only else "Lagre");emphasize(save,"primary")
    buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Avbryt")
    def confirm():
        if (not text_only and not status.currentData()) or not comment.toPlainText().strip():
            QMessageBox.warning(d,'Vurdering','Velg status og skriv begrunnelse.');return
        d.accept()
    buttons.accepted.connect(confirm);buttons.rejected.connect(d.reject)
    if exec_guided(d,'review_group_editor' if group_rows is not None else 'review_finding_editor',owner=parent)!=QDialog.DialogCode.Accepted:return
    try:
        profile=load_user_profile()
        if profile is None or not profile.is_complete:
            from .depot_review_v019_a2 import ReviewUserProfileDialog
            if ReviewUserProfileDialog(parent).exec_policy()!=QDialog.DialogCode.Accepted:return
            profile=load_user_profile()
        actor=actor_from_profile(profile)
    except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
        QMessageBox.warning(parent,'Vurdering',str(exc));return
    return dict(status=status.currentData(),comment=comment.toPlainText(),user=actor,
                include_in_ks=ks.isChecked(),include_in_depot=ks.isChecked())


def review_operation(parent, operation, *, saving=False, title='KS-vurdering', initial_message=None):
    """Reuse the guided-workspace worker; keep it owned until it stops."""
    class Progress(QDialog):
        def reject(self):
            if saving:
                return
            task.requestInterruption()
            message.setText('Avventer avbrudd …')
        def closeEvent(self,event):
            event.ignore()
            self.reject()
    dialog=Progress(parent)
    dialog.setWindowTitle(title)
    layout=QVBoxLayout(dialog)
    message=label(initial_message or ('Verifiserer og lagrer …' if saving else 'Verifiserer KS-grunnlag …'),dialog)
    layout.addWidget(message)
    task=LoadTask(operation,dialog)
    if not saving:button('Avbryt',layout,dialog,dialog.reject)
    task.progress.connect(message.setText,Qt.ConnectionType.QueuedConnection)
    task.finished.connect(dialog.accept,Qt.ConnectionType.QueuedConnection)
    task.start()
    exec_guided(dialog,'review_progress',owner=parent)
    task.wait()
    if task.error or task.cancelled or task.result is None:
        raise ValueError(task.error or 'Operasjon avbrutt eller ikke bekreftet')
    return task.result


class ReviewCombo(QComboBox):
    def showPopup(self):
        # Use the existing popup-local controller on direct mouse/keyboard
        # activation as well as focus changes; no global filter or eager popup.
        anchor=getattr(QApplication.instance(),'_dwm_local_combo_anchor_v024_a3',None)
        if anchor is not None:anchor._attach(self)
        super().showPopup()


class GuidedReview(QDialog):
    def __init__(self, target, format_source, parent, *, guard, mode=None, part='', settings=None, expected_report_sha='', initial_level=None, open_analysis=None, open_combined=None, initial_theme=None, unassigned=False, expected_index=None, bound_session=None, open_period=None, open_unassigned=None):
        super().__init__(parent, Qt.WindowType.Window)
        self.setWindowTitle('DWM – 6. Faglig gjennomgang')
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint,True)
        self.resize(1320,850)
        self.setMinimumSize(650,460)
        self.target=target;self.format_source=format_source;self.guard=guard
        self.settings=settings;self.prefs=getattr(parent,'config',None)
        self.session=None;self.worker=None;self.callback=None;self.saving=False;self.closing=False;self.batch_stop=None
        self.initial_mode=mode;self.initial_part=part;self.expected_report_sha=expected_report_sha
        self.initial_level=initial_level
        self.analysis_route=open_analysis
        self.combined_route=open_combined
        self.initial_theme=initial_theme
        self.unassigned=unassigned
        self.expected_index=expected_index
        self.bound_session=bound_session
        self.period_route=open_period
        self.unassigned_route=None if unassigned else open_unassigned
        if unassigned:
            if part or mode!='findings' or bound_session is None:raise ValueError('Ugyldig inngang til uavklarte funn')
            self.analysis_route=None;self.combined_route=None;self.period_route=None
        self.group='';self.page=0;self._page_result=None;self._filling=False;self._ready=False
        self.doc_summaries={};self.content_cache={};self.content_rows=[]
        self.structure_history=None;self.structure_level=None;self.structure_targets={}
        self._last_group_key='';self._group_page=0;self._group_index=0;self._table_schema=None
        self.priorities=[]
        root=QVBoxLayout(self)
        self.identity=label(f'{target.job_id} · {target.name}',self);root.addWidget(self.identity)
        self.status=label('Leser lagret rapport og KS-grunnlag …',self);root.addWidget(self.status)
        self.save_feedback=label('',self);root.addWidget(self.save_feedback);self.save_feedback.hide()
        from .index_activity_v030_a32 import ActivityPanel
        self.activity=ActivityPanel(self);root.addWidget(self.activity)
        self.cancel_task=button('Avbryt pågående lesing',root,self,self.cancel_current)
        self.cancel_task.hide()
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
        self.objects=button('Utforsk objekter …',sr,self.scope_actions,self.open_objects)
        root.addWidget(self.scope_actions)
        self.doc_actions=QWidget(self);dr=QHBoxLayout(self.doc_actions);dr.setContentsMargins(0,0,0,0)
        self.references=button('Dokumentreferanser …',dr,self.doc_actions,self.open_references)
        self.puids=button('PUID / formatprofil …',dr,self.doc_actions,self.open_formats)
        self.unassigned_action=button('Uten sikker arkivdel …',dr,self.doc_actions,self.open_unassigned)
        root.addWidget(self.doc_actions)
        self.coverage_note=label('',self);root.addWidget(self.coverage_note)
        self.review_summary=label('',self);root.addWidget(self.review_summary)
        workbench=QSplitter(Qt.Orientation.Horizontal,self);root.addWidget(workbench,1)
        self.level_menu=QListWidget(workbench)
        self.level_menu.setObjectName('v031_a13_structure_menu')
        for i,name in enumerate(validation.LEVELS):self.level_menu.addItem(f'{i}. {name}')
        self.level_menu.setMinimumWidth(150)
        self.level_menu.currentRowChanged.connect(self.select_level)
        self.level_menu.itemDoubleClicked.connect(lambda item:self.open_level_specialist(self.level_menu.row(item)))
        self.level_menu.setToolTip("Enkeltklikk: nivåoversikt. Dobbeltklikk på aktivt nivå: åpne spesialist.")
        self.views=QTabWidget(workbench)
        workbench.addWidget(self.level_menu);workbench.addWidget(self.views)
        workbench.setStretchFactor(0,0);workbench.setStretchFactor(1,1)
        workbench.setSizes([210,1050])
        content=QWidget(self.views);content_layout=QVBoxLayout(content)
        content_layout.setContentsMargins(0,0,0,0)
        self.structure_summary=label('Leser faglig strukturgrunnlag …',content)
        content_layout.addWidget(self.structure_summary)
        review_actions=QHBoxLayout();content_layout.addLayout(review_actions)
        self.level_review=button('Vurder nivå …',review_actions,content,lambda:self.review_structure(True,False))
        self.level_review_next=button('Nivå: lagre og neste …',review_actions,content,lambda:self.review_structure(True,True))
        self.row_review=button('Vurder valgt målerad …',review_actions,content,lambda:self.review_structure(False,False))
        self.row_review_next=button('Rad: lagre og neste …',review_actions,content,lambda:self.review_structure(False,True))
        batch_actions=QHBoxLayout();content_layout.addLayout(batch_actions)
        self.no_remark_review=button('Vurdert – ingen merknad …',batch_actions,content,self.review_no_remarks)
        batch_actions.addStretch(1)
        self.content_tabs=QTabWidget(content);content_layout.addWidget(self.content_tabs)
        self.content_tabs.currentChanged.connect(lambda *_:self.structure_actions())
        overview_page=QWidget(self.content_tabs);ol=QVBoxLayout(overview_page)
        self.overview_title=label('',overview_page);ol.addWidget(self.overview_title)
        f=self.overview_title.font();f.setBold(True);f.setPointSizeF(f.pointSizeF()+3);self.overview_title.setFont(f)
        self.overview_hint=label('',overview_page);ol.addWidget(self.overview_hint)
        osplit=QSplitter(Qt.Orientation.Horizontal,overview_page);ol.addWidget(osplit,1)
        self.overview_table=Rows(('Tema','Egenskap','Verdi','Faglig status','Grunnlag / status'),osplit)
        for i,w in enumerate((160,260,165,195,220)):self.overview_table.header().resizeSection(i,w)
        self.overview_table.header().setMinimumSectionSize(90)
        self.overview_detail=QPlainTextEdit(osplit);self.overview_detail.setReadOnly(True)
        osplit.addWidget(self.overview_table);osplit.addWidget(self.overview_detail)
        osplit.setStretchFactor(0,3);osplit.setStretchFactor(1,1);osplit.setSizes([790,280])
        self.overview_table.currentItemChanged.connect(self.overview_selection)
        self.overview_table.itemDoubleClicked.connect(lambda *_:self.open_measurement(self.overview_table))
        self.content_tabs.addTab(overview_page,'Helhetsoversikt')
        metrics=QWidget(self.content_tabs);cl=QVBoxLayout(metrics)
        self.content_tabs.addTab(metrics,'Måleverdier (alle)')
        self.content_hint=label('Velg et hovedområde for å se rapportert innhold.',metrics);cl.addWidget(self.content_hint)
        self.themes=ReviewCombo(metrics);cl.addWidget(self.themes)
        split=QSplitter(Qt.Orientation.Vertical,metrics);cl.addWidget(split,1)
        self.content_table=Rows(('Tema','Egenskap','Verdi','Faglig status','Grunnlag / status'),split)
        self.content_detail=QPlainTextEdit(split);self.content_detail.setReadOnly(True)
        split.addWidget(self.content_table);split.addWidget(self.content_detail)
        split.setStretchFactor(0,4);split.setStretchFactor(1,1);split.setSizes([480,125])
        for i,w in enumerate((180,280,180,195,220)):self.content_table.header().resizeSection(i,w)
        self.content_table.currentItemChanged.connect(self.content_selection)
        self.content_table.itemDoubleClicked.connect(lambda *_:self.open_measurement(self.content_table))
        self.themes.currentIndexChanged.connect(self.fill_content)
        # Cross-cutting read views use the same revision-bound scope cache.
        self.context_tables={}
        for name,caption,theme in (
            ('Periode og år','Oppgitt periode og separate observerte datofelt. Velg en rad for årstall og kilde.','Perioder og år'),
            ('Journaler og sammenheng','Lagrede måleverdier i valgt omfang, på tvers av Noark-nivåer. Ikke nye kontroller.','Bevaring og skjerming')):
            page=QWidget(self.content_tabs);layout=QVBoxLayout(page)
            note=label(caption,page);layout.addWidget(note)
            if name=='Periode og år':
                from .review_period_v031_a16 import AnnualCounts, PeriodMatrix
                vertical=QSplitter(Qt.Orientation.Vertical,page);layout.addWidget(vertical,1)
                self.period_views=QTabWidget(vertical)
                self.annual_counts=AnnualCounts(self.period_views)
                self.period_views.addTab(self.annual_counts,'Stolpediagram / årsfordeling')
                self.period_matrix=PeriodMatrix(self.period_views)
                self.period_matrix.itemDoubleClicked.connect(self.open_period_scope)
                self.period_views.addTab(self.period_matrix,'Start/slutt – periodeavstemming')
                vertical.addWidget(self.period_views)
                split=QSplitter(Qt.Orientation.Horizontal,vertical);vertical.addWidget(split)
                vertical.setStretchFactor(0,3);vertical.setStretchFactor(1,2)
            else:
                split=QSplitter(Qt.Orientation.Horizontal,page);layout.addWidget(split,1)
            table=Rows(('Tema','Egenskap / kilde','Verdi','Grunnlag / status'),split)
            for i,w in enumerate((195,300,175,210)):table.header().resizeSection(i,w)
            table.header().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
            detail=QPlainTextEdit(split);detail.setReadOnly(True)
            split.addWidget(table);split.addWidget(detail);split.setSizes([760,320])
            table.currentItemChanged.connect(lambda *_,t=table,d=detail:self.context_selection(t,d))
            table.itemDoubleClicked.connect(lambda *_,t=table,d=detail:self.context_selection(t,d))
            actions=QHBoxLayout();layout.addLayout(actions)
            if name=='Periode og år':
                self.period_review_btn=button('Vurder periode – valgt omfang …',actions,page,self.open_period_review)
            button('Åpne Analyse – '+theme,actions,page,lambda checked=False,t=theme:self.open_analysis(t))
            button('Krav og dekning – alle nivåer …',actions,page,lambda:self.show_matrix(all_levels=True))
            self.context_tables[name]=(table,detail,note,caption)
            self.content_tabs.addTab(page,'Periode og årsfordeling' if name=='Periode og år' else name)
        self.views.addTab(review_page(content,self.views),'Innhold og metadata')
        findings=QWidget(self.views);fl=QVBoxLayout(findings)
        self.heading=label('',findings);fl.addWidget(self.heading)
        self.table=Rows(('Alvorlighet','Kilde / test','Funngruppe','Funnposter'),self)
        self.table.currentItemChanged.connect(self.changed_row)
        self.table.itemDoubleClicked.connect(lambda *_:self.open_finding_source())
        for key in ('Return','Enter'):
            shortcut=QShortcut(QKeySequence(key),self.table)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(self.open_finding_source)
        finding_split=QSplitter(Qt.Orientation.Vertical,findings);finding_split.setChildrenCollapsible(False)
        fl.addWidget(finding_split,1);finding_split.addWidget(self.table)
        self.progress=label('',self);fl.addWidget(self.progress)
        self.progress_bar=QProgressBar(findings);self.progress_bar.setTextVisible(True)
        self.progress_bar.hide();fl.addWidget(self.progress_bar)
        self.auto_advance=QCheckBox('Gå automatisk videre etter bekreftet lagring',findings)
        self.auto_advance.toggled.connect(lambda _:self.remember());fl.addWidget(self.auto_advance)
        self.detail=QPlainTextEdit(self);self.detail.setReadOnly(True);self.detail.setMinimumHeight(90)
        finding_split.addWidget(self.detail);finding_split.setStretchFactor(0,3);finding_split.setStretchFactor(1,1);finding_split.setSizes([450,180])
        nav=QGridLayout();fl.addLayout(nav)
        self.back_groups=self.nav_button(nav,0,0,'← Funngrupper',self.back_to_groups)
        self.prev=self.nav_button(nav,0,1,'← Forrige',lambda:self.move_finding(-1))
        self.next=self.nav_button(nav,0,2,'Neste / hopp over →',lambda:self.move_finding(1))
        self.open_btn=self.nav_button(nav,1,0,'Se enkeltfunn og kildeevidens',self.open_selected)
        self.details=self.nav_button(nav,1,0,'Vis kilde / forekomst …',self.open_finding_source)
        self.save_btn=self.nav_button(nav,1,1,'Vurder / lagre …',lambda:self.review(self.auto_advance.isChecked()))
        self.save_next=self.nav_button(nav,1,2,'Vurder / lagre og neste …',lambda:self.review(True))
        self.priority_btn=self.nav_button(nav,2,0,'Prioriter tema',self.toggle_priority)
        self.batch_btn=self.nav_button(nav,2,1,'Vurder funngruppe samlet …',self.review_group)
        self.edit_batch_btn=self.nav_button(nav,2,2,'Revurder samlet faglig …',lambda:self.edit_group(False))
        self.correct_group_btn=self.nav_button(nav,3,1,'Rediger samlet merknad …',lambda:self.edit_group(True))
        self.context_btn=self.nav_button(nav,3,0,'Kontekstanalyse av funn …',self.open_finding_context)
        self.correct_single_btn=self.nav_button(nav,3,2,'Rediger individuell merknad …',self.edit_individual_text)
        self.views.addTab(review_page(findings,self.views),'Funn og vurderinger')
        self.views.currentChanged.connect(self.view_changed)
        self.footer=QWidget(self);self.footer.setObjectName('guided_review_footer')
        footer=ReviewFooterLayout(self.footer);root.addWidget(self.footer)
        self.analysis_btn=button('Analyse …',footer,self,self.open_analysis)
        self.xml_btn=button('XML-innsyn …',footer,self,self.open_xml_insight)
        self.checklist_btn=button('Sjekkliste / METS …',footer,self,self.open_checklist)
        self.reload=button('Oppdater grunnlag',footer,self,self.load)
        self.coverage=button('Krav og dekning …',footer,self,self.show_matrix)
        self.control_summary=button('Kjørt kontrolloversikt …',footer,self,self.show_coverage)
        self.combined_btn=button('7. Samlet faglig vurdering …',footer,self,self.open_combined)
        self.combined_btn.setVisible(callable(self.combined_route))
        self.close_btn=button('← Avslutt / fortsett senere',footer,self,self.reject)
        footer.set_navigation(self.combined_btn,self.close_btn)
        for combo in (self.mode,self.part,self.level,self.status_filter,self.severity,self.order):
            combo.currentIndexChanged.connect(self.filter_changed)
        from .action_priority_v031_a20 import emphasize
        for b in (self.prev_level,self.next_level,self.prev,self.next,self.back_groups,
                  self.combined_btn,self.open_btn,self.puids,self.close_btn):emphasize(b,'navigation')
        for b in (self.batch_btn,self.save_next,self.level_review_next,self.row_review_next):emphasize(b,'primary')
        self._actions()
        self.start_timer=QTimer(self);self.start_timer.setSingleShot(True)
        self.start_timer.timeout.connect(self.load);self.start_timer.start(0)

    def nav_button(self,grid,row,col,title,action):
        b=QPushButton(title,self);b.setAutoDefault(False);b.clicked.connect(action);grid.addWidget(b,row,col)
        return b

    def combo(self,grid,row,col,title,items):
        field_label=QLabel(title,self);grid.addWidget(field_label,row,col)
        combo=ReviewCombo(self);combo._field_label=field_label;combo.setMinimumContentsLength(8)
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
        if self.unassigned:
            self.mode.setEnabled(False);self.part.setEnabled(False)
        structure=self.mode.currentData()=='structure'
        self.scope_actions.setVisible(structure)
        self.level.setEnabled(ready and not self.unassigned)
        lev=int(self.level.currentData() or 0)
        self.level_menu.setVisible(structure)
        self.level_menu.setEnabled(ready or (structure and self.session is not None and not self.saving and not self.closing))
        self.level.setVisible(not structure or lev==-1)
        self.level._field_label.setVisible(not structure or lev==-1)
        with QSignalBlocker(self.level_menu):self.level_menu.setCurrentRow(lev if lev>=0 else -1)
        self.prev_level.setText('← '+validation.LEVELS[lev-1] if lev>0 else '← Forrige område')
        self.next_level.setText(validation.LEVELS[lev+1]+' →' if 0<=lev<9 else '7. Samlet faglig vurdering →')
        self.analysis_btn.setEnabled(ready and callable(self.analysis_route))
        self.xml_btn.setEnabled(ready and not self.unassigned)
        self.context_btn.setEnabled(bool(row) and available and not self.unassigned)
        self.period_review_btn.setEnabled(ready and not self.unassigned and callable(self.period_route))
        self.checklist_btn.setVisible(not self.unassigned)
        self.checklist_btn.setEnabled(ready and not self.unassigned)
        self.combined_btn.setEnabled(ready and callable(self.combined_route))
        # Step 7 is a real workflow navigation target even in structure view.
        from .action_priority_v031_a20 import emphasize
        if self.combined_btn.property('dwmActionPriority') != 'navigation':
            emphasize(self.combined_btn,'navigation')
        self.prev_level.setEnabled(ready and structure and lev>0)
        self.next_level.setEnabled(ready and structure and (lev<9 or callable(self.combined_route)))
        objects, references, puids = data.specialist_actions(lev)
        self.objects.setVisible(objects)
        self.objects.setEnabled(ready and structure and objects)
        self.views.tabBar().setVisible(not self.unassigned)
        self.views.setTabText(0,'Innhold og metadata' if structure else 'Arkiv og perioder')
        self.content_tabs.setTabVisible(3,not self.unassigned)
        self.content_tabs.setTabText(1,'Måleverdier (alle)' if structure else 'Rapportopplysninger')
        for b in (self.level_review,self.level_review_next,self.row_review,self.row_review_next):b.setVisible(structure)
        self.unassigned_action.setVisible(not structure and not self.unassigned and callable(self.unassigned_route))
        self.unassigned_action.setEnabled(available and callable(self.unassigned_route))
        self.views.setEnabled(idle)
        finding_view=self.views.currentIndex()==1
        for combo in (self.status_filter,self.severity,self.order):
            combo.setVisible(finding_view)
            combo._field_label.setVisible(finding_view)
        references=references or not structure
        puids=puids or not structure
        self.doc_actions.setVisible(not self.unassigned and (references or puids))
        self.references.setVisible(references);self.references.setEnabled(ready and references)
        self.puids.setVisible(puids);self.puids.setEnabled(ready and puids)
        self.coverage.setEnabled(ready and not self.unassigned)
        self.control_summary.setEnabled(ready and not self.unassigned)
        self.reload.setEnabled(idle)
        self.table.setEnabled(available)
        self.back_groups.setVisible(not grouped);self.back_groups.setEnabled(available)
        self.open_btn.setVisible(grouped);self.open_btn.setEnabled(bool(row) and grouped)
        self.details.setVisible(not grouped);self.details.setEnabled(bool(row) and not grouped)
        self.auto_advance.setVisible(not grouped);self.auto_advance.setEnabled(available)
        self.priority_btn.setVisible(grouped);self.priority_btn.setEnabled(bool(row) and grouped)
        self.priority_btn.setText('Fjern egen prioritet' if row and row.get('key') in self.priorities else 'Prioriter tema')
        self.batch_btn.setVisible(grouped)
        batches=(row.get('edit_batches') or {}) if row and grouped else ({row['review_group']['id']:1} if row and row.get('review_group') else {})
        self.edit_batch_btn.setVisible(bool(batches) and not self.unassigned)
        self.edit_batch_btn.setEnabled(bool(batches) and available and not self.unassigned)
        self.correct_group_btn.setVisible(bool(batches) and not self.unassigned)
        self.correct_group_btn.setEnabled(bool(batches) and available and not self.unassigned)
        individual=bool(row and not grouped and row.get('review_status') and not row.get('review_group'))
        self.correct_single_btn.setVisible(individual)
        self.correct_single_btn.setEnabled(individual and available)
        self.save_btn.setText('Revurder faglig …' if row and row.get('review_status') else 'Vurder / lagre …')
        self.save_next.setText('Revurder faglig og neste …' if row and row.get('review_status') else 'Vurder / lagre og neste …')
        self.batch_btn.setEnabled(bool(row) and grouped and not self.unassigned and
            self.status_filter.currentData() in ('new','open','all') and row.get('unreviewed',0)>0)
        n=min(row.get('display_counts',{}).get('unreviewed',0),data.GROUP_BATCH_SIZE) if row and grouped else 0
        self.batch_btn.setText('Vurder avvik samlet (maks 100 kildeposter)' if row and grouped and row.get('unreviewed',0)>data.GROUP_BATCH_SIZE else f'Vurder avvik samlet ({n})' if n else 'Vurder gjenstående kildeposter …' if row and grouped and row.get('unreviewed') else 'Vurder avvik samlet …')
        self.batch_btn.setToolTip('Én merknad for de valgte uvurderte kontrollfunnene. Samordnede kildefunn beholdes. Tidligere vurderinger overskrives ikke.')
        self.save_btn.setVisible(not grouped);self.save_next.setVisible(not grouped)
        self.save_btn.setEnabled(bool(row) and not grouped);self.save_next.setEnabled(bool(row) and not grouped)
        pos=self.position()
        self.prev.setEnabled(available and self._page_result is not None and pos>0)
        self.next.setEnabled(available and self._page_result is not None and pos+1<self._page_result['total'])
        self.close_btn.setEnabled(not self.saving)
        self.structure_actions()

    def start(self,operation,callback,*,saving=False,batch_stop=None):
        if self.worker is not None:return
        self.callback=callback;self.saving=saving;self.batch_stop=batch_stop
        self.worker=LoadTask(operation,self)
        self.worker.progress.connect(self.status.setText,Qt.ConnectionType.QueuedConnection)
        self.worker.progress.connect(self.activity.update_message,Qt.ConnectionType.QueuedConnection)
        self.activity.begin('insight')
        self.cancel_task.setText('Stopp etter pågående lagring' if batch_stop is not None else 'Avbryt pågående lesing')
        self.cancel_task.setVisible(not saving or batch_stop is not None);self.cancel_task.setEnabled(not saving or batch_stop is not None)
        self.worker.finished.connect(self.finished_task,Qt.ConnectionType.QueuedConnection)
        self._actions();self.worker.start()

    def cancel_current(self):
        if self.worker is not None and self.batch_stop is not None:
            self.batch_stop.set()
            self.status.setText('Avventer stopp etter pågående lagring …')
            self.cancel_task.setEnabled(False)
        elif self.worker is not None and not self.saving:
            self.worker.requestInterruption()
            self.activity.cancel();self.cancel_task.setEnabled(False)

    @Slot()
    def finished_task(self):
        w=self.worker
        if w is None or self.sender() is not w:return
        w.wait();self.worker=None
        cb=self.callback;self.callback=None;was_save=self.saving;self.saving=False;self.batch_stop=None
        value,error,cancelled=w.result,w.error,w.cancelled
        w.deleteLater()
        self.activity.finish('cancelled' if cancelled else 'failed' if error or value is None else 'finished')
        self.activity.hide();self.cancel_task.hide()
        if self.closing:
            self.remember_columns();super().reject();return
        if value is None or cancelled:
            self._pending_level_specialist=None
            self.status.setText(('Lagring ikke bekreftet: ' if was_save else 'Grunnlag utilgjengelig: ')+(error or 'avbrutt'))
            if not was_save and all(not t.topLevelItemCount() for t,_,_,_ in self.context_tables.values()):
                self.set_context([], [], 'Grunnlag utilgjengelig: '+(error or 'avbrutt'))
            if was_save:
                self.structure_history=None;self.structure_level=None;self.structure_targets={}
                self.structure_summary.setText("Lagring ikke bekreftet – oppdater grunnlaget.")
                self.update_structure_status()
                # On ambiguous failure never present the old status as current.
                self._page_result=None;self.table.fill([]);self.progress.clear();self.review_summary.clear();self.progress_bar.hide()
            self._actions();return
        try:
            cb(value)
            if was_save and callable(getattr(self,'_a35_saved',None)):self._a35_saved()
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            self._pending_level_specialist=None
            self.status.setText(str(exc))
        self._actions()
        pending=getattr(self,"_pending_level_specialist",None)
        self._pending_level_specialist=None
        if pending is not None and self.worker is None:self.open_level_specialist(pending)

    def load(self,*_):
        if self.worker is not None or self.closing:return
        self.remember()
        self.structure_history=None;self.structure_level=None;self.structure_targets={}
        self.session=None;self.doc_summaries.clear();self.content_cache.clear();self._page_result=None;self.table.fill([]);self.detail.clear();self.review_summary.clear();self.progress.clear();self.progress_bar.hide();self.set_content([], 'Leser grunnlag …')
        self.set_context([], [], 'Leser grunnlag …')
        self.status.setText('Leser og verifiserer lagret grunnlag …')
        t=self.target
        if self.unassigned:
            # Reuse the parent Work session, never rebuild the index on entry.
            def verify_bound(c,p):
                from noark5_workflow.reporting.qa_paged_review_v023_a12 import _open_index
                session=self.bound_session
                validation.check_revision(session,c)
                _open_index(session.snapshot.work,session.qa_index)
                return session
            self.start(verify_bound,self.loaded)
            return
        self.start(lambda c,p:validation.load_session(t.work,t.job_id,t.name,t.uid,cancelled=c,progress=p,
                    format_source=self.format_source),self.loaded)

    def loaded(self,session):
        if (self.expected_report_sha and session.report_sha!=self.expected_report_sha or
                self.initial_part and self.initial_part not in dict(session.choices)):
            self.status.setText('Rapport eller valgt arkivdel er endret. Lukk og oppdater uttrekksoversikten.')
            return
        if self.unassigned and (not session.qa_index or
                tuple(session.qa_index.get(k) for k in ('index_sha256','fingerprint')) != self.expected_index):
            self.status.setText('KS-indeksen er endret. Tilbake til samlet vurdering og oppdater.')
            return
        self.session=session
        self.identity.setText(f'{self.target.job_id} · {self.target.name} · Noark {session.version or "ukjent"}')
        profile=session.qa_index.get('format_assessment') or {}
        if profile:self.identity.setText(self.identity.text()+' · '+str(profile.get('label',''))+
            ('' if profile.get('available') else ' (formatgrunnlag utilgjengelig)'))
        self.identity.setToolTip(f'{session.report_rel}\nSHA-256: {session.report_sha}')
        key=data.preference_key(session)
        cursor=data.entry_cursor(self.prefs.value(key) if self.prefs is not None else None,
                                 dict(session.choices),
                                 mode=self.initial_mode if not self._ready else None,
                                 part=self.initial_part if not self._ready else '',
                                 level=self.initial_level if not self._ready else None)
        if self.unassigned:
            cursor=data.entry_cursor(None,dict(session.choices),mode='findings')
            cursor['status']=self.initial_theme if self.initial_theme in ('new','clarification') else 'all'
        if not self._ready:
            if self.initial_theme in ('new','clarification','all'):
                cursor['status']=self.initial_theme
            elif self.initial_theme in ('formats','references'):
                cursor['level']=9 if self.initial_theme=='formats' else 8
        self._filling=True
        try:
            self.part.clear();self.part.addItem('Uten sikker arkivdel / uttrekksfunn' if self.unassigned else 'Hele uttrekket','')
            names=[name for _,name in session.choices]
            for ident,name in (() if self.unassigned else session.choices):
                self.part.addItem(name if names.count(name)==1 else name+' | '+ident,ident)
                self.part.setItemData(self.part.count()-1,ident,Qt.ItemDataRole.ToolTipRole)
            for combo,key in ((self.mode,'mode'),(self.part,'part'),(self.level,'level'),
                              (self.status_filter,'status'),(self.severity,'severity'),(self.order,'order')):
                combo.setCurrentIndex(max(0,combo.findData(cursor[key])))
        finally:self._filling=False
        if not self._ready and self.initial_theme in ('period','thematic'):
            self.content_tabs.setCurrentIndex(2 if self.initial_theme=='period' else 3)
        self._ready=True
        self.group=cursor['group'];self._last_group_key=self.group
        self._group_page=cursor['group_page'];self._group_index=cursor['group_index']
        self.priorities=cursor['priorities']
        with QSignalBlocker(self.auto_advance):self.auto_advance.setChecked(cursor['auto_advance'])
        self.show_summary()
        with QSignalBlocker(self.views):
            self.views.setCurrentIndex(1 if self.mode.currentData()=='findings' or self.group or self.level.currentData()==-1 else 0)
        self.refresh(cursor['page'],key=cursor['key'],index=cursor['index'])

    def show_summary(self):
        if not self.session:return
        part=self.part.currentData() or ''
        lev=self.level.currentData()
        if self.mode.currentData()=='structure':
            self.summary.setText(data.structure_summary(self.session,part,lev) or 'Tverrgående funn; ingen egen objektopptelling.')
        else:self.summary.setText(('Kun A33-funn uten sikker arkivdel. Individuelt KS-funn kan vurderes; ingen arkivdelbeslutning. ' if self.unassigned else '')+'Prioritert gjennomgang av eksisterende KS-funn. Kildestatus er ikke faglig konklusjon.')
        if self.mode.currentData()=='structure' and lev in (7,8,9):
            coverage=self.doc_summaries.get(part)
            ref_note='A29: ikke verifisert i denne visningen.'
            if coverage is not None:
                ref_note=documents.reference_note(coverage)
            if part:ref_note+=' Kun entydig arkivdelkobling.'
            self.summary.setText(documents.chain_summary(self.session,part)+
                '\n'+ref_note+' Ulike objekttyper og fysiske filer; forskjell i antall er ikke i seg selv et avvik.')
        from noark5_workflow.reporting.assessment_status_v031_a24 import scope_text
        self.summary.setText(self.summary.text()+'\n'+scope_text(self.session.assessment_status,part))
        self.coverage_note.setText(documents.coverage_summary(self.session))
        self.heading.setText('Valgt funngruppe · enkeltposter' if self.group else 'Faglige vurderingstemaer – velg et avvik for forklaring og vurdering')
        self.scope_actions.setVisible(self.mode.currentData()=='structure')

    def filter_changed(self,*_):
        if self._filling or self.session is None or self.worker is not None:return
        sender=self.sender()
        if sender is self.mode:
            with QSignalBlocker(self.level):self.level.setCurrentIndex(self.level.findData(0))
        self.group='';self._last_group_key='';self._group_page=0;self._group_index=0
        self.detail.show();self.show_summary()
        if sender in (self.mode,self.part,self.level):
            if self.content_tabs.currentIndex()!=2 or self.mode.currentData()!='structure':
                self.content_tabs.setCurrentIndex(0)
            with QSignalBlocker(self.views):
                self.views.setCurrentIndex(0 if self.mode.currentData()=='structure' and self.level.currentData()!=-1 else 1)
        self.refresh(0)

    def refresh(self,page=0,*,key='',index=0,advance_after='',content_selection=None,refresh_status=False):
        if self.worker is not None or not self.session:return
        self._page_result=None;self.table.fill([]);self.detail.clear();self.progress.clear();self.review_summary.clear();self.progress_bar.hide()
        self.views.setTabText(1,'Funn og vurderinger')
        self.structure_history=None;self.structure_level=None;self.structure_targets={}
        self.structure_summary.setText('Leser faglig strukturgrunnlag …')
        params=dict(part=self.part.currentData() or '',level=self.level.currentData(),status=self.status_filter.currentData(),
                    severity=self.severity.currentData(),order=self.order.currentData(),group=self.group,
                    grouped=not self.group,page=page,anchor=key,priorities=self.priorities,unassigned=self.unassigned)
        session=self.session
        if refresh_status:self.content_cache.clear()
        self.status.setText('Leser lagret innhold og KS-grunnlag …')
        doc_scope=self.mode.currentData()=='structure' and params['level'] in (0,7,8,9)
        part=params['part'];needs_summary=doc_scope and part not in self.doc_summaries
        lev=params['level'];cache_key=(part,doc_scope)
        structure=self.mode.currentData()=='structure' and lev>=0
        contextual=structure or (self.mode.currentData()=='findings' and not self.unassigned)
        cached=self.content_cache.get(cache_key) if structure else None
        if structure:
            from app.structure_review_v031_a8 import content_from_report
            self.set_content(content_from_report(session,part,lev),
                             'Leser lagrede måleverdier …' if cached is None else 'Lagrede måleverdier fra denne økten.')
        elif contextual:
            from app.structure_review_v031_a8 import findings_context_rows
            rows=findings_context_rows(session,part)
            self.set_content(rows,'Lagrede rapportopplysninger. Fullstendige måleverdier og strukturvurderinger finnes i strukturveien.')
        else:self.set_content([], '')
        context_anchors={}
        if content_selection is not None:
            for name,(table,_,_,_) in self.context_tables.items():
                selected=table.selected()
                if selected:context_anchors[name]=(selected.group,selected.label,selected.test_id)
        self.set_context([], [], 'Leser lagret grunnlag …' if contextual else '')
        def operation(c,p):
            result=None;finding_error=''
            try:
                saved_status=session.refresh_assessments(c)
            except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
                if c():raise InterruptedError('Avbrutt')
                saved_status={}

            try:
                if session.qa_index:result=data.page(session,cancelled=c,**params)
                else:finding_error=session.qa_error or 'KS-indeks mangler'
            except (OSError,ValueError,RuntimeError,TypeError,KeyError,sqlite3.Error) as exc:
                if c():raise InterruptedError('Avbrutt')
                finding_error=str(exc)
            if refresh_status:
                # Scope rows must not reuse before-save A33 totals. Failure leaves
                # independent decisions intact and KS progress explicitly unknown.
                session.professional={}
                if session.qa_index:
                    try:
                        from noark5_workflow.reporting.professional_status_v027_a33 import build_status
                        session.professional=build_status(session.snapshot.work,session.qa_snapshot,session.qa_index,cancelled=c)
                    except (OSError,ValueError,RuntimeError,TypeError,KeyError,sqlite3.Error):
                        if c():raise InterruptedError('Avbrutt')
                session.assessment_status=saved_status
            content=cached;content_error=''
            if structure:
                try:
                    if content is None:
                        content=validation.load_scope(session,part,cancelled=c,progress=p,include_documents=doc_scope)
                    else:
                        validation.check_revision(session,c)
                except (OSError,ValueError,RuntimeError,TypeError,KeyError,sqlite3.Error) as exc:
                    if c():raise InterruptedError('Avbrutt')
                    content=None;content_error=str(exc)
            summary=None
            if needs_summary:
                try:
                    ref=documents.reference_summary(session,part,cancelled=c,progress=p)
                    summary={'counts':ref[2]} if ref is not None else {'counts':None}
                except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
                    summary={'counts':None,'error':str(exc)}
            period=[]; thematic=[]
            if contextual:
                try:
                    validation.check_revision(session,c)
                    period=context.period_rows(session,part)
                    thematic=context.context_rows(content,part,error=content_error,
                        diagnostics=getattr(session,'journal_diagnostics',{}),include_other=structure)
                    validation.check_revision(session,c)
                except (OSError,ValueError,RuntimeError,TypeError,KeyError,sqlite3.Error) as exc:
                    if c():raise InterruptedError('Avbrutt')
                    period=[validation.Row('Periode','Grunnlag','Utilgjengelig','Ikke verifisert','missing',detail=str(exc))]
                    thematic=context.context_rows(None,part,error=str(exc))
            histories=None;history_error=''
            if structure:
                try:
                    histories=assessment.history(session)
                except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
                    history_error=str(exc)
            return result,summary,content,content_error,finding_error,period,thematic,histories,history_error,saved_status
        def completed(value):
            result,summary,content,content_error,finding_error,period,thematic,histories,history_error,saved_status=value
            session.assessment_status=saved_status
            if contextual:
                self.set_context(period,thematic,self.part.currentText())
                if not structure:self.structure_summary.setText('Lagret rapport · '+self.part.currentText())
                for name,anchor in context_anchors.items():
                    table=self.context_tables[name][0]
                    for i,r in enumerate(table._values):
                        if (r.group,r.label,r.test_id)==anchor:
                            table.setCurrentItem(table.topLevelItem(i));break
            if structure:
                from app.structure_review_v031_a8 import content_view_rows,content_from_report
                if content is not None:
                    self.content_cache[cache_key]=content
                    if len(self.content_cache)>4:
                        self.content_cache.pop(next(iter(self.content_cache)))
                    base=content_from_report(session,part,lev)
                    extra=[r for r in base if r.group in ('Leveranseidentitet','Arkivdel') or
                           (lev==2 and r.group=='Arkivdeler')]
                    measured=content_view_rows(content,lev)
                    if lev==2:measured=[r for r in measured if r.group!='Arkivdeler']
                    self.set_content(extra+measured,'Lagrede måleverdier og metadata · lest i denne økten, ikke ny kontroll.')
                else:
                    self.content_cache.pop(cache_key,None)
                    self.set_content(content_from_report(session,part,lev),
                        'Kun rapportgrunnlag fra åpningen. Måleverdier utilgjengelige: '+content_error)
            if structure:
                if histories is not None:
                    self.structure_history=histories
                    self.structure_level,self.structure_targets=assessment.targets(session,part,lev,self.content_rows)
                    self.update_structure_status()
                else:
                    self.structure_summary.setText('Strukturvurderinger utilgjengelige: '+history_error)
            if content_selection is not None and contextual:
                theme,selected,overview_selected=content_selection
                self.themes.setCurrentIndex(max(0,self.themes.findData(theme)))
                for i in range(self.content_table.topLevelItemCount()):
                    item=self.content_table.topLevelItem(i)
                    if (item.text(0),item.text(1))==selected:
                        self.content_table.setCurrentItem(item);break
                for i in range(self.overview_table.topLevelItemCount()):
                    item=self.overview_table.topLevelItem(i)
                    if (item.text(0),item.text(1))==overview_selected:
                        self.overview_table.setCurrentItem(item);break
            if summary is not None:self.doc_summaries[part]=summary
            self.show_summary()
            if result is not None:self.show_page(result,key,index,advance_after)
            else:
                self.status.setText('KS-grunnlag utilgjengelig – ingen konklusjon: '+finding_error)
                self.views.setTabText(1,'Funn og vurderinger (ukjent)')
                self.heading.setText('KS-grunnlag utilgjengelig. Innhold kan fortsatt undersøkes.')
                self.review_summary.setText('Faglig fremdrift: ukjent – KS-grunnlag utilgjengelig.')
                self.progress.clear()
            self.remember()
        self.start(operation,completed)

    def show_page(self,result,key='',index=0,advance_after=''):
        self._page_result=result;self.page=result['page']
        rows=result['rows']
        schema='groups_v032_a1_r02' if result['grouped'] else 'findings'
        change_schema=schema!=self._table_schema
        if change_schema:self.remember_columns()
        if result['grouped']:
            self.table.setColumnCount(7)
            self.table.setHeaderLabels(('Kildestatus','Avvik / vurderingstema','Kontrollkilder','Antall','Ferdig','Avklaring','Ikke vurdert'))
            items=[((r['group'][4], ('★ ' if r['key'] in self.priorities else '')+r['title'],r['sources'],str(r['display_total']),str(r['display_counts']['done']),str(r['display_counts']['clarification']),str(r['display_counts']['unreviewed'])),r) for r in rows]
            keys=[r['key'] for r in rows]
        else:
            self.table.setColumnCount(5)
            self.table.setHeaderLabels(('Kildestatus','Melding','Arkivdel','Faglig vurdering','Kilde / test-ID'))
            items=[((r['severity'],r['message'],('Uten sikker arkivdel' if self.unassigned else dict(self.session.choices).get(r['_validation_part_id'],'Ikke entydig')),
                     STATUSES.get(r['review_status'],'Ikke vurdert'),r['source']+' | '+r['test_id']),r) for r in rows]
            keys=[r['finding_key'] for r in rows]
        self.table.fill(items)
        if result['grouped']:
            for i,r in enumerate(rows):
                item=self.table.topLevelItem(i)
                tip=r['title']+'\n'+r['requirement']+'\n'+r['evidence']+'\n'+r['basis']
                for c in range(self.table.columnCount()):item.setToolTip(c,tip)
        if not result['grouped']:
            for i,row in enumerate(rows):
                tone={'requires_clarification':'#d6a448','context_documented':'#579dd2',
                      'acceptable_deviation':'#359b68'}.get(row['review_status'])
                if tone:self.table.topLevelItem(i).setForeground(3,QBrush(QColor(tone)))
        if change_schema:
            self._table_schema=schema
            header=self.table.header();header.setStretchLastSection(False)
            for c in range(self.table.columnCount()):
                header.setSectionResizeMode(c,QHeaderView.ResizeMode.Interactive)
            header.setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
            header.resizeSection(0,105)
            if result['grouped']:
                header.resizeSection(2,250)
                for c in (3,4,5,6):header.resizeSection(c,110)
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
            self.group='';self.detail.show()
            self.refresh(self._group_page,key=self._last_group_key,index=self._group_index,advance_after=self._last_group_key);return
        if rows:self.table.setCurrentItem(self.table.topLevelItem(min(max(0,index),len(rows)-1)))
        self.views.setTabText(1,f"Funn og vurderinger ({result['scope_total']})")
        if not rows and not self.group:
            self.heading.setText('Ingen treff i valgt filter.' if result['scope_total'] else
                                 'Ingen lagrede KS-funn i valgt område – dette dokumenterer ikke kravdekning.')
        self.review_summary.setText(f"Faglig fremdrift: {result['done']} av {result['scope_total']} kildeposter ferdig vurdert · {result['scope_group_total']} funngrupper i valgt område/omfang/kildestatus · "
            f"{result['unreviewed']} ikke vurdert · {result['clarification']} krever avklaring.")
        self.progress.setText(f"Viser {self.page*data.PAGE_SIZE+1 if rows else 0}–{self.page*data.PAGE_SIZE+len(rows)} av {result['total']} "+('grupper' if result['grouped'] else 'funnposter'))
        self.progress_bar.setVisible(result['scope_total']>0)
        if result['scope_total']:
            self.progress_bar.setRange(0,100)
            self.progress_bar.setValue(100*result['done']//result['scope_total'])
            self.progress_bar.setFormat('Funnvurdering %p% – ikke kravdekning')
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
        if lev==9 and direction>0:
            self.open_combined();return
        target=overview.adjacent_level(lev,direction)
        self.level.setCurrentIndex(self.level.findData(target))

    def select_level(self,level):
        if self.worker is not None:
            with QSignalBlocker(self.level_menu):self.level_menu.setCurrentRow(self.level.currentData())
            return
        if self.session is not None and 0<=level<len(validation.LEVELS):
            self.level.setCurrentIndex(self.level.findData(level))

    def open_level_specialist(self,level):
        if level!=self.level.currentData() or not 1<=level<=9 or self.closing:return
        if self.worker is not None:
            if not self.saving:
                self._pending_level_specialist=level
                self.status.setText('Åpner spesialist etter innlasting av valgt nivå …')
            return
        if 1<=level<=8:self.open_objects()
        elif level==9:self.open_formats()

    def open_measurement(self,table):
        row=table.selected()
        if row is None:return
        if row.group in ('Dokumentreferanser (A29)','Dokumentregister (A29)'):
            self.open_references((row.raw_preview or {}).get('reference_category',''));return
        # Counts route to the selected object's actual existing specialist,
        # not a second dialog repeating the measurement and its hash.
        from app.context_navigation_v032_a34 import measurement_route
        try:
            route=measurement_route(row,self.session.choices if self.session else ())
        except ValueError as exc:
            QMessageBox.warning(self,'Objektnavigasjon',str(exc));return
        if route:
            if route.kind=='files':self.open_formats(from_measurement=True)
            else:self.open_objects(level=route.level,native_id=route.native_id)
            return
        d=QDialog(self);d.setWindowTitle(row.label);d.resize(850,600)
        layout=QVBoxLayout(d);detail=QPlainTextEdit(d);detail.setReadOnly(True)
        detail.setPlainText("\n".join((presentation.display_value(row),row.status,row.detail,row.source,"SHA-256: "+row.sha if row.sha else "")))
        layout.addWidget(detail,1)
        if self.structure_history is not None:
            target=self.structure_targets.get(assessment.signature(row))
            if target:
                events=self.structure_history.get(target['id'],[])
                detail.appendPlainText('\nFaglig status: '+assessment.label(events))
                if events:detail.appendPlainText(events[-1]['text'])
        button("Lukk",layout,d,d.reject);exec_guided(d,"review_measurement",owner=self)

    def open_combined(self):
        if self.session and self.worker is None and callable(self.combined_route) and self.guard():
            try:
                self.combined_route(self.session,self.part.currentData() or '')
                self._refresh_after_specialist(register_changed=True)
            except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
                QMessageBox.warning(self,'Samlet faglig vurdering',str(exc))

    def open_period_scope(self,item,column):
        if self.worker is not None or self.session is None:return
        scope=item.data(0,Qt.ItemDataRole.UserRole)
        if scope=='extract':part=''
        elif isinstance(scope,str) and scope.startswith('part:'):part=scope[5:]
        else:return
        index=self.part.findData(part)
        if index>=0:
            self.part.setCurrentIndex(index)
            self.period_views.setCurrentIndex(0)

    def open_unassigned(self):
        if self.unassigned or not self.session or not self.session.qa_index or self.worker is not None or not callable(self.unassigned_route) or not self.guard():return
        try:
            validation.check_revision(self.session)
            self.unassigned_route(self.session)
            self._refresh_after_specialist()
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            QMessageBox.warning(self,'Funn uten sikker arkivdel',str(exc))

    def open_checklist(self):
        if self.unassigned or not self.session or self.worker is not None or not self.guard():return
        from .checklist_v021_a15 import open_bound_checklist
        part=self.part.currentData() or ''
        def verify():
            if not self.guard() or self.part.currentData()!=part:raise ValueError('Jobb eller omfang endret.')
            validation.check_revision(self.session)
        try:
            open_bound_checklist(self,self.session,part,verify)
            self._refresh_after_specialist()
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            QMessageBox.warning(self,'Depotets sjekkliste',str(exc))

    def open_period_review(self):
        if self.worker is not None or not self.session or not self.guard() or not callable(self.period_route):return
        part=self.part.currentData() or ''
        try:
            if self.period_route(self,self.session,part):
                self.period_matrix.clear()
                self._refresh_after_specialist()
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            QMessageBox.warning(self,'Periodevurdering',str(exc))

    def open_analysis(self,theme=None):
        if self.session is None or self.worker is not None or not self.guard() or not callable(self.analysis_route):return
        # Modal child uses the active Analyse implementation; this review is
        # kept alive, so its selection, filters and cursor remain untouched.
        try:
            args=(self.session,self.part.currentData() or '')
            result=self.analysis_route(*args,theme=theme) if isinstance(theme,str) else self.analysis_route(*args)
            if result is True:
                self.views.setCurrentIndex(1)
            self.content_cache.clear()
            self._refresh_after_specialist()
        except (OSError,ValueError,RuntimeError,TypeError,AttributeError,KeyError) as exc:
            QMessageBox.warning(self,'Analyse',str(exc))

    def changed_row(self,*_):
        row=self.table.selected()
        if row and self.group:
            ctx=row.get('_a4_context') or {}
            self.detail.setPlainText(finding_detail(row,STATUSES)+'\nKontrolltype: '+str(ctx.get('kind',''))+
                '\nHovedområde: '+', '.join(validation.LEVELS[n] for n in ctx.get('levels',[]))+
                '\nM-ID: '+str(ctx.get('source_metadata_id') or ctx.get('field_metadata_id') or 'Ikke oppgitt'))
        elif row:
            self.detail.show()
            self.heading.setText(row['requirement']+' · '+row['evidence']+(' · '+row['basis'] if row['coordinated'] else ''))
            self.detail.setPlainText(row['title']+'\n'+row['requirement']+'\n'+row['evidence']+'\n'+row['basis']+'\nKilde/test: '+' | '.join(row['group'][:2])+'\nKildestatus: '+row['group'][4]+
                f"\n{row['scope_total']} kildeposter i valgt omfang; {row['count']} treff i filter. "
                f"{row['done']} ferdig vurdert, {row['clarification']} krever avklaring, {row['unreviewed']} ikke vurdert."+
                '\n\nFaglige merknader:\n'+ ('\n\n'.join(
                    STATUSES.get(n['status'],n['status'])+f" ({n['count']} kildeposter):\n"+n['comment']
                    for n in row.get('notes',[])) or 'Ingen registrert merknad.')+
                ('\nFlere merknader finnes i enkeltfunn.' if row.get('notes_truncated') else ''))
        else:self.detail.clear()
        self.remember();self._actions()

    def remember_columns(self):
        if self.prefs is not None and self._table_schema:
            self.prefs.setValue('qt/v031_a6_columns/'+self._table_schema,self.table.header().saveState())

    def remember(self):
        if self.unassigned or self.prefs is None or self.session is None or self._filling or not self._ready or self.worker is not None or self._page_result is None:return
        row=self.table.selected() or {}
        state=dict(mode=self.mode.currentData(),part=self.part.currentData(),level=self.level.currentData(),
            status=self.status_filter.currentData(),severity=self.severity.currentData(),order=self.order.currentData(),
            group=self.group,key=row.get('finding_key') or row.get('key') or '',page=self.page if self._page_result else 0,
            index=self.position()%data.PAGE_SIZE if self._page_result else 0,
            priorities=self.priorities,auto_advance=self.auto_advance.isChecked(),
            group_page=self._group_page,group_index=self._group_index)
        pref=data.preference_key(self.session)
        self.prefs.setValue(pref,json.dumps(state,ensure_ascii=False))
        if self.session.qa_index and self.session.report_sha:
            self.prefs.setValue(data.bookmark_key(self.target.uid,self.session.report_sha),pref)

    def open_selected(self):
        if self.worker is not None:return
        row=self.table.selected()
        if not row:return
        if not self.group:
            self._last_group_key=row['key'];self._group_page=self.page;self._group_index=self.position()%data.PAGE_SIZE
            self.group=row['key'];self.detail.show();self.show_summary();self.refresh(0)
        else:self.open_finding_source()

    def back_to_groups(self):
        self.group='';self.detail.show();self.show_summary()
        self.refresh(self._group_page,key=self._last_group_key,index=self._group_index)

    def toggle_details(self):
        if self.group:self.detail.setVisible(not self.detail.isVisible())

    def toggle_priority(self):
        row=self.table.selected()
        if not row or self.group or self.worker is not None:return
        key=row['key']
        if key in self.priorities:self.priorities.remove(key)
        else:self.priorities=data.priority_keys([key,*self.priorities])
        self.remember()
        with QSignalBlocker(self.order):self.order.setCurrentIndex(self.order.findData('priority'))
        self.refresh(0,key=key)

    def open_finding_source(self):
        row=self.table.selected()
        if not row or self.worker is not None or not self.guard():return
        if not self.group and row['scope_total']!=1:
            # Multiple source records require an explicit member selection.
            self.open_selected();return
        session=self.session
        try:
            if not self.group:
                params=dict(part=self.part.currentData(),level=self.level.currentData(),
                    severity=self.severity.currentData(),group=row['key'],grouped=False,
                    status='all',page=0,unassigned=self.unassigned)
                result=review_operation(self,lambda c,p:data.page(session,**params,cancelled=c))
                if result['total']!=1:raise ValueError('Velg enkeltfunn; gruppens grunnlag er endret.')
                row=result['rows'][0]
            from app.finding_navigation_v032_a32 import evidence
            model=review_operation(self,lambda c,p:evidence(session,row,cancelled=c),
                title='Kildeinnsyn',initial_message='Verifiserer eksakt lagret funn og kilde …')
            from .finding_navigation_v032_a32 import open_evidence
            open_evidence(self,session,row,model,guard=self.guard,settings=self.settings,format_source=self.format_source)
            self._refresh_after_specialist()
        except (OSError,ValueError,RuntimeError,TypeError,KeyError,sqlite3.Error) as exc:
            QMessageBox.warning(self,'Kildeinnsyn',str(exc))

    def open_xml_insight(self):
        if self.worker is not None or not self.session or not self.guard():return
        try:
            from app.xml_insight_v032_a35 import archive_ref
            from .detail_viewer_v027_a48 import open_ref
            ref,version=review_operation(self,lambda c,p:archive_ref(self.session.snapshot,self.session.report_sha,c),title='XML-innsyn')
            if self.guard():
                open_ref(self,ref,version=version,scope_id=self.part.currentData() or '',protected=(self.session.snapshot.work,))
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
            QMessageBox.warning(self,'XML-innsyn',str(exc))

    def open_finding_context(self):
        row=self.table.selected()
        if self.unassigned or not row or self.worker is not None or not self.guard():return
        if QMessageBox.question(self,'Kontekstanalyse',
            'Leser attestert arkivstruktur.xml og bygger en midlertidig lesemodell. Store XML-filer kan ta tid. Ingen ny kontroll eller endring av Source. Fortsette?')!=QMessageBox.StandardButton.Yes:return
        params=dict(part=self.part.currentData() or '',level=self.level.currentData(),severity=self.severity.currentData(),
                    group=self.group or row['key'])
        try:
            from .finding_context_v032_a35 import open_context
            if open_context(self,self.session,params,row['finding_key'] if self.group else '',guard=self.guard):
                self._refresh_after_specialist(register_changed=True)
                if callable(getattr(self,'_a35_saved',None)):self._a35_saved()
        except (OSError,ValueError,RuntimeError,TypeError,KeyError,sqlite3.Error) as exc:
            QMessageBox.warning(self,'Kontekstanalyse',str(exc))

    def edit_group(self,text_only=False):
        row=self.table.selected()
        if not row or self.worker is not None or not self.guard() or self.unassigned:return
        batches=row.get('edit_batches') or {} if not self.group else (
            {row['review_group']['id']:1} if row.get('review_group') else {})
        if not batches:return
        session=self.session;group=self.group or row['key']
        params=dict(group=group,part=self.part.currentData(),level=self.level.currentData())
        from app import review_group_revision_v032_a32 as revision
        try:
            # Present each real persisted batch identity, not merely same text.
            if len(batches)==1:
                batch_id=next(iter(batches))
            else:
                notes=row.get('edit_batch_notes') or {}
                options=[f'{key} · {n} gjeldende medlem · {notes.get(key,chr(8211))}' for key,n in batches.items()]
                chosen,ok=QInputDialog.getItem(self,'Rediger samlet merknad','Velg tidligere lagret vurderingspulje:',options,0,False)
                if not ok:return
                batch_id=chosen.split(' · ',1)[0]
            plan=review_operation(self,lambda c,p:revision.preview(session,batch_id,**params,cancelled=c))
            rows=plan['rows']; first=rows[0]
            signatures={(r['review_status'],r['review_comment'],r['include_in_ks'],r['include_in_depot']) for r in rows}
            summary=(f"Rediger tidligere samlet vurdering {batch_id} – {len(rows)} gjeldende kildeposter.\n"
                "Lagring oppretter nye historikkposter bare for de gjeldende medlemmene. "
                "Individuelt revurderte funn og uvurderte funn inngår ikke.\n")
            if text_only:
                from app import review_text_corrections_v032_a33 as corrections
                log=review_operation(self,lambda c,p:corrections.group_history(session,plan))
                summary=('Redaksjonell retting av gjeldende merknad – '+str(len(rows))+' kildeposter. Ingen endring av status, ansvarlig, vurderingsdato eller rapportvalg. Individuelt revurderte og nye funn inngår ikke.\n'+_text_log(log))
                if len({r['review_comment'] for r in rows})>1:
                    summary+='\nMedlemmene har ulike tekster. Kontroller de viste tekstene; den korrigerte teksten gjelder alle gjeldende medlemmer.'
                    first=dict(first,review_comment='')
            elif len(signatures)>1:
                summary+='Medlemmene har ulike gjeldende tekster/status/rapportvalg. Kontroller listen; ny felles tekst erstatter gjeldende valg for de viste medlemmene.\n'
                first=dict(first,review_status='',review_comment='')
            values=review_values(self,first,group_rows=rows,group_summary=summary,text_only=text_only)
            if values is None or not self.guard():return
        except (OSError,ValueError,RuntimeError,TypeError,KeyError,sqlite3.Error) as exc:
            QMessageBox.warning(self,'Rediger samlet merknad',str(exc));return
        position=self.position(); key=row.get('finding_key') or row.get('key','')
        if text_only:
            def corrected(result):
                self.content_cache.clear();self.save_feedback.setText('Tekstkorreksjon lagret – ingen ny faglig vurdering.' if result else 'Ingen tekstendring.');self.save_feedback.show()
                p,i=divmod(position,data.PAGE_SIZE);self.refresh(p,key=key,index=i,refresh_status=True)
            self.start(lambda c,p:{'correction':corrections.save_group(session,plan,**params,comment=values['comment'],user=values['user'],cancelled=c)},
                       lambda result:corrected(result['correction']),saving=True)
            return
        def done(result):
            self.content_cache.clear()
            message=f"{result['saved']} av {result['total']} reviderte kildeposter lagret."
            if result['error']:QMessageBox.warning(self,'Rediger samlet merknad',message+' '+result['error'])
            else:self.save_feedback.setText(message);self.save_feedback.show()
            p,i=divmod(position,data.PAGE_SIZE)
            self.refresh(p,key=key,index=i,refresh_status=True)
        stop=Event()
        self.start(lambda c,p:revision.save(session,plan,**params,values=values,cancelled=stop.is_set,progress=p),
                   done,saving=True,batch_stop=stop)

    def edit_individual_text(self):
        row=self.table.selected()
        if not row or not self.group or self.worker is not None or not self.guard() or not row.get('review_status') or row.get('review_group'):return
        from app import review_text_corrections_v032_a33 as corrections
        session=self.session;position=self.position();key=row['finding_key']
        try:
            plan=review_operation(self,lambda c,p:corrections.individual_preview(session,row,cancelled=c))
            current=dict(row,review_comment=plan['event']['comment'])
            values=review_values(self,current,text_only=True,group_summary='Redaksjonell retting. Status, vurderingsdato, ansvarlig og rapportvalg beholdes.\n'+_text_log(plan['history']))
            if values is None or not self.guard():return
        except (OSError,ValueError,RuntimeError,TypeError,KeyError,sqlite3.Error) as exc:
            QMessageBox.warning(self,'Tekstkorreksjon',str(exc));return
        def done(result):
            self.content_cache.clear();self.save_feedback.setText('Tekstkorreksjon lagret – ingen ny faglig vurdering.' if result['correction'] else 'Ingen tekstendring.');self.save_feedback.show()
            p,i=divmod(position,data.PAGE_SIZE);self.refresh(p,key=key,index=i,refresh_status=True)
        self.start(lambda c,p:{'correction':corrections.save_individual(session,row,plan,comment=values['comment'],user=values['user'],cancelled=c)},done,saving=True)

    def review_group(self):
        row=self.table.selected()
        if not row or self.group or self.worker is not None or not self.guard() or not self.batch_btn.isEnabled():return
        session=self.session
        params=dict(part=self.part.currentData(),level=self.level.currentData(),
                    severity=self.severity.currentData(),group=row['key'])
        try:
            plan=review_operation(self,lambda c,p:data.preview_group_batch(session,**params,cancelled=c,collective=True))
            rows=plan['rows']
            binding=plan['binding']
            counts=binding['group_counts']
            finished=sum(n for status,n in counts.items() if status and status!='requires_clarification')
            summary=(f"Omfang: {self.part.currentText()} · {params['part'] or 'Hele uttrekket'}\n"
                     f"{row['title']}\n{row['requirement']}\n{row['evidence']}\n{row['basis']}\n"
                     f"Gruppen: {sum(counts.values())} kildeposter totalt · {finished} ferdig · {counts.get('requires_clarification',0)} avklaring.\n"
                     f"Valgt pulje: {sum(r.get('source') != 'Arkade 5' for r in rows) if binding.get('coordination') else len(rows)} forekomster; {len(rows)} av {plan['total']} uvurderte kildeposter lagres. "
                     f"{plan['total']-len(rows)} uvurderte er ikke valgt.\n"
                     f"Område: {self.level.currentText()} · {self.severity.currentText()}\n"
                     f"Rapport: {session.report_rel}\nSHA-256: {binding['report_sha']}\n"
                     f"KS-indeks SHA-256: {binding['index_sha']}\n"
                     f"KS-revisjon: {binding['fingerprint']}\n"
                     f"Arkade SHA-256: {binding['arkade_sha'] or 'Ikke dokumentert / ikke relevant'}\n"
                     "Viser alle valgte funn-ID-er. Lange detaljtekster kan være avkortet; åpne enkeltfunn ved behov.")
            editor_row=rows[0]
            prior=binding.get('prior_review')
            if prior:
                summary+='\n\nKun Arkade-sammendraget gjenstår. Tidligere felles merknad er foreslått; bekreft kildeposten uten å vurdere objektene på nytt.'
                editor_row=dict(editor_row,review_status=prior['status'],review_comment=prior['comment'],
                                include_in_ks=prior['include_in_ks'],include_in_depot=prior['include_in_depot'])
            values=review_values(self,editor_row,group_rows=rows,group_summary=summary)
            if values is None or not self.guard():return
        except (ValueError,OSError,RuntimeError,sqlite3.Error) as exc:
            QMessageBox.warning(self,'Gruppebehandling',str(exc));return
        pos=self.position()
        def done(result):
            self.content_cache.clear()
            message=f"{result['saved']} av {result['total']} kildeposter lagret. {row['title']}."
            if result['error']:QMessageBox.warning(self,'Gruppebehandling',message+' '+result['error']+' Oppdater og kontroller før nytt forsøk.')
            else:
                self.save_feedback.setText(message+' Eventuelle resterende uvurderte funn krever ny forhåndsvisning.')
                self.save_feedback.show()
            page,index=divmod(pos,data.PAGE_SIZE)
            self.refresh(page,key=row['key'],index=index,refresh_status=True)
        stop=Event()
        expected={k:plan[k] for k in ('keys','total','binding')}
        self.start(lambda c,p:data.save_group(session,expected['keys'],**params,values=values,
                     expected_plan=expected,cancelled=stop.is_set,progress=p,collective=True),done,saving=True,batch_stop=stop)

    def review(self,advance):
        row=self.table.selected()
        if not row or not self.group or self.worker is not None or not self.guard():return
        from app.validation_findings_v031_a4 import save_existing
        if self.unassigned and not data.is_a33_unassigned(row,set(dict(self.session.choices))):
            QMessageBox.warning(self,'KS-funn','Funnet tilhører ikke valgt uavklart omfang.');return
        values=review_values(self,row)
        if values is None or not self.guard():return
        session=self.session;position=self.position();key=row['finding_key']
        self.status.setText('Verifiserer og lagrer eksisterende KS-vurdering …')
        def done(_):
            self.content_cache.clear()
            p,i=divmod(position,data.PAGE_SIZE)
            self.refresh(p,key=key,index=i,advance_after=key if advance else '',refresh_status=True)
        self.start(lambda c,p:save_existing(session,row,**values),done,saving=True)

    def view_changed(self,*_):
        self._actions()

    def set_content(self,rows,message):
        self.content_rows=rows
        with QSignalBlocker(self.themes):
            self.themes.clear();self.themes.addItem('Alle temaer','')
            for theme in dict.fromkeys(r.group for r in rows):
                self.themes.addItem(theme,theme)
        self.content_hint.setText(message)
        lev=0 if self.mode.currentData()=='findings' else self.level.currentData()
        self.overview_title.setText(f'{lev}. {validation.LEVELS[lev]}' if 0<=lev<len(validation.LEVELS) else '')
        hint='Se Rapportopplysninger for øvrige rapportfakta.' if self.mode.currentData()=='findings' else 'Se Måleverdier (alle) for hele grunnlaget.'
        self.overview_hint.setText(message+' · Utvalgte hovedopplysninger. '+hint if message else '')
        overview=presentation.summary_rows(rows,lev)
        if self.mode.currentData()=='findings':
            overview += [r for r in rows if r.group in ('Arkivdeler','Arkivdel')]
        self.overview_table.fill([(self.structure_cells(r),r) for r in overview])
        self.overview_selection()
        self.fill_content()

    def set_context(self,period,thematic,message):
        self.annual_counts.set_rows(period)
        if period and self.session is not None:
            from app.review_context_v031_a15 import period_comparisons
            self.period_matrix.set_comparisons(period_comparisons(self.session,self.part.currentData() or ''))
        else:self.period_matrix.clear()
        for name,rows in (('Periode og år',period),('Journaler og sammenheng',thematic)):
            table,detail,note,caption=self.context_tables[name]
            note.setText(caption+' · '+message if message else caption)
            table.fill([(presentation.cells(r),r) for r in rows])
            self.context_selection(table,detail)

    def context_selection(self,table,detail):
        row=table.selected()
        detail.setPlainText('\n'.join(x for x in (row.detail,row.source,
            'SHA-256: '+row.sha if row.sha else '') if x) if row else '')

    def fill_content(self,*_):
        theme=self.themes.currentData()
        rows=[r for r in self.content_rows if not theme or r.group==theme]
        self.content_table.fill([(self.structure_cells(r),r) for r in rows])
        if self.structure_history is not None:self.update_structure_status()
        else:self.content_selection()

    def content_selection(self,*_):
        row=self.content_table.selected()
        self.content_detail.setPlainText(self.structure_detail(row))
        self.structure_actions()

    def overview_selection(self,*_):
        row=self.overview_table.selected()
        self.overview_detail.setPlainText(self.structure_detail(row))
        self.structure_actions()

    def structure_detail(self,row):
        if row is None:return ''
        parts=[row.detail,row.source,'SHA-256: '+row.sha if row.sha else '']
        target=self.structure_targets.get(assessment.signature(row))
        if target and self.structure_history is not None:
            events=self.structure_history.get(target['id'],[])
            parts+=['Faglig status: '+assessment.label(events)]
            if events:parts += [events[-1]['text'],events[-1].get('created_at','')]
        return '\n'.join(x for x in parts if x)

    def structure_table(self):
        if self.content_tabs.currentIndex()==0:return self.overview_table
        if self.content_tabs.currentIndex()==1:return self.content_table
        return None

    def structure_cells(self,row):
        target=self.structure_targets.get(assessment.signature(row))
        if self.structure_history is None:status='—'
        elif target is None:status='Ikke entydig kildebundet'
        else:status=assessment.label(self.structure_history.get(target['id'],[]))
        group,property_name,value,technical=presentation.cells(row)
        return group,property_name,value,status,technical

    def structure_actions(self):
        if not hasattr(self,'content_table') or not hasattr(self,'level_review'):return
        ready=(self.worker is None and not self.closing and self.session is not None
               and self.structure_history is not None and self.structure_level is not None
               and self.mode.currentData()=='structure' and self.views.currentIndex()==0)
        table=self.structure_table()
        row=table.selected() if table is not None else None
        target=self.structure_targets.get(assessment.signature(row)) if row else None
        for btn in (self.level_review,self.level_review_next):btn.setEnabled(bool(ready))
        for btn in (self.row_review,self.row_review_next):
            btn.setEnabled(bool(ready and target))
            btn.setToolTip('Velg entydig kildebundet målerad i Helhetsoversikt eller Måleverdier (alle).')
        self.no_remark_review.setEnabled(bool(ready and table is not None and assessment.no_remark_candidates(
            self.structure_level,self.structure_targets,self.content_rows,self.structure_history)))
        self.no_remark_review.setToolTip('Velg eksplisitt nivå og uvurderte, beskrivende målerader. Ingen automatisk arv.')
        if ready:
            self.level_review.setToolTip('Nivåstatus: '+assessment.label(self.structure_history.get(self.structure_level['id'],[])))
            self.level_review.setText('Vurder nivå …')

    def update_structure_status(self):
        for table in (self.overview_table,self.content_table):
            for i,row in enumerate(table._values):
                value=self.structure_cells(row)[3]
                item=table.topLevelItem(i);item.setText(3,value);item.setToolTip(3,value)
                target=self.structure_targets.get(assessment.signature(row))
                state=assessment.status(self.structure_history.get(target['id'],[])) if target and self.structure_history is not None else ''
                tone={'requires_clarification':'#d6a448','context_documented':'#5ba8df','acceptable_deviation':'#359b68','follow_up':'#dd706e',assessment.NO_REMARK:'#359b68'}.get(state)
                item.setForeground(3,QBrush(QColor(tone)) if tone else QBrush())
        if self.structure_level is not None and self.structure_history is not None:
            total,finished,open_count=assessment.progress(self.structure_level,self.structure_targets,self.structure_history)
            self.structure_summary.setText(f'Strukturvurdering: {finished} av {total} ferdig · {open_count} krever avklaring/oppfølging · '
                f'{total-finished-open_count} ikke vurdert · {len(self.content_rows)-len(self.structure_targets)} rader uten entydig kildebinding. '
                f'Nivå: {assessment.label(self.structure_history.get(self.structure_level["id"],[]))}. Separat fra KS.')
        self.overview_selection();self.content_selection()
        self.structure_actions()

    def review_structure(self,is_level,advance):
        if (self.worker is not None or self.structure_history is None or self.structure_level is None
                or not self.guard()):return
        table=self.structure_table()
        row=None if is_level else table.selected() if table is not None else None
        target=self.structure_level if is_level else self.structure_targets.get(assessment.signature(row)) if row else None
        if target is None:return
        from app.identity_provider import LocalUserProfileIdentityProvider
        from .structure_assessment_v031_a19 import edit
        user=LocalUserProfileIdentityProvider().current_identity()
        if user is None:
            QMessageBox.information(self,'Brukerprofil','Registrer brukerprofil i Depotvurdering først.');return
        events=self.structure_history.get(target['id'],[])
        info=self.part.currentText()+' · '+target['label']+'\n'+target['source']+'\nSHA-256: '+target['source_sha256']
        if row is not None:info+='\n'+presentation.display_value(row)+'\n'+row.status+'\n'+row.detail
        original=next((r for r in self.content_rows if row is not None and assessment.signature(r)==assessment.signature(row)),None)
        values=edit(self,target['label'],info,events,initial_state=assessment.status(events),
                    allow_no_remark=is_level or bool(original is not None and assessment.no_remark_basis(original)))
        if values is None or not self.guard():return
        session=self.session;part=self.part.currentData() or '';level=self.level.currentData()
        rows=list(self.content_rows);previous=events[-1]['annotation_id'] if events else ''
        self.status.setText('Verifiserer kilde og lagrer faglig strukturvurdering …')
        def done(event):
            self.structure_history.setdefault(target['id'],[]).append(event)
            self.update_structure_status()
            self.status.setText('Faglig strukturvurdering lagret.')
            if advance and is_level and (level<9 or callable(self.combined_route)):self.move_level(1)
            elif advance and table is not None and row is not None:
                current=table.indexOfTopLevelItem(table.currentItem())
                for pos in range(current+1,table.topLevelItemCount()):
                    nxt=table._values[pos]
                    if assessment.signature(nxt) in self.structure_targets:
                        table.setCurrentItem(table.topLevelItem(pos));break
                else:self.status.setText('Faglig strukturvurdering lagret. Siste vurderbare rad i denne visningen.')
        self.start(lambda c,p:assessment.save(session,part,level,rows,row,*values,user,previous),done,saving=True)

    def review_no_remarks(self):
        if (self.worker is not None or self.structure_history is None or self.structure_level is None
                or self.structure_table() is None or not self.guard()):return
        from app.identity_provider import LocalUserProfileIdentityProvider
        from .structure_assessment_v031_a19 import choose_no_remarks
        user=LocalUserProfileIdentityProvider().current_identity()
        if user is None:
            QMessageBox.information(self,'Brukerprofil','Registrer brukerprofil i Depotvurdering først.');return
        session=self.session;part=self.part.currentData() or '';level=self.level.currentData()
        rows=list(self.content_rows)
        candidates=assessment.no_remark_candidates(self.structure_level,self.structure_targets,rows,self.structure_history)
        if not candidates:
            QMessageBox.information(self,'Strukturvurdering','Ingen uvurderte, egnede mål i dette omfanget.');return
        keys=choose_no_remarks(self,self.part.currentText(),self.structure_level['label'],candidates)
        if not keys or not self.guard():return
        if (self.session is not session or (self.part.currentData() or '')!=part
                or self.level.currentData()!=level):
            QMessageBox.warning(self,'Strukturvurdering','Omfanget er endret. Åpne utvalget på nytt.');return
        self.status.setText('Verifiserer og lagrer valgte strukturvurderinger …')
        def done(events):
            for event in events:
                key=event['target']['target_id']
                self.structure_history.setdefault(key,[]).append(event)
            self.update_structure_status()
            self.status.setText(f'{len(events)} direkte strukturvurderinger lagret – ingen merknad.')
        self.start(lambda c,p:assessment.save_no_remarks(session,part,level,rows,keys,user),done,saving=True)

    def open_metrics(self):
        self.views.setCurrentIndex(0)
        self.content_tabs.setCurrentIndex(1)

    def _refresh_after_specialist(self, *, register_changed=False):
        if register_changed:
            self.doc_summaries.clear();self.content_cache.clear()
        item=self.content_table.currentItem()
        oi=self.overview_table.currentItem()
        content=(self.themes.currentData(),(item.text(0),item.text(1)) if item else None,
                 (oi.text(0),oi.text(1)) if oi else None)
        row=self.table.selected() or {}
        self.refresh(self.page,key=row.get('finding_key') or row.get('key',''),
                     index=self.position()%data.PAGE_SIZE,content_selection=content,refresh_status=True)

    def open_references(self, category=""):
        if self.unassigned or not self.session or self.worker is not None or (self.mode.currentData()=='structure' and self.level.currentData() not in (0,8,9)) or not self.guard():return
        old_meta=self.session.document_meta
        session=self.session;part=self.part.currentData() or ''
        self.status.setText('Leser lagrede dokumentreferansekontroller …')
        def operation(c,p):
            controls,issues=documents.reference_controls(session,part,cancelled=c,progress=p)
            try:
                result=documents.reference_summary(session,part,cancelled=c,progress=p)
                if result is None:
                    _,_,reason=validation.document_register_status(session,cancelled=c)
                    issues=list(issues)+['A29: '+reason]
            except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
                if c():raise InterruptedError('Avbrutt')
                result=None;issues=list(issues)+['A29 utilgjengelig: '+str(exc)]
            return controls,issues,result
        def completed(value):
            controls,issues,result=value
            if not self.guard():return
            meta,db,counts=result if result is not None else (None,None,None)
            if meta:session.document_meta=meta
            self.doc_summaries[part]={'counts':counts};self.show_summary()
            from .document_references_v031_a3 import ReferenceDialog
            def prepare(parent):
                if not self.guard():return None
                if not session.inventory:
                    QMessageBox.warning(parent,'A29','Ingen verifisert A210/Siegfried-kilde. '+session.inventory_error)
                    return None
                if QMessageBox.question(parent,'Klargjør A29',
                    'Klargjøre hele dokumentregisteret fra lagret Siegfried og kildeverifisert XML? '
                    'Dette kan ta tid. Ingen ny Noark 5-/Siegfried-test.',
                    QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return None
                from app.document_index_v027_a29 import build_document_index
                from .portable_insight_v027_a52 import _run
                from app.index_activity_v030_a32 import emit
                def build(c,p):
                    validation.check_revision(session,c)
                    meta=build_document_index(session.snapshot,inventory=session.inventory,cancelled=c,
                        phase=p,progress=lambda n:emit(p,'document_run',done=n,unit='filer'))
                    validation.check_revision(session,c)
                    from dataclasses import replace
                    return (documents.reference_summary(replace(session,document_meta=meta),part,cancelled=c,progress=p),)
                answer=_run(parent,'Klargjør dokumentregister (A29)',build)
                if answer is None:return None
                if answer[0] is None:
                    QMessageBox.warning(parent,'A29','Register klargjort, men referanseavstemmingen er ikke verifisert.')
                    return None
                if not self.guard():return None
                session.document_meta=answer[0][0]
                self.doc_summaries[part]={'counts':answer[0][2]};self.show_summary()
                return answer[0]
            dialog=ReferenceDialog(self,session,part,meta,db,counts=counts,
                                   controls=controls,issues=issues,prepare=prepare, initial_category=category,
                                   return_label='← Tilbake til faglig gjennomgang')
            self.status.setText('Lagrede dokumentreferansekontroller lest – ingen ny kontroll.')
            exec_guided(dialog,'references',owner=self)
            if dialog.saved or session.document_meta!=old_meta:
                self._refresh_after_specialist(register_changed=session.document_meta!=old_meta)
        self.start(operation,completed)

    def open_formats(self, *, from_measurement=False):
        if self.unassigned or not self.session or self.worker is not None or not self.guard():return
        if not from_measurement and self.mode.currentData()=='structure' and self.level.currentData()!=9:return
        part=self.part.currentData() or ''
        session=self.session
        previous_status=self.status.text()
        def operation(c,p):
            try:
                return documents.format_table(session,cancelled=c,progress=p),''
            except (OSError,ValueError,RuntimeError,KeyError,TypeError,sqlite3.Error) as exc:
                if c():raise InterruptedError('Avbrutt')
                return [],str(exc)
        def completed(value):
            if not self.guard():return
            from .individual_analysis_v027_a46 import Noark5ControlWorkspaceV46
            d=Noark5ControlWorkspaceV46(session.snapshot,self.settings,self,initial_part=part)
            d.configure_guided_entry()
            changed=False
            def edit(row):
                nonlocal changed
                if not self.guard():raise ValueError('Aktivt uttrekk er endret.')
                from app.validation_findings_v031_a4 import save_existing
                def verify(c,p):
                    fresh=documents.format_table(session,cancelled=c,progress=p)
                    if not any(r['key']==row['key'] and r['group']==row['group'] for r in fresh):
                        raise ValueError('KS-profilfunnets evidens er endret.')
                def load_finding(c,p):
                    verify(c,p)
                    return data.page(session,cancelled=c,level=9,part='',status='all',
                        severity='all',order='severity',group=row['group'],grouped=False,page=0,anchor=row['key'])
                result=review_operation(d,load_finding)
                finding=next((r for r in result['rows'] if r['finding_key']==row['key']),None)
                if finding is None:raise ValueError('Eksakt KS-funn ikke lenger tilgjengelig.')
                values=review_values(d,finding)
                if values is None:return None
                if not self.guard():raise ValueError('Aktivt uttrekk er endret.')
                def save(c,p):
                    verify(c,p)
                    save_existing(session,finding,**values)
                    return documents.format_table(session,cancelled=c,progress=p)
                # Even an ambiguous save must refresh the parent KS projection.
                changed=True
                return review_operation(d,save,saving=True)
            chosen=d.authority.findData(self.format_source)
            if chosen>=0:d.authority.setCurrentIndex(chosen)
            d.attach_guided_ks(*value,editor=edit)
            d.attach_saved_inventory(session.inventory,session.inventory_error)
            d.bind_review_objects(session,self.guard)
            if from_measurement:d.request_all_files()
            exec_guided(d,'formats',owner=self)
            meta=d.meta
            register_changed=bool(meta and meta!=session.document_meta)
            if register_changed:session.document_meta=meta
            self._refresh_after_specialist(register_changed=register_changed)
            d.deleteLater()
        self.status.setText('Leser formatprofil og KS-vurderinger …')
        self.start(operation,completed)

    def show_matrix(self,*,all_levels=False):
        if not self.session or self.worker is not None:return
        from app.structure_review_v031_a8 import matrix
        from .structure_review_v031_a8 import matrix_dialog
        s=self.session;part=self.part.currentData() or "";lev=0 if all_levels else max(0,self.level.currentData() or 0)
        self.status.setText("Leser versjonsreferanse og individuelle kontrollutfall …")
        self.start(lambda c,p:matrix(s,lev,part,cancelled=c,progress=p),
                   lambda rows:matrix_dialog(self,rows,s.version,self.part.currentText()))

    def show_coverage(self):
        s=self.session
        if not s:return
        self.show_rows('Lagret kontrolldekning – ikke full normativ kravdekning',
            validation.control_rows(s.coverage,s.report_rel,s.report_sha,s.coverage_error,s.control_refs))

    def show_rows(self,title,rows):
        d=QDialog(self);d.setWindowTitle(title);d.resize(1050,630);l=QVBoxLayout(d)
        l.addWidget(label(title,d));table=Rows(('Område','Egenskap','Verdi','Status'),d)
        table.fill([(presentation.cells(r),r) for r in rows]);split=QSplitter(Qt.Orientation.Vertical,d);split.setChildrenCollapsible(False);split.addWidget(table)
        detail=QPlainTextEdit(d);detail.setReadOnly(True);split.addWidget(detail);split.setStretchFactor(0,3);split.setStretchFactor(1,1);l.addWidget(split,1)
        def selected(*_):
            r=table.selected()
            if r:detail.setPlainText(r.detail+'\n'+r.source+'\n'+r.sha)
        table.currentItemChanged.connect(selected);selected()
        button('Lukk',l,d,d.reject);exec_guided(d,'review_measurements',owner=self)

    def open_objects(self, *, level=None,native_id=''):
        if self.unassigned or not self.session or self.worker is not None or not self.guard():return
        lev=self.level.currentData() if level is None else level
        part=self.part.currentData() or ''
        if not 1<=lev<=8:return
        if QMessageBox.question(self,'Utforsk objekter',
            'Åpner eksisterende spesialistvisning. Ved behov kan denne klargjøre en objekt-/dokumentindeks. Fortsette?')!=QMessageBox.StandardButton.Yes:return
        try:
            review_operation(self,lambda c,p:(validation.check_revision(self.session,c),True)[1],title='Objektinnsyn')
            # Existing UI validates bound snapshot and supplies its own comments.
            if lev in range(1,9):
                from .structure_review_v031_a8 import ObjectBrowserA8
                d=ObjectBrowserA8(self.session,self,guard=self.guard,initial_kind=validation.CODES[lev-1],archive_part=part,initial_native_id=native_id)
            else:return
            exec_guided(d,'objects',owner=self)
            d.deleteLater()
            self._refresh_after_specialist()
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
