"""Multi-job coverage; selection is a frozen list of job identities."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QAbstractItemView, QMessageBox, QComboBox, QFileDialog)
from app.document_coverage_v030_a20 import inspect_jobs, combine, summarize
from .portable_insight_v027_a52 import _button, _run
from .detail_viewer_v027_a48 import plain
from .index_windows_v030_a17 import open_dialog
from .window_layout_v030_a17 import fit_window,fit_table


def show_batch(parent, jobs, errors=(), *, limits):
    result=_run(parent,'Undersøk dokumentdekning',lambda c,p:inspect_jobs(jobs,limits=limits,cancelled=c,progress=p))
    if result is None: return
    rows=tuple(result)+tuple(errors)
    dialog=QDialog(parent); dialog.setWindowTitle('Dokumentdekning – valgt jobbutvalg')
    layout=QVBoxLayout(dialog)
    combined=combine(r[2] for r in rows)
    fmt=lambda n: 'Ukjent' if n is None else f'{n:,}'.replace(',',' ')
    layout.addWidget(plain(f"{combined['known_jobs']} av {combined['jobs']} jobber med kjent indeksstatus. "
        'Summer gjelder kjente jobber; blokkerte mapper har ukjent fysisk filantall. For nytt forsøk på feilede filer: Åpne Innsyn for valgt jobb, deretter Dokumentfulltekst og Dokumentstatus.',dialog))
    layout.addWidget(plain(' · '.join(title+': '+fmt(combined[key]) for title,key in (
        ('Oppføringer','total'),('Med tekst','indexed'),('Avgrenset (herav)','limited'),
        ('Venter','pending'),('Utelatt','omitted'),('Blokkert','blocked'))),dialog))
    table=QTableWidget(len(rows),9,dialog)
    table.setHorizontalHeaderLabels(('Jobb','Oppføringer','Med tekst','Avgrenset','Venter','Utelatt','Blokkert','Fysiske filer','Status / melding'))
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    layout.addWidget(table,1)
    for i,(jid,plan,status,error) in enumerate(rows):
        values=summarize(status)
        for col,v in enumerate((jid,*(fmt(values[k]) for k in ('total','indexed','limited','pending','omitted','blocked','physical')),
                               error or status.get('state','ukjent'))):
            item=QTableWidgetItem(str(v)); item.setToolTip(str(v)); table.setItem(i,col,item)
    fit_window(dialog,'batch_coverage',width=1350,height=620)
    fit_table(table,'batch_coverage',flexible=8,numeric=(1,2,3,4,5,6,7),compact=(1,2,3,4,5,6,7))
    row=QHBoxLayout()
    from .document_index_v027_a53 import LABELS
    from app.document_coverage_v030_a20 import export_many
    from app.context_log_v030_a18 import protected_roots
    protected=protected_roots(parent.window.api)
    filter_box=QComboBox(dialog);filter_box.addItem('Alle statuser','')
    for key,label in LABELS.items(): filter_box.addItem(label,key)
    row.addWidget(filter_box)
    def export_all():
        if QMessageBox.question(dialog,'Eksporter dekning','Eksporter alle valgte jobber med valgt statusfilter? Ukjente jobber merkes separat. CSV uten dokumenttekst kan inneholde interne stier og feilårsaker.',
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        target,_=QFileDialog.getSaveFileName(dialog,'Velg ny CSV utenfor arkivområder','dokumentdekning.csv','CSV (*.csv)')
        if not target:return
        state=filter_box.currentData() or ''
        result=_run(dialog,'Eksporter alle valgte jobber',lambda c,p:export_many(rows,target,state=state,cancelled=c,protected=protected))
        if result is not None: QMessageBox.information(dialog,'Eksport',f'{result[0]} oppføringer, {result[1]} jobber med ukjent dekning.')
    _button(dialog,row,'Eksporter jobbutvalg…',export_all)
    def selected():
        sel=table.selectionModel().selectedRows()
        return rows[sel[0].row()] if len(sel)==1 else None
    def open_one():
        value=selected()
        if not value or not summarize(value[2])['known']:
            QMessageBox.information(dialog,'Dokumentdekning','Valgt jobb har ingen tilgjengelig indeksdekning.');return
        from .document_index_v027_a53 import CoverageDialog
        coverage=CoverageDialog(value[1],dialog,read_only=True)
        open_dialog(coverage)
    _button(dialog,row,'Vis filer / eksporter valgt jobb…',open_one)
    row.addStretch();_button(dialog,row,'Lukk',dialog.reject);layout.addLayout(row)
    open_dialog(dialog)
