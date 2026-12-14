"""Read-only inventory and transparent capacity estimates for optional indexing.

No document text is read before explicit start. The estimates are ranges,
not promises: bytes, parser complexity, text layers, disk and I/O differ.
The exact saved checkpoint is the source of progress and empirical estimates.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path
import math
import shutil
import tempfile
import sqlite3

from app import portable_insight_v027_a52 as access
from app import insight_preparation_v027_a52 as prep
from app import document_index_v027_a53 as docs
from app.index_policy_v027_a54 import DEFAULT, MIB


@dataclass(frozen=True)
class Estimate:
    seconds: tuple[float, float] | None
    final_bytes: tuple[int, int] | None
    extra_bytes: tuple[int, int] | None
    temp_bytes: int
    basis: str


def document_estimate(entries, status=None, limits=None, *, cancelled=None, progress=None):
    policy = limits or DEFAULT
    from app.index_activity_v030_a32 import emit
    total=volume=largest=0
    emit(progress,'estimate',done=0,total=len(entries),unit='oppføringer')
    for n,e in enumerate(entries,1):
        access._check(cancelled)
        if docs._initial(e, limits)[0] == 'pending':
            total+=1; volume+=e.size; largest=max(largest,e.size)
        if n%500==0: emit(progress,'estimate',done=n,total=len(entries),unit='oppføringer')
    emit(progress,'estimate',done=len(entries),total=len(entries),unit='oppføringer')
    access._check(cancelled)
    # JSON result, local document copy, parser output; SQLite's transient
    # rollback/journal is accounted for separately in Work estimate.
    temp = largest + docs.extractor.MAX_RESULT_BYTES if total else 0
    s = status or {}; existing = s.get('index_bytes') or 0
    pending = s.get('pending')
    remaining = total if pending is None or s.get('state') == 'not_started' else min(total, pending)
    if s.get('state') == 'finished':
        return Estimate((0,0), (existing,existing), (0,0), 0, 'Ferdig lagret indeks; bare verifisering/gjenbruk')
    # A recovery journal has no verified progress. Keep a conservative
    # upper space allowance for preflight and mark time explicitly unknown.
    recovering = s.get('state')=='recovery' and pending is None
    measured = s.get('seconds') or 0
    counts = s.get('counts') or {}
    completed = sum(counts.get(k,0) for k in ('indexed','limited','empty','protected','error','timeout'))
    if completed >= 5 and measured > 0:
        avg = measured/completed
        size_per = existing/max(1,completed)
        lo = math.ceil(size_per*remaining*.5); hi = math.ceil(size_per*remaining*3)
        timing = (remaining*avg*.5,remaining*avg*3)
        basis = 'Grovt intervall fra faktisk kontrollpunkt i samme indeksrevisjon'
    else:
        # Explicit planning assumptions, not fabricated production samples.
        # Per-file process overhead + byte-dependent parsing; large/scanned
        # files may take very different amounts of time.
        rest_volume = max(0,volume-(s.get('read_bytes') or 0))
        timing = (remaining*.1+rest_volume/(50*MIB), remaining*2+rest_volume/(2*MIB))
        lo = math.ceil(remaining*1024+rest_volume*.002)
        hi = math.ceil(remaining*8192+rest_volume*.08)
        basis = 'Planleggingsantakelse uten måling (0,1–2 s/fil, 2–50 MiB/s, 0,2–8 % av bytes + inventar)'
    # A newly created inventory/FTS SQLite database has fixed overhead even
    # when no files contain text. Estimate, never hard cap the DB.
    overhead = 128*1024 if not existing else 0
    lo += overhead; hi += overhead
    if recovering:
        basis='Kontrollpunkt må gjenopprettes. Tid ukjent, plass beregnet for hele inventaret'
        timing=None
    return Estimate(timing, (existing+lo,existing+hi), (lo,hi*2+4*MIB), temp, basis+'; uten OCR')


def metadata_estimate(xml_bytes, object_bytes, metadata_index=None):
    if metadata_index is not None:
        n = object_bytes + metadata_index.database.signature[0]
        return Estimate((0,0),(n,n),(0,0),0,'Komplette eksisterende indekser for valgt XML; verifisering kommer i tillegg')
    # Separate A37 + rot-XML: conservative broad planning range. No fixed
    # relation between compressed archive size and uncompressed XML index.
    lo = max(128*1024,xml_bytes)
    hi = max(lo,xml_bytes*6+MIB)
    return Estimate((xml_bytes/(30*MIB),2+xml_bytes/(.5*MIB)),
                    (object_bytes+lo,object_bytes+hi),(lo,hi*2),0,
                    'Planleggingsantakelse: ca. 1–6 ganger XML-volum, 0,5–30 MiB/s; uten dokumenttekst')


@dataclass(frozen=True)
class Preflight:
    selection: prep.JobSelection
    xml: tuple
    entries: tuple
    inventory_hash: str
    object_bytes: int
    metadata: Estimate | None
    documents: Estimate | None
    document_status: dict | None
    work_free: int
    temp_free: int
    reserve: int
    blocked: tuple[str, ...]
    notes: tuple[str, ...]
    limits: object = None
    metadata_revision: str = ""

    @property
    def type_counts(self):
        counts = Counter()
        for e in self.entries:
            counts['Sperret' if e.blocked else (Path(e.relative).suffix.lower() or '(uten endelse)')] += 1
        return tuple(sorted(counts.items()))


def inspect(selection, *, metadata=True, documents=False, limits=None, cancelled=None, progress=None):
    if not metadata and not documents:
        raise ValueError('Velg metadata eller dokumentindeksering')
    if limits == DEFAULT:
        limits = None
    policy = limits or DEFAULT
    from app.index_activity_v030_a32 import emit
    emit(progress,'request')
    snap, rel, report_stamp, job_stamp = prep.snapshot_for_job(selection, cancelled)
    emit(progress,'source')
    # Reuse the freshly verified, exactly report-bound Source from this read.
    # A missing object index still requires independent Source verification.
    result=prep.prepare_job(selection,cancelled=cancelled,progress=progress)
    ctx=result.context
    if ctx is not None:
        if ctx.source is None or ctx.report.digest != report_stamp.digest or ctx.job.digest != job_stamp.digest:
            raise access.AccessError('Registrert Source eller rapportbinding endret under ressurskontroll')
        stamp=ctx.source; xml=ctx.source_root/stamp.relative
    else:
        xml, stamp = prep._source_stamp(snap, cancelled, progress)
    validation = snap.report.get('delivery_validation') or {}
    expected = str(validation.get('source_sha256') or '').lower() if validation.get('complete') is True else ''
    selection = replace(selection, job_id=snap.job_id, job_uid=snap.job_uid,
                        report_relative=rel, report_sha256=report_stamp.digest)
    if xml is None or not expected or stamp.digest != expected:
        raise access.AccessError('Ingen verifisert registrert Source for valgt rapport')
    root = access._root(xml.parent)
    files = []
    names = {}
    for p in root.iterdir():
        access._check(cancelled)
        if p.name.casefold() in prep.ROOTS:
            names.setdefault(p.name.casefold(), []).append(p.name)
    for key in prep.ROOTS:
        choices = names.get(key, [])
        if len(choices)>1: raise access.AccessError('Flertydig rot-XML: '+key)
        if choices:
            path = access._file(root, choices[0]); sig = access._signature(path)
            files.append((key, choices[0], sig))
        else: files.append((key, '', ()))
    xml_bytes = sum(sig[0] for _,_,sig in files if sig)
    notes=[]; blocked=[]; current_index=None; object_bytes=0
    if ctx is not None:
        if ctx.source is None:
            raise access.AccessError('Registrert Source ble frakoblet under ressurskontroll')
        object_bytes=ctx.index.signature[0]
        if metadata:
            # Do not inventory document files when only metadata is selected.
            emit(progress,'root_xml')
            source_rows=prep._source_files(ctx,cancelled,progress)
            choices=[r for r in prep.metadata_choices(ctx,cancelled) if prep._source_identity(r['sources'])==prep._source_identity(source_rows)]
            if choices:
                current_index=prep.open_metadata(ctx,choices[0]['relative'],cancelled,progress)
    elif not result.can_build:
        blocked.append(result.message)
    entries=(); inventory_hash=''; ds=None
    if documents:
        emit(progress,'inventory')
        if ctx is not None:
            # Plan already contains the inventory from its verified scan.
            # Actual execution independently rechecks the approved inventory.
            import json
            plan=docs.make_plan(ctx,limits=limits,cancelled=cancelled,progress=progress)
            entries=plan.entries; inventory_hash=json.loads(plan.binding)['inventory_sha256']
            ds=docs.status(plan,cancelled=cancelled,deep=True,progress=progress)
            conflict=docs.checkpoint_conflict(plan,cancelled=cancelled)
            if conflict:
                blocked.append(conflict)
        else:
            entries,_,inventory_hash=docs.scan_inventory(root,limits=limits,cancelled=cancelled,progress=progress)
            folder=prep._folder(snap.work,docs.INDEX_DIR)
            if folder is not None and any(p.suffix=='.sqlite' for p in folder.iterdir()):
                blocked.append('Tidligere dokumentindeks finnes, men objektgrunnlaget er ikke verifisert. Ingen automatisk nybygging.')
            notes.append('Dokumentindeksering trenger arkivstrukturindeks; den klargjøres etter eksplisitt start.')
    # A280 without A270 still needs A37 when missing. Conservatively include
    # the XML estimate in this case, with no claim that root XML will be built.
    me=metadata_estimate(xml_bytes,object_bytes,current_index) if metadata or (documents and ctx is None) else None
    de=document_estimate(entries,ds,limits,cancelled=cancelled,progress=progress) if documents else None
    emit(progress,'space')
    access._check(cancelled)
    work_free=shutil.disk_usage(snap.work).free
    access._check(cancelled)
    temp_root=Path(tempfile.gettempdir()).resolve(strict=True)
    if temp_root.is_relative_to(root) or temp_root.is_relative_to(snap.work):
        blocked.append('Midlertidig mappe ligger i Source eller Work')
    access._check(cancelled)
    temp_free=shutil.disk_usage(temp_root).free
    access._check(cancelled)
    need_work=sum(e.extra_bytes[1] for e in (me,de) if e and e.extra_bytes)
    need_temp=max((e.temp_bytes for e in (me,de) if e),default=0)
    # Conservative combine if shared volume; Windows st_dev usually differs
    # between volumes, but network mounts can be unknown. Recheck at runtime.
    same_device=snap.work.stat().st_dev==temp_root.stat().st_dev
    if work_free<policy.reserve: blocked.append('Work har mindre enn valgt diskreserve')
    if need_temp and temp_free<policy.reserve+need_temp: blocked.append('For lite midlertidig diskplass for største aktuelle dokument og reserve')
    if need_work+policy.reserve+(need_temp if same_device else 0)>work_free:
        blocked.append('Øvre planleggingsanslag overstiger ledig Work-plass; vurder mindre utvalg eller mer plass.')
    job_stamp.checked(snap.work); report_stamp.checked(snap.work); stamp.checked(root)
    access._check(cancelled)
    return Preflight(selection,tuple(files),entries,inventory_hash,object_bytes,me,de,ds,work_free,temp_free,policy.reserve,tuple(blocked),tuple(notes),limits,
                     getattr(current_index.database,"relative","") if current_index is not None else "")


def format_estimate(p, *, cancelled=None, progress=None):
    def mib(n): return f'{n/MIB:,.2f} MiB'.replace(',', ' ')
    def duration(n):
        return f'{n:.1f} s' if n<60 else f'{n/60:.1f} min' if n<3600 else f'{n/3600:.1f} t'
    lines = ['XML-filer:', 'Indeksgrunnlag: fire kjente rot-XML-typer; arkivuttrekk.xml inngår ikke.']
    lines.extend(f'  {key}: {mib(sig[0])+f" ({sig[0]:,} byte)" if sig else "mangler"}' for key,_,sig in p.xml)
    if p.documents is not None:
        counts=Counter(); size=0
        from app.index_activity_v030_a32 import emit
        for n,e in enumerate(p.entries,1):
            access._check(cancelled)
            if n%500==0: emit(progress,'format',done=n,total=len(p.entries),unit='oppføringer')
            size+=e.size; counts['Sperret' if e.blocked else (Path(e.relative).suffix.lower() or '(uten endelse)')]+=1
        access._check(cancelled)
        lines.append(f'Dokumentinventar: {len(p.entries):,} oppføringer · {mib(size)} ({size:,} byte)')
        lines.append('Filendelser: '+', '.join(f'{name}: {n}' for name,n in sorted(counts.items())))
        if p.document_status:
            s=p.document_status; lines.append(f"Dokumentstatus: {s.get('done')} av {s['total']} behandlet, {s.get('indexed')} med søkbar tekst")
            lines.append(f"Dokumentrevisjon: {s.get('relative','')} · status {s.get('state','ukjent')} · gjenstående {s.get('pending')}")
    for label,e in (('Metadata',p.metadata),('Dokumentfulltekst',p.documents)):
        if e is None: continue
        lines += [label+': '+e.basis,
                  '  Anslått gjenstående tid: '+('ukjent' if e.seconds is None else '–'.join(map(duration,e.seconds))),
                  '  Anslått sluttindeks: '+('ukjent' if e.final_bytes is None else '–'.join(map(mib,e.final_bytes))),
                  '  Anslått ekstra Work-plass inkl. margin/journal: '+('ukjent' if e.extra_bytes is None else '–'.join(map(mib,e.extra_bytes))),
                  '  Midlertidig dokumentkopi/resultat: '+mib(e.temp_bytes)]
    policy=p.limits or DEFAULT
    lines.append(f'Policy: {mib(policy.file_bytes)} per fil, {policy.pdf_pages} PDF-sider, {policy.text_chars:,} teksttegn, {policy.timeout} s/fil, {mib(policy.worker_rss)} prosessminne')
    lines += [f'Ledig Work: {mib(p.work_free)} · ledig temp: {mib(p.temp_free)} · reserve: {mib(p.reserve)}']
    lines += ['MERK: '+x for x in p.notes]+['SPERRET: '+x for x in p.blocked]
    return '\n'.join(lines)
