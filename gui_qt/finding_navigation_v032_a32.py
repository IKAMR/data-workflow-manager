"""Finding evidence router; reuse A19/A48, A47/A49, A8 and A46 views."""
import json
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QPlainTextEdit,QComboBox,QMessageBox,QSplitter
from .validation_workspace_v030_a1 import Rows,label,button
from .window_layout_v030_a17 import exec_guided
from app.validation_presentation_v030_a2 import finding_detail
from noark5_workflow.reporting.qa_review_labels import STATUSES


def open_evidence(parent,session,row,model,*,guard,settings,format_source):
    from app.validation_workspace_v030_a1 import check_revision,CODES,LEVELS
    from .professional_review_v031_a6 import review_operation
    from app.ks_xml_evidence_v023_a19 import inspect_xml_anchor
    d=QDialog(parent);d.setWindowTitle('Funn – kilde, Noark 5-metadata og forekomster');d.resize(1210,790)
    layout=QVBoxLayout(d)
    layout.addWidget(label(str(row.get('source'))+' · '+str(row.get('test_id'))+' · '+str(row.get('severity')),d))
    split=QSplitter(Qt.Orientation.Vertical,d);split.setChildrenCollapsible(False);layout.addWidget(split,1)
    detail=QPlainTextEdit(split);detail.setReadOnly(True)
    text=finding_detail(row,STATUSES)+'\nRapport: '+session.report_rel+'\nSHA-256: '+session.report_sha
    detail.setPlainText(text);split.addWidget(detail)
    checks=model['checks'];anchors=model['anchors'];controls=model['controls']
    items=[]
    if checks:
        for c in checks:
            extras=c['payload'].get('additional_observed_values') or {}
            summary='; '.join(f'{v} ({n})' for v,n in extras.items()) if isinstance(extras,dict) else str(extras)
            items.append(((c['test_id'],c['metadata_id'],c['version'] or 'Ikke oppgitt',summary,c['path']),('check',c)))
        table=Rows(('Test-ID','M-ID','Referanseversjon','Ekstra observerte verdier (antall)','Lagret kontrollsti'),split)
        layout.addWidget(label(f'{len(checks)} lagrede sammenligninger med ekstra observerte verdier. Kan omfatte flere referanseversjoner; ikke antall XML-objekter.',d))
    elif controls:
        for c in controls:
            names={str(i['control'].get('arkade_test_name') or '') for i in c['imports']}
            items.append(((c['test_id'],' / '.join(sorted(names)),len(c['imports']),c['basis']),('control',c)))
        table=Rows(('Arkade-test','Kontrollnavn','Dokumenterte importer','Lagret kategori'),split)
        layout.addWidget(label(f'{len(controls)} unike kontrollområder i rapportgrunnlaget. Enkeltfunn vises fra valgt verifisert KS-indeks; importer slås ikke sammen.',d))
    else:
        for a in anchors['rows']:items.append(((a['file'],a['line'],a['reported_xpath'],a['object_id']),('anchor',a)))
        table=Rows(('XML-fil','Linje','Rapportert XPath','Rapportert system-ID'),split)
        layout.addWidget(label(f"{anchors['total']} dokumenterte XML-linjer. "+anchors['message']+
            (' Viser første 1000; komplett kilde kan åpnes separat.' if anchors.get('truncated_preview') else ''),d))
    table.fill(items);split.addWidget(table);split.setSizes([260,340])
    for i in range(table.columnCount()-1):
        table.resizeColumnToContents(i);table.setColumnWidth(i,min(440,max(90,table.columnWidth(i))))
    if items:table.setCurrentItem(table.topLevelItem(0))
    action=QHBoxLayout();layout.addLayout(action)
    level=QComboBox(d);level.addItem('Velg objektnivå …',0)
    for n in range(1,9):level.addItem(LEVELS[n],n)
    if len(model['levels'])==1:level.setCurrentIndex(level.findData(model['levels'][0]))
    action.addWidget(level)
    value_choice=QComboBox(d);value_choice.setToolTip('Velg en faktisk lagret ekstra verdi for oppslag i metadata')
    value_choice.setVisible(bool(checks));action.addWidget(value_choice)
    def valid():
        if not guard():raise ValueError('Jobb eller Work er endret.')
        check_revision(session)
    def run(fn):
        try:valid();fn()
        except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:QMessageBox.warning(d,'Kildeinnsyn',str(exc))
    def selected_check():
        selected=table.selected()
        return selected[1] if selected and selected[0]=='check' else None
    def mid():
        c=selected_check()
        return c.get('metadata_id','') if c else model['mid']
    def changed(*_):
        c=selected_check()
        value_choice.clear();value_choice.addItem('Alle verdier',None)
        if c:
            p=c['payload'];extra=p.get('additional_observed_values') or {}
            lines=[f"{v} – {n}" for v,n in extra.items()] if isinstance(extra,dict) else [str(extra)]
            if isinstance(extra,dict):
                for v,n in extra.items():value_choice.addItem(f'{v} ({n})',v)
                if len(extra)==1:value_choice.setCurrentIndex(1)
            detail.setPlainText(text+'\n\nLagret sammenligning – ingen ny kontroll\n'+
                c['test_id']+' · '+c['metadata_id']+' · '+(c['version'] or 'Ukjent referanseversjon')+
                '\n\nEkstra observerte verdier:\n'+'\n'.join(lines)+
                '\n\nRegistrerte standardverdier:\n'+'\n'.join(map(str,p.get('standard_values') or []))+
                '\n\nFull lagret sammenligning:\n'+json.dumps(c,ensure_ascii=False,indent=2))
            routes=session.mapping.get(c['test_id'],())
            targets=[n for n in routes if type(n) is int and 1<=n<=8]
            level.setCurrentIndex(level.findData(targets[0]) if len(targets)==1 else 0)
        elif table.selected() and table.selected()[0]=='control':
            detail.setPlainText(text+'\n\nLagret kontrollområde og kontrollkoblinger:\n'+json.dumps(table.selected()[1],ensure_ascii=False,indent=2))
        else:
            detail.setPlainText(text)
        meta.setEnabled(bool(mid()));catalogue.setEnabled(True)
        actual.setEnabled(bool(table.selected()))
    def xml():
        selected=table.selected()
        if not selected:return
        typ,a=selected
        if typ=='check':return metadata()
        if typ=='control':return test_members(a['test_id'])
        from .detail_viewer_v027_a48 import open_ref
        from app.detail_viewer_v027_a48 import source_ref
        if a.get('source_xml_sha256'):
            open_ref(d,source_ref(session.snapshot.work,a['file'],a['source_xml_sha256']),
                     line=a['line'],context=row.get('message',''))
        else:
            result=review_operation(d,lambda c,p:inspect_xml_anchor(session.snapshot.work,a,cancelled=c),
                                     title='XML-innsyn',initial_message='Leser faktisk XML-linje og hierarki …')
            detail.setPlainText(text+'\n\n'+json.dumps(result,ensure_ascii=False,indent=2))
    def test_members(test_id):
        from app.finding_navigation_v032_a32 import test_rows,evidence
        sub=QDialog(d);sub.setWindowTitle('Arkade 5 – '+test_id+' – lagrede kildeposter');sub.resize(1080,650)
        ly=QVBoxLayout(sub);status=label('',sub);ly.addWidget(status)
        t=Rows(('Kildestatus','Melding','XML-fil','Linjer'),sub);ly.addWidget(t,1)
        state={'page':0,'pages':0}
        buttons=QHBoxLayout();ly.addLayout(buttons)
        def load(page):
            try:
                valid()
                result=review_operation(sub,lambda c,p:test_rows(session,'Arkade 5',test_id,page,cancelled=c))
                state.update(page=result['page'],pages=result['pages'])
                t.fill([((r['severity'],r['message'],r.get('file',''),str(r.get('lines') or [])),r) for r in result['rows']])
                status.setText(f"{result['total']} kildeposter i valgt KS-indeks · side {result['page']+1} av {max(1,result['pages'])}. Ingen treff betyr ikke at alle importer er uten funn.")
                prev.setEnabled(state['page']>0);nxt.setEnabled(state['page']+1<state['pages'])
            except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
                QMessageBox.warning(sub,'Arkade-kildeposter',str(exc))
        def open_row():
            selected=t.selected()
            if not selected:return
            try:
                valid()
                model2=review_operation(sub,lambda c,p:evidence(session,selected,cancelled=c))
                open_evidence(sub,session,selected,model2,guard=guard,settings=settings,format_source=format_source)
            except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:QMessageBox.warning(sub,'Kildeinnsyn',str(exc))
        prev=button('← Forrige',buttons,sub,lambda:load(state['page']-1))
        nxt=button('Neste →',buttons,sub,lambda:load(state['page']+1))
        button('Vis valgt kildepost …',buttons,sub,open_row);button('Lukk',buttons,sub,sub.reject)
        t.itemDoubleClicked.connect(lambda *_:open_row());load(0)
        exec_guided(sub,'arkade_test_findings',owner=d)
        sub.deleteLater()

    def metadata():
        if not mid():raise ValueError('Ingen eksplisitt M-ID for denne raden.')
        n=level.currentData()
        if not n:raise ValueError('Velg dokumentert/relevant objektnivå før åpning av metadata.')
        if QMessageBox.question(d,'Metadata og verdier','Åpne eksisterende metadata-/forekomstvisning i valgt omfang? Ved behov klargjøres metadataindeks fra kildeverifisert XML. Ingen ny Noark-kontroll.')!=QMessageBox.StandardButton.Yes:return
        from .metadata_distribution_v027_a47 import MetadataDialog
        v=row.get('value') if not selected_check() else value_choice.currentData()
        view=MetadataDialog(session.snapshot,d,kind=CODES[n-1],part_id=model['part'],initial_search=mid(),
                            initial_value=v if isinstance(v,str) else None)
        exec_guided(view,'metadata',owner=d)
    def open_catalogue():
        from app.metadata_reference_v027_a49 import ReferenceContext
        from .metadata_reference_v027_a49 import CatalogueDialog
        ref=ReferenceContext(session.version,report=session.snapshot.report,report_ref=session.report_rel,report_sha=session.report_sha)
        view=CatalogueDialog(ref,d);view.search.setText(mid())
        c=selected_check()
        if c and c['version'] and view.version.findData(c['version'])>=0:view.version.setCurrentIndex(view.version.findData(c['version']))
        exec_guided(view,'metadata_catalogue',owner=d)
    def dwm_test():
        from app.individual_analysis_v027_a46 import bind_context,read_bound_test
        from .detail_viewer_v027_a48 import open_work
        c=selected_check();tid=c['test_id'] if c else str(row.get('test_id') or '')
        def read(cancel,progress):
            ctx=bind_context(session.snapshot,cancelled=cancel)
            return read_bound_test(ctx,tid,cancelled=cancel)
        result,available,rel,digest=review_operation(d,read,title='DWM-test',initial_message='Verifiserer lagret A130-testresultat …')
        if result is None:raise ValueError('Testen finnes ikke i rapportens lagrede A130-master.')
        open_work(d,session.snapshot.work,rel,digest,context=tid)
    def source():
        from .detail_viewer_v027_a48 import open_work
        if not model['sha']:raise ValueError('Kildeposten har ingen verifisert direkte filreferanse i KS-indeksen.')
        open_work(d,session.snapshot.work,model['reference'],model['sha'],context=str(row.get('test_id')))
    def objects():
        n=level.currentData()
        oid=str(model['raw'].get('object_id') or '')
        if not oid:raise ValueError('Ingen dokumentert system-ID i funnet.')
        if QMessageBox.question(d,'Se objekt','Åpne eksisterende objektvisning med rapportert system-ID? Ved behov klargjøres objektindeks i Work, ingen ny kontroll.')!=QMessageBox.StandardButton.Yes:return
        from .structure_review_v031_a8 import ObjectBrowserA8
        if len(oid)>240:raise ValueError('Rapportert system-ID er for lang til eksakt objektnavigasjon.')
        view=ObjectBrowserA8(session,d,guard=guard,initial_kind=CODES[n-1] if n else '',archive_part=model['part'],initial_native_id=oid)
        exec_guided(view,'objects',owner=d)
    def formats():
        from .individual_analysis_v027_a46 import Noark5ControlWorkspaceV46
        view=Noark5ControlWorkspaceV46(session.snapshot,settings,d,initial_puid=model['puid'],initial_part=model['part'])
        view.configure_guided_entry();view.attach_saved_inventory(session.inventory,session.inventory_error)
        index=view.authority.findData(format_source)
        if index>=0:view.authority.setCurrentIndex(index)
        exec_guided(view,'formats',owner=d)
    actual=button('Vis valgt kontroll / XML-linje …',action,d,lambda:run(xml))
    meta=button('Metadata, verdier og forekomster …',action,d,lambda:run(metadata))
    catalogue=button('M-ID / standardverdier …',action,d,lambda:run(open_catalogue))
    more=QHBoxLayout();layout.addLayout(more)
    source_button=button('Åpne lagret kilderapport …',more,d,lambda:run(source));source_button.setEnabled(bool(model['sha']))
    object_button=button('Vis rapportert system-ID …',more,d,lambda:run(objects));object_button.setEnabled(bool(model['raw'].get('object_id')))
    if checks or (str(row.get('source','')).startswith('DWM') and not controls):
        button('Vis lagret DWM-test …',more,d,lambda:run(dwm_test))
    if model['puid']:button('Vis PUID / filer …',more,d,lambda:run(formats))
    button('← Tilbake til funn',more,d,d.reject)
    table.currentItemChanged.connect(changed);table.itemDoubleClicked.connect(lambda *_:run(xml))
    changed()
    exec_guided(d,'finding_source',owner=parent)
    d.deleteLater()
