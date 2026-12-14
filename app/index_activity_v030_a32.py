"""Bounded, session-local index diagnostics. Never persist raw messages or paths."""
from datetime import datetime, timezone
import json
import re
from time import monotonic

PHASES = {
    'receipt_start': 'Starter isolert kvitteringsleser',
    'receipt_request': 'Leser kvitteringsforespørsel',
    'receipt_work': 'Kontrollerer registrert Work-mappe',
    'receipt_job': 'Leser autoritativ Work-identitet (job.json)',
    'receipt_folder': 'Åpner mappe for lagrede indekskvitteringer',
    'receipt_scan': 'Lister kvitteringsoppføringer',
    'receipt_read': 'Leser avgrenset kvitteringsfil',
    'receipt_verify': 'Kontrollerer uendret Work-identitet',
    'request': 'Leser forespørsel og Work-binding',
    'source': 'Kontrollerer arkivstruktur / Source',
    'hash': 'SHA-256-verifisering',
    'object_sql': 'Kontrollerer objektindeks (SQLite)',
    'root_xml': 'Kontrollerer rot-XML',
    'metadata_sql': 'Kontrollerer metadataindeks (SQLite)',
    'inventory': 'Kartlegger dokumentmapper',
    'inventory_hash': 'Beregner inventaridentitet',
    'document_sql': 'Kontrollerer dokumentindeks (SQLite)',
    'estimate': 'Beregner ressursanslag',
    'space': 'Kontrollerer ledig diskplass',
    'history': 'Leser historikk',
    'format': 'Klargjør resultatvisning',
    'execution': 'Indeksarbeid',
    'document_run': 'Behandler dokumenter',
    'object_run': 'Indekserer arkivstruktur',
    'metadata_run': 'Indekserer metadata',
    'other': 'Arbeider',
}
UNITS = {'byte', 'oppføringer', 'filer', 'objekter', 'metadatafelt'}
# Structured suffix is generated only by DWM; the human-readable prefix can
# include an authorized local path but is NEVER included in exported JSON.
MARKER = re.compile(r' \[DWM32:([a-z_]+):(-?\d{1,18}):(-?\d{1,18}):([a-zæøå]+|-)\]$')


def emit(progress, phase, *, done=None, total=None, unit=None, detail=''):
    if progress is None:
        return
    message = PHASES[phase] + ((' – '+detail) if detail else '')
    if done is not None:
        message += f' · {done:,}' + (f' / {total:,}' if total is not None else '') + ' ' + unit
    progress(message + f' [DWM32:{phase}:{done if done is not None else -1}:{total if total is not None else -1}:{unit or "-"}]')


def sqlite_handler(cancelled, progress, phase):
    last = monotonic()
    def check():
        nonlocal last
        if cancelled and cancelled():
            return 1
        now = monotonic()
        if progress and now-last >= .5:
            last = now
            emit(progress, phase)
        return 0
    return check


class Activity:
    def __init__(self, kind, clock=monotonic):
        self.kind = kind if kind in ('status', 'preflight', 'execution', 'insight', 'receipts') else 'insight'
        self.clock = clock
        self.started_at = datetime.now(timezone.utc).isoformat(timespec='seconds')
        self.start = self.last_signal = self.last_progress = self.phase_start = clock()
        self.phase = 'receipt_start' if self.kind == 'receipts' else 'request'
        self.done = self.total = self.unit = None
        self.phases = {}
        self.signals = 0
        self.cancel_at = self.end = None
        self.outcome = 'running'
        self.message = PHASES[self.phase]

    def update(self, message):
        if self.end is not None:
            return
        now = self.clock()
        text = str(message)
        match = MARKER.search(text)
        phase, done, total, unit = 'other', None, None, None
        if match and match[1] in PHASES:
            phase = match[1]
            text = text[:match.start()]
            if match[4] in UNITS and int(match[2]) >= 0:
                done = int(match[2]); total = int(match[3]) if int(match[3]) >= done else None
                unit = match[4]
        if match is None:
            from app.progress_v027_a64 import parse_count
            count=parse_count(text.split(' · ',1)[-1])
            if count:
                phase,unit=('document_run','filer') if count.kind=='document' else ('object_run','objekter') if count.kind=='objects' else ('metadata_run','metadatafelt')
                done,total=count.done,count.total
        if phase != self.phase:
            self._record(now)
            self.phase = phase
            self.phase_start = now
            self.done = self.total = self.unit = None
        if done is not None and (self.unit != unit or self.done is None or done > self.done):
            # A repeated heartbeat or same numeric value isn't forward progress.
            if done > 0:
                self.last_progress = now
        self.done, self.total, self.unit = done, total, unit
        if done is not None:
            row=self.phases.setdefault(phase,{'seconds':0.,'visits':0})
            row['max_'+unit]=max(done,row.get('max_'+unit,0))
        self.last_signal = now
        self.signals += 1
        self.message = text

    def _record(self, now):
        row = self.phases.setdefault(self.phase, {'seconds': 0., 'visits': 0})
        row['seconds'] += max(0., now-self.phase_start)
        row['visits'] += 1

    def cancel(self):
        if self.cancel_at is None:
            self.cancel_at = self.clock()

    def finish(self, outcome):
        if self.end is None:
            self.end = self.clock()
            self._record(self.end)
            self.outcome = outcome if outcome in ('finished','failed','cancelled','blocked','incomplete') else 'incomplete'

    def snapshot(self):
        now = self.end if self.end is not None else self.clock()
        phases = {k:dict(v) for k,v in self.phases.items()}
        if self.end is None:
            row = phases.setdefault(self.phase, {'seconds':0.,'visits':0})
            row['seconds'] += max(0., now-self.phase_start); row['visits'] += 1
        for row in phases.values():
            row['seconds'] = round(row['seconds'], 3)
        return {'schema':'dwm-index-activity-v1','kind':self.kind,
                'started_utc':self.started_at,'outcome':self.outcome,
                'elapsed_seconds':round(now-self.start,3),
                'since_worker_signal_seconds':round(now-self.last_signal,3),
                'since_measured_progress_seconds':round(now-self.last_progress,3),
                'worker_signals':self.signals,'phase':self.phase,
                'result_code':{'running':'ACTIVE','finished':'OK','failed':'WORKER_ERROR','cancelled':'CANCELLED','blocked':'PREFLIGHT_BLOCKED','incomplete':'INCOMPLETE'}[self.outcome],
                'measured_done':self.done,'measured_total':self.total,'unit':self.unit,
                'cancel_wait_seconds':None if self.cancel_at is None else round(now-self.cancel_at,3),
                'phases':phases}

    def export(self):
        return json.dumps(self.snapshot(), ensure_ascii=False, indent=2)+'\n'
