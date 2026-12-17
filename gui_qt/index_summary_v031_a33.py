"""Compact index summaries, using status aggregates rather than parsing raw text."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor,QPainter
from PySide6.QtWidgets import (QWidget,QBoxLayout,QVBoxLayout,QGroupBox,QLabel,
                               QGridLayout,QScrollArea,QPushButton,QSizePolicy)
from app.index_summary_v031_a33 import CATEGORY_LABELS,COLORS,fmt,percent,status_role,document_summary
from app.index_observation_v030_a19 import display
from app.subjob_history_v018_a9 import format_run_timestamp

def ink(widget,role):
    dark=widget.palette().base().color().lightness()<128
    colors={'success':('#177447','#7ad5a2'),'limited':('#8a6300','#e8c36d'),
            'warning':('#a14c12','#efa369'),'error':('#b72525','#f28b87')}
    return QColor(colors[role][int(dark)]) if role in colors else widget.palette().text().color()

class CoverageBar(QWidget):
    def __init__(self,parent):
        super().__init__(parent); self.counts={};self.total=0
        self.setMinimumHeight(16);self.setMaximumHeight(16)
    def set_counts(self,counts,total):
        self.counts=counts;self.total=total;self.setVisible(bool(total));self.update()
    def paintEvent(self,event):
        if not self.total:return
        painter=QPainter(self)
        n=0
        for key,color in COLORS.items():
            start=round(self.width()*n/self.total)
            n+=self.counts.get(key,0)
            end=round(self.width()*n/self.total)
            if end>start:painter.fillRect(start,0,end-start,self.height(),QColor(color))
        painter.end()

def label(text='',parent=None):
    w=QLabel(text,parent);w.setTextFormat(Qt.TextFormat.PlainText);w.setWordWrap(True)
    w.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return w

def clear(layout):
    while layout.count():
        item=layout.takeAt(0)
        if item.widget():item.widget().deleteLater()
        elif item.layout():clear(item.layout())

class SummaryPanel(QScrollArea):
    def __init__(self,parent,show_errors):
        super().__init__(parent);self.setWidgetResizable(True)
        container=QWidget(self);self.setWidget(container)
        outer=QVBoxLayout(container);self.title=label('Velg én rad',container);outer.addWidget(self.title)
        self.cards=QBoxLayout(QBoxLayout.Direction.LeftToRight);outer.addLayout(self.cards)
        self.metadata=QGroupBox('A270 Metadatasøk',container)
        self.documents=QGroupBox('A280 Dokumentfulltekst',container)
        self.cards.addWidget(self.metadata,2);self.cards.addWidget(self.documents,3)
        self.meta_layout=QVBoxLayout(self.metadata);self.doc_layout=QVBoxLayout(self.documents)
        self.meta_status=label('',self.metadata);self.meta_layout.addWidget(self.meta_status)
        self.meta_values=label('',self.metadata);self.meta_layout.addWidget(self.meta_values)
        self.meta_layout.addStretch()
        self.doc_status=label('',self.documents);self.doc_layout.addWidget(self.doc_status)
        self.metrics=label('',self.documents);self.doc_layout.addWidget(self.metrics)
        self.bar=CoverageBar(self.documents);self.doc_layout.addWidget(self.bar)
        self.legend=QGridLayout();self.doc_layout.addLayout(self.legend)
        self.explanation=label('',self.documents);self.doc_layout.addWidget(self.explanation)
        self.errors=QPushButton('Vis ekstraksjonsfeil…',self.documents);self.errors.setAutoDefault(False)
        self.errors.clicked.connect(show_errors);self.doc_layout.addWidget(self.errors)
        self.doc_layout.addStretch();outer.addStretch()
        self.errors.hide();self.bar.hide()
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if not hasattr(self,'cards'):return
        self.cards.setDirection(QBoxLayout.Direction.LeftToRight if self.viewport().width()>=850 else QBoxLayout.Direction.TopToBottom)
    def show_status(self,widget,obs,policy,fallback):
        widget.setText((display(obs,policy)+'\nSist kontrollert: '+format_run_timestamp(obs.checked_at)) if obs else fallback)
        widget.setStyleSheet('QLabel { color: '+ink(widget,status_role(obs,policy)).name()+'; font-weight: bold; }')
    def update_rows(self,jid,metadata,documents,policy='',fallbacks=('', ''),busy=False):
        self.title.setText('Markert jobb: '+jid if jid else 'Velg én rad')
        self.show_status(self.meta_status,metadata,policy,fallbacks[0] or 'Ikke undersøkt')
        self.show_status(self.doc_status,documents,policy,fallbacks[1] or 'Ikke undersøkt')
        m=metadata.summary if metadata and isinstance(metadata.summary,dict) else {}
        sources=m.get('sources',{})
        # Only fixed XML roots and numeric counts; never raw archive entries.
        if not isinstance(sources,dict):sources={}
        self.meta_values.setText('Indekserte objekter: '+fmt(m.get('objects'))+'\nIndekserte verdier: '+fmt(m.get('values'))+
            ''.join('\n'+key+': '+fmt(sources[key]) for key in ('arkivstruktur.xml','loependejournal.xml','offentligjournal.xml','endringslogg.xml') if key in sources))
        summary=document_summary(documents.summary) if documents and isinstance(documents.summary,dict) else None
        clear(self.legend)
        if not summary:
            self.metrics.setText('Behandlet: Ukjent · Med tekst: Ukjent · Gjenstående: Ukjent')
            self.explanation.setText('Strukturerte dekningstall mangler. Se tekniske detaljer eller oppdater status.')
            self.bar.set_counts({},0);self.errors.hide();return
        if summary['state']=='finished':
            verified=(not documents.historical and documents.kind!='execution'
                      and (not policy or documents.policy_key==policy))
            self.doc_status.setText(self.doc_status.text()+'\nKjørefullføring: Fullført · Indeks: '+
                                    ('Verifisert' if verified else 'Ikke nyverifisert'))
        total=summary['total'];counts=summary['counts']
        self.metrics.setText('Behandlet: '+fmt(summary['done'])+' av '+fmt(total)+' ('+percent(summary['done'],total)+')\n'
            +'Med indeksert tekst: '+fmt(summary['indexed'])+' ('+percent(summary['indexed'],total)+')\n'
            +'Gjenstående: '+fmt(summary['pending']))
        self.bar.set_counts(counts,total)
        row=0
        for key,title in CATEGORY_LABELS.items():
            n=counts.get(key,0)
            if not n:continue
            swatch=QLabel(self.documents);swatch.setFixedSize(12,12);swatch.setStyleSheet('background-color: '+COLORS[key]+';')
            self.legend.addWidget(swatch,row,0);self.legend.addWidget(label(title,self.documents),row,1)
            self.legend.addWidget(label(fmt(n)+' · '+percent(n,total),self.documents),row,2)
            row+=1
        self.explanation.setText('Dekning gjelder dokumentoppføringer med tekst, ikke fullstendighet av all tekst.'+
            (' Blokkerte mapper har ukjent fysisk filantall.' if counts.get('blocked') else '')+
            (' Tomt inventar – prosent ikke beregnet.' if not total else ''))
        errors=counts.get('error',0)
        self.errors.setText('Vis '+fmt(errors)+' ekstraksjonsfeil…')
        self.errors.setVisible(bool(errors));self.errors.setEnabled(not busy)
