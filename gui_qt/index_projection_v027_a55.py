"""Last checked index status on existing Basic and Advanced job surfaces.

No filesystem access on refresh/timer; cached observations are scoped to the
persistent job UID and Work path and are never claims of live coverage.
"""
from app.index_status_v027_a55 import identity
from app.index_observation_v030_a19 import Store,policy_key
from app.index_policy_v027_a54 import from_settings
import sqlite3


def current_key(window):
    try:return policy_key(from_settings(window.api.settings))
    except (AttributeError,ValueError,TypeError):return ''

from app.index_execution_v027_a55 import A270,A280
from app.workflow_dependencies_v022_a7 import DOCUMENT_REGISTER_ID as A265
from app.subjob_history_v018_a9 import format_run_timestamp


def remember(window,view,operation,observation):
    if not hasattr(window,'_a55_index_cache'): window._a55_index_cache={}
    key=identity(view)
    if all(key):
        window._a55_index_cache[key,operation]=observation
        store=getattr(window,'_a55_observation_store',None)
        if store:
            try:store.remember(key,operation,observation)
            except (OSError,ValueError,sqlite3.Error):pass # status remains in memory
    refresh(window)


def completed_index_operations(window, view):
    """Saved workflow status, not verification that an index is still usable."""
    if view is None or getattr(view, 'status', '') not in ('Ferdig', 'Venter ved kontrollpunkt', 'Feil', 'Kjører'):
        return frozenset()
    try:
        details = window.api.job_details(view.job_id)
        return frozenset(op.operation_id for op in details.operations
                         if op.completed and op.operation_id in (A265, A270, A280))
    except (AttributeError, KeyError, RuntimeError, OSError, ValueError):
        return frozenset()


def index_display(op, completed, observation, current_policy=""):
    observed_label=observation.label.replace('Gjennomgått – med feil','Fullført med ekstraksjonsfeil') if observation else ''
    if observation and getattr(observation,'kind','')=='execution' and observed_label!='Pågår':
        observed_label='Kjøring: '+observed_label
    if observation and getattr(observation,'historical',False):
        observed_label='Sist kontrollert (historisk): '+observed_label
    if observation and current_policy and getattr(observation,'policy_key','') and observation.policy_key!=current_policy:
        observed_label+=' · endret policy'
    if op in completed:
        label = 'Deljobb fullført'
        tip = 'Lagret kjørestatus. Ikke en ny kontroll av indeksfiler.'
        if observation:
            return label + (' · ' if getattr(observation,'historical',False) else ' · sist kontrollert: ') + observed_label, tip + '\n' + observation.detail
        return label, tip + ' Åpne Indeksstatus og klargjøring for verifisering.'
    if observation:
        return observed_label, observation.detail
    return 'Ikke undersøkt', 'Åpne Indeksstatus og klargjøring for kontroll.'


def document_plan_status(details, job_status):
    """Plan/cursor evidence only; readiness is independently checked in trinn 6."""
    op=next((o for o in details.operations if o.operation_id==A265),None)
    if op is None:return 'Ikke planlagt'
    if op.completed:return 'Deljobb fullført (historisk)'
    if getattr(op,'failure_message',''):return 'Feilet / sperret (historisk)'
    next_op=next((o for o in details.operations if not o.completed),None)
    if next_op is op:
        if job_status=='Kjører':return 'Pågår'
        if job_status=='Avbrutt':return 'Avbrutt (historisk)'
        if job_status=='Feil':return 'Feilet / sperret (historisk)'
    return 'Planlagt – ikke dokumentert fullført'


def refresh(window):
    if not getattr(window,'_a55_index_installed',False): return
    from PySide6.QtCore import Qt
    from .navigation_v027_a45 import selected
    try: views={v.job_id:v for v in window.api.workspace().jobs}
    except (AttributeError,RuntimeError,ValueError): return
    cache=window._a55_index_cache
    completed = {}
    running = {}
    def saved(view):
        if view.job_id not in completed:
            completed[view.job_id] = completed_index_operations(window, view)
            if view.status=='Kjører':
                try:
                    operations=window.api.job_details(view.job_id).operations
                    next_op=next((o.operation_id for o in operations if not o.completed),None)
                    if next_op in (A265,A270,A280): running[view.job_id]=next_op
                except (AttributeError,KeyError,RuntimeError,OSError,ValueError): pass
        return completed[view.job_id]
    policy=current_key(window)
    def text(view,op):
        if not view: return 'Ikke undersøkt',''
        if str(getattr(view,'status','')).startswith('Frakoblet') or view.job_id in getattr(window.api,'_unavailable_work_ids',()): return 'Work frakoblet',''
        obs=cache.get((identity(view),op))
        done=saved(view)
        label, tip = index_display(op, done, obs, policy)
        if running.get(view.job_id)==op:
            label='Pågår'
            tip='Aktuell deljobb kjører. Tidligere observasjoner er historiske.'+('\n'+obs.detail if obs else '')
        elif op in done and obs and obs.kind=='execution' and ('feil' in obs.label.casefold() or 'avbrutt' in obs.label.casefold()):
            label='Deljobb fullført · tidligere feil (historisk)'
            tip='Lagret kjøremarkør; tidligere feil beholdes som historikk. Åpne indeksstatus for å verifisere dagens artefakt.\n'+obs.detail
        if obs:
            tip += '\nRapport SHA-256: '+(obs.report_sha256 or 'ukjent')+' · revisjon: '+(obs.revision or 'ukjent')+' · '+obs.kind+'\nSist kontrollert (lokal tid): '+format_run_timestamp(obs.checked_at)+'\nLagret: '+obs.checked_at
        return label, tip
    tree=getattr(window,'jobs_tree',None)
    if tree is not None:
        for i in range(tree.topLevelItemCount()):
            item=tree.topLevelItem(i); view=views.get(item.data(0,Qt.ItemDataRole.UserRole))
            for col,op in zip(window._a55_columns,(A270,A280)):
                label,tip=text(view,op)
                if item.text(col)!=label: item.setText(col,label)
                if item.toolTip(col)!=tip: item.setToolTip(col,tip)
    label=getattr(window,'_a55_basic_label',None)
    if label is not None:
        view=views.get(selected(window))
        label.setVisible(view is not None)
        if view:
            m,mt=text(view,A270); d,dt=text(view,A280)
            try:a265=document_plan_status(window.api.job_details(view.job_id),view.status)
            except (AttributeError,KeyError,RuntimeError,OSError,ValueError):a265='Planstatus ukjent'
            content='A265 dokumentregister: '+a265+' · Se trinn 6 | A270 '+m+' | A280 '+d
            if label.text()!=content: label.setText(content)
            label.setToolTip(mt+'\n'+dt)


def install(window):
    if getattr(window,'_a55_index_installed',False): return
    tree=getattr(window,'jobs_tree',None)
    if tree is None: return
    from PySide6.QtWidgets import QLabel,QPushButton,QHBoxLayout,QHeaderView
    from PySide6.QtCore import Qt
    from .insight_preparation_v027_a52 import open_prepare
    window._a55_observation_store=Store()
    try:window._a55_index_cache=window._a55_observation_store.load()
    except (OSError,ValueError,sqlite3.Error):window._a55_index_cache={}
    first=tree.columnCount(); tree.setColumnCount(first+2)
    window._a55_columns=(first,first+1)
    for col,title in zip(window._a55_columns,('A270 status','A280 status')):
        tree.headerItem().setText(col,title)
        tree.header().setSectionResizeMode(col,QHeaderView.ResizeMode.Interactive)
        tree.setColumnWidth(col,175)
    page=getattr(window,'_a2_overview_page',None)
    if page is not None and page.layout() is not None:
        row=QHBoxLayout(); label=QLabel(page); label.setWordWrap(True); label.setTextFormat(Qt.TextFormat.PlainText)
        button=QPushButton('Indeksstatus og klargjøring…',page); button.clicked.connect(lambda:open_prepare(window))
        row.addWidget(label,1); row.addWidget(button); page.layout().insertLayout(1,row)
        window._a55_basic_label=label
    window._a55_index_installed=True
    refresh(window)
