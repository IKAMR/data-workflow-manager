"""Context investigation and explicit subset KS comment, using existing editor."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QComboBox,QPushButton,
    QTreeWidget,QTreeWidgetItem,QPlainTextEdit,QSplitter,QMessageBox)
from app import finding_context_v032_a35 as data
from app import xml_insight_v032_a35 as xml
from app import detail_viewer_v027_a48 as viewer
from .window_layout_v030_a17 import exec_guided
from .professional_review_v031_a6 import review_operation,review_values


def open_context(parent,session,params,only_key='',*,guard):
    if not guard():return False
    def load(c,p):
        pop=data.population(session,**params,only_key=only_key,cancelled=c)
        ref,version=xml.archive_ref(session.snapshot,session.report_sha,cancelled=c)
        index=viewer.prepare(ref,cancelled=c,progress=p,protected=(session.snapshot.work,))
        try:
            members=data.analyze(index,pop['rows'],cancelled=c)
            viewer.check(c)
            return index,version,pop,members
        except BaseException:
            index.close();raise
    index,version,pop,members=review_operation(parent,load,title='Kontekstanalyse',initial_message='Verifiserer lagrede funn og XML-kilde …')
    changed=False
    try:
        d=QDialog(parent);d.setWindowTitle('Kontekstanalyse – valgte funn');d.resize(1250,800)
        lay=QVBoxLayout(d)
        intro=QLabel(f"{len(members)} av {pop['total']} kildeposter · "+('Avgrenset til første 1 000 kildeposter. ' if pop['truncated'] else '')+
            'Alle vurderingsstatuser i valgt gruppe/omfang. Registrerte roller er ikke bevis for ansvar eller skyld. Leder utledes ikke fra dokumentflyt. Personnavn vises lokalt; forslag er uten navn.',d)
        intro.setWordWrap(True);lay.addWidget(intro)
        bar=QHBoxLayout();lay.addLayout(bar)
        bar.addWidget(QLabel('Grupper etter:',d));dimension=QComboBox(d);dimension.addItems(list(data.DIMENSIONS));bar.addWidget(dimension,1)
        split=QSplitter(Qt.Orientation.Vertical,d);lay.addWidget(split,1)
        groups=QTreeWidget(split);groups.setRootIsDecorated(False);groups.setAlternatingRowColors(True)
        groups.setHeaderLabels(('Registrert verdi / kontekst','Kildeposter','Unike objekter','Unike mapper','Unike registreringer','Uvurderte med sikker kobling'))
        for i,w in enumerate((410,100,110,110,140,190)):groups.setColumnWidth(i,w)
        table=QTreeWidget(split);table.setRootIsDecorated(False);table.setAlternatingRowColors(True)
        table.setHeaderLabels(('System-ID','Nivå / kilde','Linje','Vurdering','Kobling'))
        for i,w in enumerate((310,250,80,130,350)):table.setColumnWidth(i,w)
        details=QPlainTextEdit(split);details.setReadOnly(True);split.setSizes([240,270,180])
        foot=QHBoxLayout();lay.addLayout(foot)
        info=QLabel('',d);info.setWordWrap(True);foot.addWidget(info,1)
        source=QPushButton('Vis valgt objekt i XML …',d);foot.addWidget(source)
        save=QPushButton('Samlet faglig merknad for delgruppen …',d);foot.addWidget(save)
        close=QPushButton('Lukk',d);foot.addWidget(close);close.clicked.connect(d.accept)
        def selection(widget):
            item=widget.currentItem()
            return item.data(0,Qt.ItemDataRole.UserRole) if item else None
        def fill_members(*_):
            g=selection(groups)
            table.clear();details.clear()
            for m in (g['members'] if g else []):
                r=m['row'];item=QTreeWidgetItem([str(r.get('object_id') or '–'),
                    m.get('kind','–')+' · '+str(r.get('source','')),str(m.get('line','–')),
                    r.get('review_status') or 'Ikke vurdert',m['reason'] or 'Eksakt XML-kobling'])
                item.setData(0,Qt.ItemDataRole.UserRole,m);table.addTopLevelItem(item)
            keys=g['keys'] if g else []
            save.setEnabled(bool(keys) and not changed)
            info.setText(f'{len(keys)} uvurderte kildeposter med sikker kobling. Maks 100 per bekreftet lagring. Andre vurderinger beholdes.')
            if table.topLevelItemCount():table.setCurrentItem(table.topLevelItem(0))
        def fill_groups(*_):
            groups.clear()
            for g in data.groups(members,dimension.currentText()):
                item=QTreeWidgetItem([g['title'],str(len(g['members'])),str(g['objects']),str(g['cases']),str(g['registrations']),str(len(g['keys']))])
                item.setData(0,Qt.ItemDataRole.UserRole,g);groups.addTopLevelItem(item)
            if groups.topLevelItemCount():groups.setCurrentItem(groups.topLevelItem(0))
            fill_members()
        def selected(*_):
            m=selection(table);source.setEnabled(bool(m and m['node']))
            if not m:details.clear();return
            r=m['row'];details.setPlainText(str(r.get('message') or '')+'\n'+str(r.get('finding_key'))+'\n'+m['reason']+'\n'+
                '\n'.join(f'{k}: '+(' | '.join(v) if v else 'Ikke registrert') for k,v in m['values'].items())+
                '\nKilde: '+str(r.get('source_ref') or '')+'\nXML SHA-256: '+index.digest)
        def open_xml(*_):
            m=selection(table)
            if not m or not m['node'] or not guard():return
            from .detail_viewer_v027_a48 import DetailDialog
            child=DetailDialog(index.ref,d,existing_index=index,initial_node=m['node'],version=version,
                context='Eksakt arkivobjekt – kontekstanalyse')
            try:exec_guided(child,'context_xml',owner=d)
            finally:child.deleteLater()
        def save_group():
            nonlocal changed
            g=selection(groups)
            if not g or not g['keys'] or changed or not guard():return
            keys=g['keys'][:data.review.GROUP_BATCH_SIZE]
            try:
                plan=review_operation(d,lambda c,p:data.preview(session,index,keys,**params,cancelled=c))
                summary=(f"Valgt kontekstdimensjon: {dimension.currentText()}. {len(keys)} av {len(g['members'])} kildeposter i delgruppen. "
                    "Kun eksplisitt valgte uvurderte kildeposter; ingen Arkade-sammendrag eller tidligere vurderinger følger automatisk. "
                    "Registrerte felt viser sammenheng, ikke hvem som er ansvarlig for avviket.")
                first=dict(plan['rows'][0],review_comment=f'{len(keys)} kildeposter undersøkt i sammenheng med registrert {dimension.currentText().lower()}. ')
                values=review_values(d,first,group_rows=plan['rows'],group_summary=summary)
                if values is None or not guard():return
                result=review_operation(d,lambda c,p:data.save(session,index,plan,**params,values=values,cancelled=c,progress=p),saving=True)
                changed=True
                QMessageBox.information(d,'Samlet merknad',f"{result['saved']} av {result['total']} kildeposter lagret. "+result['error']+' Åpne ny analyse for gjenværende funn.')
                d.accept()
            except (ValueError,OSError,RuntimeError,TypeError,KeyError) as exc:
                QMessageBox.warning(d,'Samlet merknad',str(exc))
        dimension.currentIndexChanged.connect(fill_groups)
        groups.currentItemChanged.connect(fill_members);table.currentItemChanged.connect(selected)
        source.clicked.connect(open_xml);table.itemDoubleClicked.connect(open_xml);save.clicked.connect(save_group)
        fill_groups()
        try:exec_guided(d,'finding_context',owner=parent)
        finally:d.deleteLater()
        return changed
    finally:index.close()
