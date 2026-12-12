"""Read-only explicit status of each index, independent of a main-job cursor.

The GUI caches these observations as *last checked*, never a live guarantee.
One failing/disconnected job or index cannot suppress the other observations.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import sqlite3

from app import index_preflight_v027_a54 as preflight
from app import portable_insight_v027_a52 as access
from app.index_execution_v027_a55 import A270, A280
from app.subjob_history_v018_a9 import format_run_timestamp


@dataclass(frozen=True)
class Observation:
    label: str
    detail: str
    checked_at: str
    report_sha256: str = ""
    revision: str = ""
    policy_key: str = ""
    kind: str = "observed"
    historical: bool = False


def now():
    return datetime.now(timezone.utc).isoformat(timespec='microseconds')


def identity(view):
    # Pure snapshot identity; do not probe a potentially offline volume on a UI tick.
    return (str(getattr(view,'job_uid','') or ''),
            str(getattr(view,'effective_work_operations','') or ''))


def describe(p,operation):
    if operation==A270:
        if p.metadata is None:
            return 'Ikke undersøkt'
        if p.metadata.extra_bytes==(0,0):
            return 'Klargjort – verifisert grunnlag'
        return 'Mangler / nytt grunnlag'
    s=p.document_status
    if s is None: return 'Mangler verifisert indeks'
    state=s.get('state')
    labels={'not_started':'Ikke startet','paused':'Stoppet','failed':'Feilet',
            'recovery':'Gjenoppretting kreves','running':'Pågår','finished':'Behandlet'}
    label=labels.get(state,'Ukjent status')
    if s.get('done') is not None:
        label+=f" {s['done']}/{s['total']} · {s['indexed']} med tekst"
    if state=='finished' and s.get('indexed')!=s.get('total'):
        label+=' (utelatelser)'
    return label


def observe(p,operation):
    label=describe(p,operation)
    if p.blocked:
        label+=' · start sperret'
    from app.index_observation_v030_a19 import policy_key
    revision=str((p.document_status or {}).get('relative') or '') if operation==A280 else getattr(p,'metadata_revision','')
    return Observation(label,preflight.format_estimate(p),now(),getattr(p.selection,'report_sha256',''),
                       revision,policy_key(p.limits))


def history(selection):
    from noark5_workflow.core.operation_history_a11 import OperationHistoryStore
    from app.index_execution_v027_a55 import _identity, _safe_history
    root,_=_identity(selection); _safe_history(root,selection.job_id)
    store=OperationHistoryStore(root,selection.job_uid)
    rows=[]
    for operation,code in ((A270,'A270'),(A280,'A280')):
        for row in store.list_runs(operation_id=operation,limit=10):
            verdict=('OK' if row.execution_ok is True else 'Ikke fullført' if row.execution_ok is False else row.execution_status)
            rows.append((row.recorded_at,f'{format_run_timestamp(row.recorded_at)} · {code} · {row.run_kind} · {verdict} · {row.run_id}'))
    return '\n'.join(text for _,text in sorted(rows,reverse=True)) or 'Ingen registrert ordinær indekshistorikk (eldre indeks kan finnes).'


def inspect_all(selections,*,limits=None,cancelled=None,progress=None):
    result=[]
    for selection in selections:
        access._check(cancelled)
        observations={}
        for operation in (A270,A280):
            access._check(cancelled)
            if progress: progress(selection.job_id+' · '+('A270' if operation==A270 else 'A280'))
            try:
                p=preflight.inspect(selection,metadata=operation==A270,documents=operation==A280,
                    limits=limits,cancelled=cancelled,progress=progress)
                observations[operation]=observe(p,operation)
            except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
                access._check(cancelled)
                observations[operation]=Observation('Utilgjengelig / sperret',str(exc),now())
        try: details=history(selection)
        except (OSError,ValueError,RuntimeError) as exc: details='Historikk utilgjengelig: '+str(exc)
        result.append((selection.job_id,observations,details))
    return tuple(result)
