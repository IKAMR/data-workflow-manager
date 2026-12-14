"""Session-scoped, phased early inventory. Never authorise an actual index write.

A completed manual inventory can be reused only for its unchanged job-list
scope and verified file/directory signatures. Revalidation is cancellable
name and signature checks, not a new resource estimate or text extraction.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from datetime import datetime
from time import monotonic
import re
import os
from app import run_planning_v027_a58 as plan
from app.index_policy_v027_a54 import from_settings

AUTO_KEY = 'noark5_early_inventory_policy'
CONDITIONAL, NEVER, ALWAYS = 'conditional', 'never', 'always'
POLICY_CHOICES = (
    (CONDITIONAL, 'Automatisk hvis gyldig manuell undersøkelse mangler (standard)'),
    (NEVER, 'Ikke kjør automatisk'),
    (ALWAYS, 'Kjør alltid automatisk'),
)
START_REVIEW, START_AUTO, START_DIRECT = 'review', 'auto', 'direct'
START_CHOICES = (
    (START_REVIEW, 'Undersøk først – vent på godkjenning (standard)'),
    (START_AUTO, 'Undersøk først – start automatisk hvis godkjent'),
    (START_DIRECT, 'Start uten full ressursundersøkelse'),
)
METADATA, DOCUMENTS, VERIFY, VERIFY_DOCUMENTS = 'metadata', 'documents', 'verify', 'verify_documents'


def auto_policy(settings):
    value = settings.get(AUTO_KEY, CONDITIONAL)
    if not isinstance(value, str) or value not in (CONDITIONAL, NEVER, ALWAYS):
        raise ValueError('Ugyldig valg for tidlig ressursundersøkelse i Setup.')
    return value


def invalidating_event(kind):
    """Ignore harmless UI selection/saves and high-frequency log/progress."""
    return (kind == 'setup.changed' or
            (kind.startswith('joblist.') and kind != 'joblist.saved') or
            (kind.startswith('job.') and kind != 'job.selected') or
            kind in ('run.started', 'run.finished', 'run.error', 'run.cancel_requested',
                     'subjob.started', 'subjob.finished', 'subjob.error',
                     'preflight.provisioned'))


@dataclass(frozen=True)
class Scope:
    path: str | None
    targets: tuple[plan.Target, ...]
    generation: int
    limits: object
    policy: str


def scope(api):
    """Read the whole list, not just the checked rows."""
    generation = getattr(api, '_a59_generation', 0)
    path, targets = api.planning_targets()
    result = Scope(path, tuple(targets), generation, from_settings(api.settings), auto_policy(api.settings))
    if getattr(api, '_a59_generation', 0) != generation:
        raise ValueError('Jobblisten ble endret under lesing av kjøreplanen.')
    return result


def check_cancel(cancelled):
    from app.portable_insight_v027_a52 import _check
    _check(cancelled)


def _stat(path):
    """Use the same size/mtime/identity signature as the actual indexer."""
    from app.portable_insight_v027_a52 import _signature
    from app.document_scope_v027_a29 import linked
    if linked(path):
        raise ValueError('Lenke eller junction i ressursgrunnlaget')
    return _signature(path)


def _work_stamp(path):
    # A missing explicit path is a valid negative observation. Check every
    # existing component before following it; never inspect linked history.
    from app.document_scope_v027_a29 import linked
    if any(linked(p) for p in (*reversed(path.parents), path)):
        raise ValueError('Lenke i Work-historikk')
    try:
        return _stat(path)
    except FileNotFoundError:
        return None


def work_proof(snapshot, cancelled=None):
    """Include direct afterwork writers, which need not emit API run events.

    Root identity (not mtime) + history directories. Ordinary saves of an
    unchanged job definition are not themselves a run. Unknown Work => no
    cache reuse. Check ALL jobs, not only this survey's selected subset.
    """
    rows = []
    try:
        for t in snapshot.targets:
            check_cancel(cancelled)
            if not t.work or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', t.job_id):
                return None
            root = Path(t.work)
            if not root.is_absolute():
                return None
            sig = _work_stamp(root)
            rows.append((t.uid, str(root), None if sig is None else sig[2:4]))
            # Actual LocalExecutor and afterwork runs create a new run log
            # file in the job directory; immutable receipts cover index runs.
            for rel in ('run_logs', 'run_logs/'+t.job_id, 'run_history',
                        'wf/results', 'noark5_evidence/insight_index_runs'):
                check_cancel(cancelled)
                rows.append((t.uid, rel, _work_stamp(root / rel)))
        return tuple(rows)
    except (OSError, ValueError, RuntimeError):
        check_cancel(cancelled)
        return None


@dataclass(frozen=True)
class Record:
    inventory: plan.Inventory
    metadata_proof: tuple = ()
    document_proof: tuple = ()

    @property
    def metadata_complete(self):
        return self.inventory.metadata is not None and not self.inventory.metadata_error

    @property
    def documents_complete(self):
        return self.inventory.documents is not None and not self.inventory.document_error


@dataclass(frozen=True)
class ManualSurvey:
    scope: Scope
    records: tuple[Record, ...]
    work: tuple | None
    checked_at: str


@dataclass(frozen=True)
class Result:
    records: tuple[Record, ...]
    cancelled: bool = False
    reused: bool = False
    manual: ManualSurvey | None = None


def verify_proof(target, proof, *, cancelled=None, progress=None):
    """Verify scoped directory membership as well as known signatures.

    Windows and network filesystems may retain directory timestamps after
    additions. Compare names even for empty directories. No file content or
    unrelated root subtree is read, and no estimate is recalculated.
    """
    if not proof or proof[0][0] != '.':
        return False
    from app.portable_insight_v027_a52 import _root, _component
    from app.insight_preparation_v027_a52 import ROOTS
    from app.document_scope_v027_a29 import DOCUMENT_NAMES
    try:
        root = _root(Path(target.source))
        signatures = {}
        children = {}
        for relative, expected in proof:
            check_cancel(cancelled)
            if expected is None or relative in signatures:
                return False
            if relative != '.':
                if not all(_component(part) for part in relative.split('/')):
                    return False
                parent, _, name = relative.rpartition('/')
                children.setdefault(parent or '.', set()).add(name)
            signatures[relative] = expected
        if not children.keys() <= signatures.keys():
            return False
        top = children.get('.', set())
        if top and all(name.casefold() in ROOTS for name in top):
            root_names = ROOTS
            metadata = True
            if len(signatures) != len(top) + 1:
                return False
        elif len(top) == 1 and next(iter(top)).casefold() in DOCUMENT_NAMES:
            root_names = DOCUMENT_NAMES
            metadata = False
        else:
            return False

        last = monotonic()
        pending = ['.']
        i = 0
        while pending:
            check_cancel(cancelled)
            relative = pending.pop()
            p = root / relative
            expected = signatures[relative]
            actual_sig = _stat(p)
            if relative == '.':
                if not plan.same_inventory_root(expected, actual_sig):
                    return False
            elif actual_sig != expected:
                return False
            expected_names = children.get(relative, set())
            if p.is_dir():
                if metadata and relative != '.':
                    return False
                actual = set()
                with os.scandir(p) as entries:
                    for entry in entries:
                        check_cancel(cancelled)
                        if relative != '.' or entry.name.casefold() in root_names:
                            actual.add(entry.name)
                final_sig = _stat(p)
                if actual != expected_names:
                    return False
                if relative == '.':
                    if not plan.same_inventory_root(expected, final_sig):
                        return False
                elif final_sig != expected:
                    return False
                for name in expected_names:
                    pending.append(name if relative == '.' else relative + '/' + name)
            elif expected_names or relative == '.' or (not metadata and relative in top):
                return False
            i += 1
            if progress and monotonic() - last >= .2:
                progress(f'{target.job_id}: verifiserer manuelt grunnlag, {i:,} av {len(proof):,} signaturer')
                last = monotonic()
        # The root stamp can legitimately change, but the scoped names and
        # root identity must still be exact after the complete traversal.
        final_names = set()
        with os.scandir(root) as root_entries:
            for entry in root_entries:
                check_cancel(cancelled)
                if entry.name.casefold() in root_names:
                    final_names.add(entry.name)
        return (i == len(signatures) and final_names == top
                and plan.same_inventory_root(signatures['.'], _stat(root)))
    except (OSError, ValueError, RuntimeError):
        check_cancel(cancelled)
        return False


def _metadata_only(record, message='Ikke undersøkt på nytt'):
    inv=replace(record.inventory, files=0, file_bytes=0, candidates=0, candidate_bytes=0,
                excluded=0, formats=(), documents=None, document_checked='', document_error=message,
                document_notice='')
    return replace(record,inventory=inv,document_proof=())


def reusable(snapshot, targets, cached, *, require_documents=True, cancelled=None,
             progress=None, phase_changed=None, row_ready=None):
    """Verify all metadata first. Only then verify document signatures."""
    targets=tuple(targets)
    if cached is None or cached.scope != snapshot or cached.work is None:
        return None
    lookup = {r.inventory.target.job_id:r for r in cached.records}
    selected = [lookup.get(t.job_id) for t in targets]
    if any(r is None or r.inventory.target != t or not r.metadata_complete or
           (require_documents and not r.documents_complete) for t,r in zip(targets,selected)):
        return None
    if work_proof(snapshot, cancelled) != cached.work:
        return None
    metadata_rows=[]
    for i,record in enumerate(selected,1):
        inv=record.inventory
        if progress:progress(f'Kontrollerer manuell metadata · jobb {i}/{len(selected)} · {inv.target.job_id}')
        if not verify_proof(inv.target, record.metadata_proof, cancelled=cancelled, progress=progress):
            return None
        check_cancel(cancelled)
        metadata_rows.append(replace(record, inventory=plan.refresh_volumes(inv)))
    # Complete verified XML estimates are available even if document
    # revalidation takes time or is cancelled. Never publish unverified docs.
    if row_ready:
        for record in metadata_rows:row_ready(_metadata_only(record))
    if phase_changed:phase_changed(VERIFY_DOCUMENTS)
    rows=[]
    for i,record in enumerate(metadata_rows,1):
        inv=record.inventory
        if record.documents_complete:
            if progress:progress(f'Kontrollerer manuelle dokumentdata · jobb {i}/{len(selected)} · {inv.target.job_id}')
            if not verify_proof(inv.target, record.document_proof, cancelled=cancelled, progress=progress):
                if require_documents:return None
                record=_metadata_only(record)
        check_cancel(cancelled)
        rows.append(record)
    return tuple(rows)


def survey(snapshot, targets, *, manual=False, cached=None, require_documents=True, document_job_ids=None,
           cancelled=None, progress=None, phase_changed=None, row_ready=None):
    """Complete the XML phase for every row before touching any doc folder.

    Return only complete observations even on cancellation. The GUI can
    retain finished metadata and explicitly omit unexamined optional work.
    """
    targets = tuple(targets)
    if not manual and snapshot.policy == NEVER:return Result(())
    rows = {}
    started = monotonic()
    initial_work = None
    def announce(value):
        if phase_changed: phase_changed(value)
    def show(record):
        rows[record.inventory.target.job_id] = record
        if row_ready: row_ready(record.inventory)
    def report(t,i,kind,files=0,bytes_=0,visited=0):
        if progress:
            progress(f'{kind} · jobb {i}/{len(targets)} · {t.job_id} · '
                     f'{files:,} filer · {plan.size_text(bytes_)} · {visited:,} oppføringer · '
                     f'{plan.time_text(monotonic()-started)}')
    stopped = False
    try:
        if not manual and snapshot.policy == CONDITIONAL and cached is not None:
            announce(VERIFY)
            if progress: progress('Kontrollerer gyldigheten av tidligere manuell undersøkelse…')
            reused = reusable(snapshot, targets, cached, require_documents=require_documents,
                              cancelled=cancelled, progress=progress, phase_changed=announce, row_ready=show)
            if reused is not None:
                for record in reused: show(record)
                return Result(tuple(rows.values()), reused=True)
        announce(METADATA)
        if manual:
            initial_work = work_proof(snapshot, cancelled)
        for i,t in enumerate(targets,1):
            check_cancel(cancelled)
            proof=[]
            report(t,i,'Metadata')
            inv=plan.inspect_metadata(t, limits=snapshot.limits, cancelled=cancelled,
                  observe=lambda rel,sig:proof.append((rel,sig)),
                  measure=lambda f,b,n:report(t,i,'Metadata',f,b,n))
            show(Record(inv,tuple(proof)))
        announce(DOCUMENTS)
        for i,t in enumerate(targets,1):
            if not require_documents or (document_job_ids is not None and t.job_id not in document_job_ids):
                continue
            check_cancel(cancelled)
            proof=[]
            report(t,i,'Dokumenter')
            record=rows[t.job_id]
            inv=plan.inspect_documents(record.inventory, limits=snapshot.limits, cancelled=cancelled,
                  progress=(lambda message: progress(f'Dokumenter · jobb {i}/{len(targets)} · {t.job_id} · {message}')) if progress else None,
                  observe=lambda rel,sig:proof.append((rel,sig)),
                  measure=lambda f,b,n:report(t,i,'Dokumenter',f,b,n))
            show(replace(record,inventory=inv,document_proof=tuple(proof)))
        check_cancel(cancelled)
    except (OSError, ValueError, RuntimeError):
        if not (cancelled and cancelled()):
            raise
        stopped=True
    if stopped:
        for t in targets:
            record=rows.get(t.job_id,Record(plan.Inventory(t,metadata_error='Avbrutt / ikke ferdig undersøkt',
                                                          document_error='Avbrutt / ikke ferdig undersøkt')))
            if not record.documents_complete and not record.inventory.document_checked:
                inv=replace(record.inventory,document_error='Avbrutt / ikke ferdig undersøkt')
                record=replace(record,inventory=inv,document_proof=())
            show(record)
    # Preserve genuinely completed manual phases on a cooperative stop;
    # validation is repeated on any reuse, including Work generation.
    saved=None
    if manual and initial_work is not None:
        saved=ManualSurvey(snapshot,tuple(rows.values()),initial_work,
                           datetime.now().astimezone().isoformat(timespec='seconds'))
    return Result(tuple(rows.values()),stopped,False,saved)


def start_plan(targets, proposals, action, *, locked=()):
    """Derive explicit start choices without touching a Job or template."""
    if action not in ('with', 'metadata', 'without', 'unchanged'):
        raise ValueError('Ukjent startvalg')
    locked=set(locked); out={}
    for t in targets:
        ids=tuple(proposals[t.job_id])
        if action in ('metadata','without'):
            wanted=plan.A270 in ids and action=='metadata'
            if plan.A270 in ids or plan.A280 in ids:
                ids=plan.index_choices(ids,metadata=wanted,documents=False)
        if t.job_id in locked and ids != t.operations:
            raise ValueError(t.job_id+': påbegynt/historisk kjøreplan kan ikke endres her.')
        out[t.job_id]=ids
    if action in ('with','metadata') and not any(set(ids).intersection((plan.A270,plan.A280)) for ids in out.values()):
        raise ValueError('Velg minst én indeksjobb først.')
    return out


def missing_phases(targets, proposals, inventories, *, continuing=()):
    missing=[]
    for t in targets:
        if t.job_id in continuing: continue
        ids=proposals[t.job_id]
        inv=inventories.get(t.job_id)
        if plan.A270 in ids or plan.A280 in ids:
            if inv is None or inv.metadata is None or inv.metadata_error:
                missing.append(t.job_id+' A270/XML')
        if plan.A280 in ids and (inv is None or inv.documents is None or inv.document_error):
            missing.append(t.job_id+' A280')
    return tuple(missing)
