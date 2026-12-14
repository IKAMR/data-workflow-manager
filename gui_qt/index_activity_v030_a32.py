"""Shared activity cards for read-only status, preflight and preparation."""
from datetime import datetime
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar
from app.index_activity_v030_a32 import Activity
from .detail_viewer_v027_a48 import plain


def duration(seconds):
    hours, rest = divmod(int(max(seconds,0)),3600)
    minutes, secs = divmod(rest,60)
    return f'{hours:02d}:{minutes:02d}:{secs:02d}'


class ActivityPanel(QWidget):
    def __init__(self,parent):
        super().__init__(parent)
        self.record = None
        from .index_windows_v030_a17 import root
        owner=root(parent) or parent
        if not hasattr(owner,'_a32_activity_records'): owner._a32_activity_records=[]
        self.records=owner._a32_activity_records
        layout = QVBoxLayout(self); layout.setContentsMargins(0,0,0,0)
        self.phase = plain('Ingen aktiv indeksoperasjon', self); layout.addWidget(self.phase)
        self.bar = QProgressBar(self); self.bar.setTextVisible(True); layout.addWidget(self.bar)
        cards = QHBoxLayout()
        self.elapsed = plain('',self); self.signal = plain('',self); self.measured = plain('',self)
        for widget,color in ((self.elapsed,"#174575"),(self.signal,"#334155"),(self.measured,"#334155")):
            widget.setProperty('dwmProgressCard', True)
            widget.setStyleSheet('QLabel {background-color: '+color+'; color: white; padding: 8px; border-radius: 8px; font-weight: bold;}')
            cards.addWidget(widget,1)
        layout.addLayout(cards)
        self.timer = QTimer(self); self.timer.setInterval(500); self.timer.timeout.connect(self.render)
        self.hide()

    def begin(self,kind):
        self.record = Activity(kind); self.records.append(self.record)
        del self.records[:-20]
        self.show(); self.render(); self.timer.start()

    def update_message(self,message):
        if self.record is None: return
        self.record.update(message); self.render()

    def cancel(self):
        if self.record is not None: self.record.cancel(); self.render()

    def finish(self,outcome):
        if self.record is not None: self.record.finish(outcome); self.render()
        self.timer.stop()

    def payload(self):
        import json
        return json.dumps({'schema':'dwm-index-session-v1','operations':[r.snapshot() for r in self.records]},ensure_ascii=False,indent=2)+'\n'

    def render(self):
        if self.record is None: return
        r = self.record; s = r.snapshot()
        started = datetime.fromisoformat(r.started_at).astimezone().strftime('%H:%M:%S')
        self.elapsed.setText('Start: '+started+' · Medgått: '+duration(s['elapsed_seconds']))
        self.signal.setText('Siden arbeidersignal: '+duration(s['since_worker_signal_seconds']))
        self.measured.setText('Siden målt fremdrift: '+duration(s['since_measured_progress_seconds']) if r.last_progress != r.start else 'Ingen målt fremdrift ennå')
        # No green activity indication before a real measure or after a
        # prolonged lack of progress; the timer is not a worker heartbeat.
        measured_active=(r.end is None and r.cancel_at is None and r.last_progress != r.start
                         and s['since_measured_progress_seconds'] < 10 and s['since_worker_signal_seconds'] < 10)
        color='#176236' if measured_active else '#334155'
        if self.measured.property('dwmMeasureColor') != color:
            self.measured.setProperty('dwmMeasureColor',color)
            self.bar.setStyleSheet('' if measured_active else 'QProgressBar::chunk {background-color: #64748b;}')
            self.measured.setStyleSheet('QLabel {background-color: '+color+'; color: white; padding: 8px; border-radius: 8px; font-weight: bold;}')
        message = r.message
        if r.cancel_at is not None and r.end is None:
            message = ('Avbrudd bedt om – avventer avslutning av leser (' if r.kind=='receipts' else 'Avbrudd bedt om – avventer sikkert kontrollpunkt (')+duration(s['cancel_wait_seconds'])+'). '+message
        elif r.end is not None:
            message = {'finished':'Ferdig','cancelled':'Avbrutt','failed':'Feilet','blocked':'Sperret','incomplete':'Ufullstendig'}[r.outcome]+' · '+message
        elif s['since_worker_signal_seconds'] >= 10:
            message += ' · Avventer arbeidersignal (I/O kan blokkere; ikke fastslått heng).'
        if r.end is None and r.total is None: message+=' · Total ukjent'
        self.phase.setText(message)
        if r.end is not None:
            self.bar.setRange(0,1); self.bar.setValue(1 if r.outcome=='finished' else 0); self.bar.setFormat('Avsluttet')
        elif r.total is not None and r.total > 0:
            self.bar.setRange(0,1000); self.bar.setValue(min(1000,int(r.done/r.total*1000))); self.bar.setFormat(f'{r.done:,} / {r.total:,} {r.unit} (denne fasen)')
        else:
            self.bar.setRange(0,0); self.bar.setFormat('Total ukjent')
