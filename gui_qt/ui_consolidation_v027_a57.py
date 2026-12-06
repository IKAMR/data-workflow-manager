"""Consolidate existing Qt routes, without adding execution or persistence APIs."""
from __future__ import annotations


def selected_key(tree):
    from PySide6.QtCore import Qt
    item = tree.currentItem()
    if item is None or item.isHidden() or not item.isSelected():
        return None
    return item.data(0, Qt.ItemDataRole.UserRole)


def run_summary(event, job_id, timestamp):
    """Describe the saved execution outcome, never a professional decision."""
    status = getattr(event, 'execution_status', '')
    ok = getattr(event, 'execution_ok', None)
    if status == 'completed':
        outcome = ('Utført – teknisk OK' if ok is True else
                   'Utført – teknisk ikke OK' if ok is False else 'Utført – teknisk utfall ukjent')
    else:
        outcome = {'blocked':'Blokkert', 'exception':'Feil under kjøring'}.get(status,'Ukjent teknisk status')
    return ('\n'.join((f'{job_id} · {event.operation_name}',
                       'Kjøringsstatus: '+outcome, 'Tid: '+timestamp,
                       f'Registrerte resultatfiler/-mapper: {len(event.work_results)}',
                       'Advarsler: '+str(getattr(event,'warning_count','Ukjent')), '',
                       str(event.message or ''), '',
                       'Teknisk kjøring er ikke faglig depotgodkjenning.',
                       'Deljobb: '+str(event.operation_id), 'Kjørings-ID: '+str(event.run_id))))


def checkpoint_context(details, event):
    """Current workflow state, explicitly separate from a historical event."""
    job = details.job
    matches = [op for op in details.operations if op.operation_id == event.operation_id]
    if len(matches) != 1:
        return ''
    op = matches[0]
    state = ('Fullført' if op.completed else 'Ikke fullført')
    lines = ['\n\nGjeldende jobbstatus (ikke historisk kjøringsresultat):',
             'Deljobb i lagret arbeidsflyt: ' + state]
    message = str(getattr(details, 'message', '') or '')
    if 'Kunne ikke lagre autoritativ jobbstatus i Work' in message:
        lines.append('Lagringsfeil i arbeidsflyten: ' + message)
        lines.append('Teknisk OK i historikken betyr ikke at deljobben er lagret som fullført.')
    return '\n'.join(lines)


def refresh(window):
    """Only inspect widget/selection state; no new Work probe or timer."""
    from . import navigation_v027_a45 as nav
    if not getattr(window,'_a57_ui_installed',False):
        return
    busy = nav.busy(window); jid = nav.selected(window)
    for kind, tree, button in window._a57_details:
        key = selected_key(tree)
        button.setEnabled(bool(not busy and jid and key and (kind!='job' or key==jid)))
    # The existing primary control still owns Start/Continue and all gates.
    # Remove only its duplicate read-only route when the four entry grid exists.
    primary = getattr(window,'_a2_overview_start',None)
    if primary is not None and window._a57_analysis_entry:
        # The inherited A44 policy records its decision during normal refresh.
        # Never repeat job_details/Work access just to set a button's visibility.
        kind = getattr(window,'_a57_primary_kind',None)
        visible = not (kind=='results' and jid)
        if primary.isHidden() == visible:
            primary.setVisible(visible)


def _containing_layout(layout, widget):
    if layout is None:
        return None
    if layout.indexOf(widget) >= 0:
        return layout
    for i in range(layout.count()):
        child = layout.itemAt(i).layout()
        if child is not None:
            found = _containing_layout(child,widget)
            if found is not None:
                return found
    return None


def _add_details(window, kind, tree, anchor, route):
    if tree is None or anchor is None or anchor.parentWidget() is None:
        return None
    from PySide6.QtWidgets import QPushButton
    host = anchor.parentWidget()
    layout = _containing_layout(host.layout(),anchor)
    if layout is None or not callable(getattr(layout,'insertWidget',None)):
        return None
    from . import navigation_v027_a45 as nav
    button = QPushButton('Detaljer…',host)
    button.setObjectName('a57_'+kind+'_details')
    button.setToolTip('Åpne detaljer for valgt rad, uten kjøring eller lagring.')
    button.setAutoDefault(False)
    def activate():
        key = selected_key(tree)
        jid = nav.selected(window)
        if not key or not jid or nav.busy(window) or (kind=='job' and key!=jid):
            return
        route(key)
    button.clicked.connect(activate)
    layout.insertWidget(layout.indexOf(anchor)+1,button)
    tree.itemSelectionChanged.connect(lambda:refresh(window))
    return kind,tree,button


def install(window):
    if getattr(window,'_a57_ui_installed',False) or not getattr(window,'_a45_navigation_installed',False):
        return
    from PySide6.QtWidgets import QPushButton,QMenu
    from PySide6.QtCore import Qt
    from . import navigation_v027_a45 as nav
    window._a57_details=[]
    page=getattr(window,'_a2_overview_page',None)
    entry=page.findChild(QPushButton,'a45_workspace_analysis') if page is not None else None
    window._a57_analysis_entry=entry is not None
    # Keep the four primary entries intact; the existing Funnvurdering is a
    # different specialist task, not an alias for guided KS.
    qa=getattr(window,'a3_basic_qa_button',None)
    if qa is not None:
        qa.setText('Funnvurdering…')
        qa.setToolTip('Registrer kildefunn og lag faglige rapportutkast. Separat fra veiledet kvalitetssikring.')
    for kind,tree,anchor,route in (
            ('job',getattr(window,'jobs_tree',None),getattr(window,'job_add_button',None),lambda key:nav.job_details(window,key)),
            ('plan',getattr(window,'workflow_tree',None),getattr(window,'subjob_check_button',None),lambda key:nav.planned_details(window,key)),
            ('run',getattr(window,'run_history_tree',None),getattr(window,'a11_result_button',None),lambda key:nav.run_details(window,key))):
        item=_add_details(window,kind,tree,anchor,route)
        if item: window._a57_details.append(item)
    # Job/workflow already have domain-specific context menus. Do not replace
    # them or discard actions. History had no custom menu; add read-only ones.
    history=getattr(window,'run_history_tree',None)
    if history is not None and history.contextMenuPolicy()==Qt.ContextMenuPolicy.DefaultContextMenu:
        def context(point):
            item=history.itemAt(point)
            if item is None or item.isHidden() or nav.busy(window): return
            history.setCurrentItem(item)
            key=selected_key(history); jid=nav.selected(window)
            if not key or not jid: return
            try: ident=nav.identity(window,jid)
            except (AttributeError,KeyError,OSError,RuntimeError,ValueError): return
            menu=QMenu(history)
            def guarded(callback):
                if nav.same_job(window,ident) and selected_key(history)==key:
                    callback(key)
            menu.addAction('Detaljer…',lambda:guarded(lambda k:nav.run_details(window,k)))
            menu.addAction('Logg…',lambda:guarded(window._a11_open_history_log))
            menu.addAction('Resultater…',lambda:guarded(window._a11_open_history_results))
            menu.exec(history.viewport().mapToGlobal(point))
        history.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        history.customContextMenuRequested.connect(context)
    window._a57_ui_installed=True
    refresh(window)
