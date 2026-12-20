"""Small, I/O-free progress model shared by live views and index reporting.

A heartbeat is not a completed unit. Only exact monotonic counts (or an
increasing explicitly reported fraction) establish measurable progress.
Estimates use the current session, not the total of a resumed checkpoint.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import re
from time import monotonic

COUNT = r'(?:[0-9]{1,3}(?:[ ,\u00a0\u202f][0-9]{3}){1,4}|[0-9]{1,15})'
DOCUMENT_PATTERN = re.compile(rf'Dokumentindeks: ({COUNT}) / ({COUNT}) behandlet; ({COUNT}) med tekst(?:; ({COUNT}) feil; ({COUNT}) gjenstående)?')
SIEGFRIED_PATTERN = re.compile(rf'Siegfried: ({COUNT}) av ({COUNT})(?: filer(?: analysert| ferdige)?)?')
OBJECT_PATTERN = re.compile(rf'Indekserer arkivstruktur: ({COUNT}) objekter')
METADATA_PATTERN = re.compile(rf'(arkivstruktur\.xml|arkivuttrekk\.xml|loependeJournal\.xml|offentligJournal\.xml|endringslogg\.xml): ({COUNT}) metadatafelt', re.IGNORECASE)
PREPARING = 'Dokumentindeks - klargjøring (antall ennå ukjent)'
VERIFYING = 'Dokumentindeks - avsluttende inventarkontroll'
METADATA_VERIFYING = 'Rot-XML: bygger søkeindekser og verifiserer'
MILESTONE_PREFIX = 'Indeksmilepæl: '


def number(value: int) -> str:
    return f'{value:,}'.replace(',', ' ')


def _int_count(value):
    return int(re.sub(r'[^0-9]', '', value))


@dataclass(frozen=True)
class Count:
    kind: str
    done: int
    total: int | None
    indexed: int | None = None
    errors: int | None = None

    @property
    def message(self):
        if self.kind == 'document':
            return (f'Dokumentindeks: {number(self.done)} / {number(self.total)} behandlet; '
                    f'{number(self.indexed)} med tekst' +
                    (f'; {number(self.errors)} feil; {number(self.total-self.done)} gjenstående'
                     if self.errors is not None else ''))
        if self.kind == 'objects':
            return f'Arkivstruktur: {number(self.done)} objekter indeksert (total ukjent)'
        if self.kind.startswith('metadata:'):
            return f'{self.kind.partition(":")[2]}: {number(self.done)} metadatafelt (total ukjent)'
        return f'Siegfried: {number(self.done)} av {number(self.total)} filer analysert'


def parse_count(message: str) -> Count | None:
    """Accept only known whole-line producer messages, never raw tool JSON."""
    doc = DOCUMENT_PATTERN.fullmatch(message)
    sf = SIEGFRIED_PATTERN.fullmatch(message)
    if doc:
        done, total, indexed = map(_int_count, doc.groups()[:3])
        errors, remaining = (_int_count(x) if x is not None else None for x in doc.groups()[3:])
        if (0 <= indexed <= done <= total and
                (errors is None or (0<=errors<=done-indexed and remaining==total-done))):
            return Count('document', done, total, indexed, errors)
    elif sf:
        done, total = map(_int_count, sf.groups())
        if 0 <= done <= total:
            return Count('siegfried', done, total)
    obj = OBJECT_PATTERN.fullmatch(message)
    if obj:
        return Count('objects', _int_count(obj[1]), None)
    metadata = METADATA_PATTERN.fullmatch(message)
    if metadata:
        return Count('metadata:' + metadata[1].casefold(), _int_count(metadata[2]), None)
    return None


def count_from_status(status):
    """Committed document-index counts; exclude unknown/preparation snapshots."""
    values = [status.get(key) for key in ('done', 'total', 'indexed')]
    if not all(type(n) is int for n in values):
        return None
    done, total, indexed = values
    if not 0 <= indexed <= done <= total:
        return None
    errors=status.get('counts',{}).get('error',0) if 'counts' in status else None
    if errors is not None and (type(errors) is not int or not 0<=errors<=done-indexed):
        return None
    return Count('document', done, total, indexed, errors)


def milestone_step(total: int) -> int:
    # Keep the log bounded for fast, million-file workloads; slow workloads
    # also receive time-based reports while the number of completed files rises.
    if total >= 1_000_000:
        return 10_000
    if total >= 100_000:
        return 5_000
    if total >= 1_000:
        return 1_000
    return 100


class Milestones:
    def __init__(self, *, clock=monotonic, interval=60.0):
        self.clock = clock
        self.interval = interval
        self.last = None
        self.at = None

    def due(self, count: Count, *, final=False) -> bool:
        if count.total is None:
            return False
        now = self.clock()
        prev = self.last
        # Only the producer's own final status can assert that indexing has
        # finished; the count itself is not proof of final integrity checks.
        changed_scope = prev is None or (prev.kind, prev.total) != (count.kind, count.total)
        if not changed_scope and count.done < prev.done:
            return False
        advanced = changed_scope or count.done > prev.done
        step = milestone_step(count.total)
        due = changed_scope or (advanced and (
            final or count.done == count.total or count.done // step > prev.done // step
            or now - self.at >= self.interval))
        if due:
            self.last, self.at = count, now
        return due


class ProgressMeasure:
    """Per-deljobb measurement. No polling, files or fabricated advancement."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.count = None
        self.fraction = None
        self.last_advance = None
        self.baseline_at = None
        self.baseline_done = None
        self.advances = 0
        self.phase = ''

    def observe(self, message, fraction, now):
        if message == PREPARING:
            if self.phase != PREPARING:
                self.reset()
                self.phase = PREPARING
            return
        if message in (VERIFYING, METADATA_VERIFYING):
            self.phase = message
            return
        count = parse_count(message)
        if count is not None:
            previous = self.count
            if (previous is None or (previous.kind, previous.total) != (count.kind, count.total)
                    or count.done < previous.done):
                # First observation (including already processed files), a
                # changed denominator or reset: begin a fresh measured series.
                self.baseline_at, self.baseline_done = now, count.done
                self.last_advance = now
                self.advances = 0
            elif count.done > previous.done:
                self.last_advance = now
                self.advances += 1
            self.count = count
            self.phase = ''
            return
        if self.count is not None or self.phase:
            return  # count scope/verification takes precedence over percentages
        if fraction is not None:
            if self.fraction is None or fraction > self.fraction:
                self.last_advance = now
                self.fraction = fraction
            # A lower or unchanged percentage isn't measurable advancement.

    def estimate(self, now):
        """Return session-local rate and ETA text, not a completion claim."""
        count = self.count
        if count is None or count.total is None:
            return None, 'ukjent (total ikke rapportert)'
        if self.phase == VERIFYING or count.done == count.total:
            return None, 'avsluttende kontroll gjenstår'
        elapsed = now - self.baseline_at
        moved = count.done - self.baseline_done
        if self.last_advance is not None and now - self.last_advance >= 60:
            return None, 'usikker (ingen ny målt fremdrift)'
        if self.advances < 2 or elapsed < 3 or moved <= 0:
            return None, 'avventer målegrunnlag'
        rate = moved / elapsed
        if not math.isfinite(rate) or rate <= 0:
            return None, 'ukjent'
        remaining = math.ceil((count.total - count.done) / rate)
        hours, rest = divmod(remaining, 3600)
        minutes, seconds = divmod(rest, 60)
        eta = f'{hours} t {minutes:02d} min' if hours else f'{minutes} min {seconds:02d} s'
        return rate, eta

    def summary(self, now, *, ended=False):
        """Readable count/throughput/ETA; no extrapolation without measurements."""
        count = self.count
        if count is None:
            return self.phase or ''
        if ended:
            return count.message
        if self.phase == METADATA_VERIFYING:
            return count.message + ' | ' + self.phase
        if count.total is None:
            elapsed = now - self.baseline_at
            moved = count.done - self.baseline_done
            if self.advances >= 2 and elapsed >= 3 and moved > 0 and self.last_advance is not None and now-self.last_advance < 60:
                unit = 'objekter/s' if count.kind == 'objects' else 'metadatafelt/s'
                return count.message + f' | {moved/elapsed:.1f} {unit} | Måleperiode {elapsed:.0f} s'.replace('.', ',')
            return count.message
        rate, eta = self.estimate(now)
        if rate is None:
            return count.message + ' | Gjenstående tid: ' + eta + '.'
        return (count.message + f' | {rate:.1f} filer/s | Anslått gjenstående filbehandling: {eta}')


class DocumentProgressReporter:
    """Coalesce GUI events and write bounded, count-only audit milestones.

    The index engine still commits every file as before. Preparing and
    finalizing are separate from measured file processing. The structured
    afterwork callback sees the same status dictionaries as the executor.
    """
    def __init__(self, progress, log, *, structured=None, clock=monotonic,
                 live_interval=.25, log_interval=60.0):
        self.progress = progress
        self.log = log
        self.structured = structured
        self.clock = clock
        self.live_interval = live_interval
        self.milestones = Milestones(clock=clock, interval=log_interval)
        self.measure = ProgressMeasure()
        self.last_at = None
        self.last_phase = None
        self.last_status = None

    def preparing(self, _message=''):
        from app.index_activity_v030_a32 import MARKER
        if MARKER.search(_message):
            # a32 reports actual preparation stages, not document percent.
            self.progress(0,_message)
        else:
            self._emit(None, PREPARING, None, force=False)

    def _emit(self, count, message, status, *, force):
        now = self.clock()
        phase = PREPARING if count is None else VERIFYING if count.done == count.total else 'counting'
        if (not force and self.last_at is not None and phase == self.last_phase
                and now - self.last_at < self.live_interval):
            return
        self.last_at, self.last_phase = now, phase
        fraction = count.done / count.total if count is not None and count.total else 0.0
        if count is not None and status is not None and status.get('state') == 'finished':
            fraction = 1.0
        self.measure.observe(message, fraction, now)
        if self.structured is not None and status is not None:
            # Additional fields are ephemeral UI telemetry, not persisted
            # SQLite schema, index receipt or job state.
            rate, eta = self.measure.estimate(now)
            self.structured(dict(status, live_rate=rate, live_eta=eta))
        self.progress(fraction, message)

    def report(self, status):
        count = count_from_status(status)
        if count is None:
            self._emit(None, PREPARING, status, force=False)
            return
        self.last_status = {k:status[k] for k in ('done','total','indexed','pending','counts','relative') if k in status}
        retry = status.get('read_retry')
        if type(retry) is int:
            self.log(f'A280: dokumentlesefeil, forsøk {retry}; '+count.message)
        milestone = self.milestones.due(count)
        if milestone:
            self.log(MILESTONE_PREFIX + count.message)
        self._emit(count, count.message, status, force=milestone or type(retry) is int)

    def finish(self, status):
        count = count_from_status(status)
        if count is None:
            return
        if self.milestones.due(count, final=True):
            self.log(MILESTONE_PREFIX + count.message)
        self._emit(count, count.message, status, force=True)
