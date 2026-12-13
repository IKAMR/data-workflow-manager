"""Planning-only index inventory, estimates and dependency-safe bulk changes.

A Source estimate is deliberately not a report attestation. The existing
A270/A280 executor repeats its report-bound checks immediately before writing.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Iterable
import re
import shutil
import tempfile

from app.workflow_dependencies_v022_a7 import (
    BY_ID, BY_NUMBER, OPTIONAL_INDEX_IDS, AFTER_TESTS, validate_dependencies,
)
from app.index_policy_v027_a54 import DEFAULT, MIB
from app.run_profiles_v022_a8 import BASE_IDS, ADVANCED_IDS, ARKADE_IDS

A270, A280 = OPTIONAL_INDEX_IDS
EDITABLE = tuple(dict.fromkeys((*BASE_IDS, *ADVANCED_IDS, *ARKADE_IDS, A270, A280)))
MAIN_CONTROLS = frozenset(('run_noark5_xpath_tests_2026', 'siegfried_pronom_identification', *ARKADE_IDS))


def _checked(ids):
    ids = tuple(ids)
    if not ids or len(set(ids)) != len(ids):
        raise ValueError('Arbeidsflyten må inneholde unike deljobber.')
    failures = validate_dependencies(ids)
    if failures:
        raise ValueError(' / '.join(failures))
    return ids


def _insert(ids, op):
    """Insert one registered operation without reordering the existing plan."""
    if op in ids:
        return tuple(ids)
    spec = BY_ID[op]
    # The numbered operation order is only a preferred insertion point;
    # dependencies determine the legal interval, not a global re-sort.
    lower = max((i+1 for i, oid in enumerate(ids)
                 if oid in {BY_NUMBER[n].operation_id for n in spec.follows}), default=0)
    upper = min((i for i, oid in enumerate(ids) if oid in BY_ID
                 and spec.number in BY_ID[oid].follows), default=len(ids))
    if spec.phase == 'technical':
        upper = min(upper, next((i for i, oid in enumerate(ids)
                                if oid in BY_ID and BY_ID[oid].phase != 'technical'), len(ids)))
    if lower > upper:
        raise ValueError('Deljobben kan ikke settes inn uten å endre eksisterende rekkefølge.')
    preferred = next((i for i, oid in enumerate(ids)
                      if oid in BY_ID and BY_ID[oid].number > spec.number), len(ids))
    pos = max(lower, min(upper, preferred))
    return (*ids[:pos], op, *ids[pos:])


def index_choices(ids, *, metadata, documents):
    """Explicit on/off choices, preserving all other operations and their order."""
    original = tuple(ids)
    wanted = {op for op, enabled in zip(OPTIONAL_INDEX_IDS, (metadata, documents)) if enabled}
    if wanted == set(original).intersection(OPTIONAL_INDEX_IDS):
        return _checked(original)
    out = tuple(op for op in original if op not in OPTIONAL_INDEX_IDS)
    for op in OPTIONAL_INDEX_IDS:
        if op in wanted:
            out = _insert(out, op)
    return _checked(out)


def change_operation(ids, op, *, add):
    """Only supported standalone controls; derived A210-A260 stay guarded."""
    original = tuple(ids)
    if op not in EDITABLE:
        raise ValueError('Velg en redigerbar kontroll eller en kjøreprofil.')
    if op in OPTIONAL_INDEX_IDS:
        wanted = set(original).intersection(OPTIONAL_INDEX_IDS)
        if add: wanted.add(op)
        else: wanted.discard(op)
        return index_choices(original, metadata=A270 in wanted, documents=A280 in wanted)
    if add == (op in original):
        return _checked(original)
    if op == 'run_noark5_xpath_tests_2026':
        raise ValueError('DWM-hovedkontrollen med avledet rapportkjede endres via kjøreprofil.')
    out = _insert(original, op) if add else tuple(x for x in original if x != op)
    # A200 belongs to the external-evidence pipeline, not an independent switch.
    if op in ARKADE_IDS and 'run_noark5_xpath_tests_2026' in out:
        if set(out).intersection(ARKADE_IDS):
            out = _insert(out, 'import_arkade5_reports')
        else:
            out = tuple(x for x in out if x != 'import_arkade5_reports')
    return _checked(out)


def registered_basic_plan(current, generated):
    """The four old checkboxes describe engines, not the exact saved sequence.

    Existing explicit profiles are authoritative when those engines match.
    A real engine change keeps the job's explicit index choice, never inherits
    an index choice from a different default profile.
    """
    current, generated = tuple(current), tuple(generated)
    engines = set(current).intersection(MAIN_CONTROLS)
    if engines and engines == set(generated).intersection(MAIN_CONTROLS):
        return current
    from app.workflow_order_v022_a6 import preserved_basic_order
    if not engines:
        return preserved_basic_order(current, generated)
    proposed = preserved_basic_order(current, generated)
    if set(current).intersection(OPTIONAL_INDEX_IDS) or set(proposed).intersection(OPTIONAL_INDEX_IDS):
        return index_choices(proposed, metadata=A270 in current, documents=A280 in current)
    return proposed


@dataclass(frozen=True)
class Target:
    job_id: str
    uid: str
    name: str
    source: str
    work: str
    status: str
    cursor: int
    progress: float
    operations: tuple[str, ...]
    profile: str = 'noark5'

    @property
    def fresh(self):
        return self.profile == 'noark5' and self.status == 'Klar' and self.cursor == 0 and self.progress == 0


def check_fresh(target):
    """Never re-plan a reset historical job via the new batch editor.

    Detect even incomplete/corrupt run log artifacts, without treating missing
    or unparseable histories as valid new data. No Source content is read.
    """
    if not target.fresh or not target.uid or not target.work:
        raise ValueError(target.job_id + ': endring krever en ny, ikke-kjørt jobb med entydig Work.')
    from app.document_scope_v027_a29 import linked
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', target.job_id):
        raise ValueError('Ugyldig jobb-ID')
    root = Path(target.work)
    if linked(root):
        raise ValueError('Work er en lenke')
    if root.exists() and not root.is_dir():
        raise ValueError('Work er ikke en mappe')
    for rel in ('run_logs', 'run_history', 'wf/results', 'noark5_evidence/insight_index_runs'):
        p = root
        for part in rel.split('/'):
            p = p / part
            if linked(p):
                raise ValueError('Utrygg historikkmappe i Work')
        if p.exists() and (not p.is_dir() or any(p.iterdir())):
            raise ValueError(target.job_id + ': Work har kjørehistorikk. Bruk etterarbeid, ikke ny kjøreplan.')


@dataclass(frozen=True)
class Volume:
    device: int
    label: str
    free: int


def volume(path):
    """Read available capacity at an existing ancestor of an explicit path."""
    from app.document_scope_v027_a29 import linked
    if not path:
        raise ValueError('Lagringssti mangler')
    p = Path(path)
    if not p.is_absolute():
        raise ValueError('Lagringsstien må være absolutt')
    while not p.exists():
        if linked(p) or p == p.parent:
            raise ValueError('Lagringsvolum er utilgjengelig')
        p = p.parent
    if linked(p) or not p.is_dir():
        raise ValueError('Lagringsvolum er utilgjengelig eller en lenke')
    # st_dev groups directory mountpoints on the same physical filesystem.
    # Unknown (0) devices are conservatively combined, not split by job.
    return Volume(p.stat().st_dev, str(p.anchor or p), shutil.disk_usage(p).free)


@dataclass(frozen=True)
class Inventory:
    target: Target
    xml_count: int = 0
    xml_bytes: int = 0
    files: int = 0
    file_bytes: int = 0
    candidates: int = 0
    candidate_bytes: int = 0
    excluded: int = 0
    formats: tuple = ()
    metadata: object = None
    documents: object = None
    metadata_error: str = ''
    document_error: str = ''
    volume_error: str = ''
    work: Volume | None = None
    temp: Volume | None = None
    metadata_checked: str = ''
    document_checked: str = ''
    document_notice: str = ''


def _source(target):
    from app import portable_insight_v027_a52 as access
    if target.profile != 'noark5' or not target.source or not target.work:
        raise ValueError('Registrert Noark 5 Source/Work mangler')
    root = access._root(Path(target.source))
    work = Path(target.work).resolve(strict=False)
    if work.is_relative_to(root) or root.is_relative_to(work):
        raise ValueError('Source og Work overlapper')
    return root, work


def refresh_volumes(result):
    """Re-read free space; a prior inventory never attests available capacity."""
    try:
        root, work = _source(result.target)
        temp = Path(tempfile.gettempdir()).resolve(strict=True)
        if temp.is_relative_to(root) or temp.is_relative_to(work):
            raise ValueError('Midlertidig mappe ligger i Source eller Work')
        return replace(result, work=volume(result.target.work), temp=volume(str(temp)), volume_error='')
    except (OSError, ValueError, RuntimeError) as exc:
        return replace(result, work=None, temp=None, volume_error=str(exc))


def same_inventory_root(previous, current):
    """Root timestamp alone is not an input-file change.

    Equal root identity is necessary when signatures differ. Membership and
    individual file signatures are checked separately by the scoped survey.
    Unknown filesystem identity remains conservative.
    """
    return (previous == current or bool(previous and current and previous[3]
            and previous[2:4] == current[2:4]))


def inspect_metadata(target, *, limits=None, cancelled=None, progress=None, observe=None, measure=None):
    """Only stat registered root XMLs. No report or document traversal."""
    from app import portable_insight_v027_a52 as access
    from app import insight_preparation_v027_a52 as prep
    from app import index_preflight_v027_a54 as estimate
    result = Inventory(target, document_error='Ikke undersøkt')
    access._check(cancelled)
    try:
        root, _ = _source(target)
        result = refresh_volumes(result)
        before = access._signature(root) if observe else None
        proof = [('.', before)] if observe else []
        if observe: observe('.', before)
        names = {}
        for p in root.iterdir():
            access._check(cancelled)
            if p.name.casefold() in prep.ROOTS:
                names.setdefault(p.name.casefold(), []).append(p.name)
        if len(names.get('arkivstruktur.xml', ())) != 1:
            raise ValueError('Mangler entydig arkivstruktur.xml for innsyn')
        size = files = 0
        for key, matches in names.items():
            access._check(cancelled)
            if len(matches) != 1:
                raise ValueError('Flertydig rot-XML: '+key)
            sig = access._signature(access._file(root, matches[0]))
            if observe:
                observe(matches[0], sig)
                proof.append((matches[0], sig))
            size += sig[0]; files += 1
            if measure: measure(files, size, files)
        if observe:
            # Verify the scoped membership and every measured XML stat even
            # if a root timestamp has changed on a network share.
            from app.resource_survey_v027_a59 import verify_proof
            if not verify_proof(target, tuple(proof), cancelled=cancelled):
                raise ValueError('XML-grunnlaget kunne ikke bekreftes etter ressursmålingen. '
                                 'Kontroller tilgang, filnavn og filsignaturer; undersøk på nytt.')
        access._check(cancelled)
        return replace(result, xml_count=files, xml_bytes=size,
                       metadata=estimate.metadata_estimate(size, 0),
                       metadata_checked=datetime.now().astimezone().isoformat(timespec='seconds'))
    except (OSError, ValueError, RuntimeError) as exc:
        access._check(cancelled)
        return replace(result, metadata_error=str(exc))


def inspect_documents(result, *, limits=None, cancelled=None, progress=None, observe=None, measure=None):
    """Add a complete document inventory to the already finished XML phase."""
    from app import portable_insight_v027_a52 as access
    from app import document_index_v027_a53 as docs
    from app import index_preflight_v027_a54 as estimate
    access._check(cancelled)
    try:
        root, _ = _source(result.target)
        before = access._signature(root) if observe else None
        if observe:
            from app.document_scope_v027_a29 import document_root
            folder_before = document_root(root)
            # Independent directory identity; do not consume one of the
            # scanner's before/after signature observations.
            folder_identity = docs._directory_identity(folder_before)
            observe('.', before)
        notices = []
        entries, _, _ = docs.scan_inventory(root, limits=limits, cancelled=cancelled,
                                            progress=progress, observe=observe, measure=measure,
                                            notice=notices.append)
        counts = Counter(); files = file_bytes = candidates = candidate_bytes = 0
        for e in entries:
            access._check(cancelled)
            counts['Sperret' if e.blocked else (Path(e.relative).suffix.casefold() or '(uten endelse)')] += 1
            if not e.blocked: files += 1
            file_bytes += e.size
            if docs._initial(e, limits)[0] == 'pending':
                candidates += 1; candidate_bytes += e.size
        de = estimate.document_estimate(entries, limits=limits)
        access._check(cancelled)
        if observe:
            after = access._signature(root)
            folder_after = document_root(root)
            if (not same_inventory_root(before, after) or folder_before != folder_after
                    or folder_identity != docs._directory_identity(folder_after)):
                raise ValueError('Dokumentmappen eller rotidentiteten ble endret under ressursmålingen. '
                                 'Kontroller valgt uttrekk og undersøk på nytt.')
        return replace(result, files=files, file_bytes=file_bytes, candidates=candidates,
                       candidate_bytes=candidate_bytes, excluded=len(entries)-candidates,
                       formats=tuple(sorted(counts.items())), documents=de, document_error='',
                       document_notice=' '.join(notices), document_checked=datetime.now().astimezone().isoformat(timespec='seconds'))
    except (OSError, ValueError, RuntimeError) as exc:
        access._check(cancelled)
        return replace(result, files=0, file_bytes=0, candidates=0, candidate_bytes=0,
                       excluded=0, formats=(), documents=None, document_error=str(exc),
                       document_checked='', document_notice='')


def inspect(target, *, limits=None, cancelled=None, progress=None):
    """Compatibility: complete read-only inventory, no report required."""
    result = inspect_metadata(target, limits=limits, cancelled=cancelled, progress=progress)
    return inspect_documents(result, limits=limits, cancelled=cancelled, progress=progress)


def inspect_batch(targets, *, limits=None, cancelled=None, progress=None):
    from app.portable_insight_v027_a52 import _check
    rows = []
    for target in targets:
        _check(cancelled)
        if progress: progress(target.job_id + ': kartlegger XML og dokumentinventar')
        rows.append(inspect(target, limits=limits, cancelled=cancelled, progress=progress))
    return tuple(rows)


@dataclass(frozen=True)
class Capacity:
    seconds: tuple[float, float] | None
    extra_bytes: tuple[int, int]
    volumes: tuple
    blocked: tuple[str, ...]


def capacity(inventories, plans, *, limits=None):
    """Sum persistent extra Work across jobs; max temporary demand per volume."""
    reserve = (limits or DEFAULT).reserve
    groups = {}; blocked = []; lo = hi = 0; tlo = thi = 0.0
    unknown_time = False
    def account(v, work=0, temp=0):
        g = groups.setdefault(v.device, [v.label, v.free, 0, 0])
        g[1] = min(g[1], v.free); g[2] += work; g[3] = max(g[3], temp)
    for inv in inventories:
        ids = plans.get(inv.target.job_id, ())
        meta, doc = A270 in ids, A280 in ids
        if not (meta or doc): continue
        prefix = inv.target.job_id + ': '
        # A280 also needs an A37 object projection. Charge the broad XML
        # estimate once, even when A270 itself is not selected.
        if inv.metadata is None or inv.metadata_error:
            blocked.append(prefix + (inv.metadata_error or 'Ukjent XML-anslag'))
        if doc and (inv.documents is None or inv.document_error):
            blocked.append(prefix + (inv.document_error or 'Ukjent dokumentanslag'))
        if inv.volume_error or not inv.work or not inv.temp:
            blocked.append(prefix + (inv.volume_error or 'Ukjent lagringskapasitet'))
            continue
        estimates = [inv.metadata] + ([inv.documents] if doc else [])
        for e in estimates:
            if e is None: continue
            if e.extra_bytes is None:
                blocked.append(prefix + 'Ukjent ressursanslag'); continue
            if e.seconds is None:
                unknown_time = True
            else:
                tlo += e.seconds[0]; thi += e.seconds[1]
            lo += e.extra_bytes[0]; hi += e.extra_bytes[1]
            account(inv.work, work=e.extra_bytes[1])
            if e.temp_bytes:
                account(inv.temp, temp=e.temp_bytes)
    for label, free, persistent, temporary in groups.values():
        if persistent + temporary + reserve > free:
            blocked.append(label + ': samlet øvre indeksanslag og diskreserve overstiger ledig plass.')
    return Capacity(None if unknown_time else (tlo,thi), (lo,hi), tuple(tuple(g) for g in groups.values()), tuple(blocked))


def size_text(n):
    return f'{n/(1024*MIB):.2f} GiB' if n >= 1024*MIB else f'{n/MIB:.2f} MiB'


def time_text(seconds):
    if seconds >= 3600: return f'{seconds/3600:.1f} t'
    if seconds >= 60: return f'{seconds/60:.1f} min'
    return f'{seconds:.1f} s'


def interval(values, formatter):
    return 'Ukjent' if values is None else '–'.join(formatter(x) for x in values)


def estimate_text(e):
    return 'Ukjent' if e is None else interval(e.seconds,time_text) + ' / ' + interval(e.extra_bytes,size_text)


def format_inventory(inv):
    return '\n'.join((inv.target.job_id + ' · ' + inv.target.name,
        f'Rot-XML: {inv.xml_count} filer · {size_text(inv.xml_bytes)} (indeksgrunnlag uten arkivuttrekk.xml)' if not inv.metadata_error else 'XML: '+inv.metadata_error,
        f'Dokumenter: {inv.files:,} filer · {size_text(inv.file_bytes)}; {inv.candidates:,} kandidater · {size_text(inv.candidate_bytes)}, {inv.excluded:,} utelatelser' if not inv.document_error else 'Dokumentinventar: '+inv.document_error,
        *(('Dokumentinventar: '+inv.document_notice,) if inv.document_notice else ()),
        'Filendelser: '+(', '.join(f'{n}: {c}' for n,c in inv.formats) or 'ingen registrert'),
        'A270 (tid / ekstra plass): '+estimate_text(inv.metadata) + (' · '+inv.metadata_checked if inv.metadata_checked else ''),
        'A280 (tid / ekstra plass, uten A37): '+estimate_text(inv.documents) + (' · '+inv.document_checked if inv.document_checked else ''),
        *(('A270 grunnlag: '+inv.metadata.basis,) if inv.metadata else ()),
        *(('A280 grunnlag: '+inv.documents.basis,) if inv.documents else ()),
        'Work: '+(size_text(inv.work.free)+' ledig på '+inv.work.label if inv.work else inv.volume_error or 'ukjent'),
        'Temp: '+(size_text(inv.temp.free)+' ledig på '+inv.temp.label if inv.temp else 'ukjent'),
        'Grove planleggingsintervaller, ikke målt kjøretid eller full lagringsprognose. A280 uten A270 belastes også XML-anslaget for A37.'))


def format_capacity(c):
    lines = ['Valgte indeksjobber – anslått ekstra tid: '+interval(c.seconds,time_text),
             'Ekstra Work-plass: '+interval(c.extra_bytes,size_text)]
    lines.extend(f'{label}: øvre Work {size_text(persistent)}, temp {size_text(temporary)}, ledig {size_text(free)} (diskreserve i tillegg)' for label,free,persistent,temporary in c.volumes)
    lines.extend('SPERRET: '+reason for reason in c.blocked)
    lines.append('Anslaget gjelder bare nye indekser; ordinær kontroll, rapporter og pakker kommer i tillegg. Faktisk kapasitet kontrolleres igjen ved indeksstart.')
    return '\n'.join(lines)
