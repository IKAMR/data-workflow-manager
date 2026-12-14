"""Bounded, read-only Work suggestions and explicit provisional registration proof."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat

MARKER = 'dwm-registration-v1.json'
MAX_ENTRIES = 256
MAX_XML = 8_000_000


def identity(path):
    p = Path(path).absolute()
    for part in (*reversed(p.parents), p):
        s = part.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Lenke/junction i registreringsgrunnlaget')
    s = p.stat()
    if not stat.S_ISDIR(s.st_mode) or not s.st_ino:
        raise ValueError('Mappeidentitet kan ikke verifiseres')
    return [str(p.resolve()), str(s.st_dev), str(s.st_ino)]


def entries(path):
    result = []
    for p in Path(path).iterdir():
        if len(result) >= MAX_ENTRIES:
            raise ValueError('For mange elementer for hurtigundersøkelse')
        s = p.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Lenke/junction i Work')
        result.append(p)
    return result


def digest(path):
    p = Path(path)
    s = p.lstat()
    if (not stat.S_ISREG(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 0x400
            or s.st_size > MAX_XML):
        raise ValueError('Kildeevidens kan ikke verifiseres')
    with p.open('rb') as f:
        data = f.read(MAX_XML + 1)
    if len(data) != s.st_size or p.stat().st_mtime_ns != s.st_mtime_ns:
        raise ValueError('Kildeevidens endret under lesing')
    return hashlib.sha256(data).hexdigest()


def registration_proof(source, work, original):
    from app.basic_start_v0111_a1 import ensure_separate_source_and_work
    ensure_separate_source_and_work(Path(source), Path(work))
    source_id, work_id = identity(source), identity(work)
    sha = digest(original)
    if source_id != identity(source) or work_id != identity(work):
        raise ValueError('Source eller Work endret under registrering')
    return dict(schema=1, source=source_id, work=work_id,
                original=str(Path(original).resolve(strict=True)), sha256=sha)


def establish_registration(source, work, original):
    """Write exclusively, before importing any evidence; never replace a proof."""
    root = Path(work)
    marker = root / MARKER
    if marker.exists():
        if (root / 'metadata' / 'depot_metadata.json').is_file():
            return  # established canonical job; no new proof or adoption
        if inspect_registration(root, source, original) != 'registration':
            raise ValueError('Eksisterende registrering kan ikke verifiseres')
        return
    if entries(root):
        return  # legacy/other data: no retroactive assertion of identity
    proof = registration_proof(source, work, original)
    with marker.open('x', encoding='utf-8') as f:
        json.dump(proof, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())


def inspect_registration(work, source, original=None):
    """Only a marker plus bare exact source copies qualify; no results or manifests.

    Legacy copies without the independent identity record are explicitly unknown.
    Do not adopt a stored job UID, overwrite a prior control, or infer identity
    from XML bytes alone.
    """
    root = Path(work)
    try:
        top = entries(root)
        names = {p.name for p in top}
        if not names or names - {MARKER, 'metadata'}:
            return None
        copies = []
        if 'metadata' in names:
            md = entries(root / 'metadata')
            if {p.name for p in md} != {'source_evidence'}:
                return None
            evidence = entries(md[0])
            if not evidence:
                return None
            for item in evidence:
                if not re.fullmatch(r'info-[0-9a-f]{16}', item.name):
                    return None
                nested = entries(item)
                if {p.name for p in nested} != {'source'}:
                    return None
                files = entries(nested[0])
                if len(files) != 1 or files[0].suffix.casefold() != '.xml':
                    return None
                copies.extend(files)
        if MARKER not in names:
            return 'evidence_only' if copies else None
        marker = root / MARKER
        if marker.stat().st_size > 16_384:
            return 'evidence_only'
        record = json.loads(marker.read_text(encoding='utf-8'))
        if not isinstance(record, dict) or record.get('schema') != 1:
            return 'evidence_only'
        if original is not None and str(Path(original).resolve()) != record.get('original'):
            return 'evidence_only'
        current = registration_proof(source, work, record['original'])
        if current != record or any(digest(p) != record['sha256'] for p in copies):
            return 'evidence_only'
        return 'registration'
    except (OSError, ValueError, KeyError, TypeError):
        return 'evidence_only'


@dataclass(frozen=True)
class Candidate:
    path: Path
    status: str
    action: str


def verified_saved_registration(work, source, job_id):
    """Verify a saved draft with DWM's actual metadata-only layout.

    Unlike inspect_registration, this is ONLY for a job already explicitly
    opened from a joblist. The original proof and evidence are still required.
    No result files, incomplete imports, foreign identities or links qualify.
    """
    root = Path(work)
    try:
        files = {p.name: p for p in entries(root)}
        if set(files) - {MARKER, 'metadata', 'jobblister'} or MARKER not in files:
            return False
        if 'jobblister' in files:
            if any(p.suffix.casefold() != '.n5jobs' or not p.is_file()
                   for p in entries(files['jobblister'])):
                return False
        def read_json(p):
            if not p.is_file() or p.stat().st_size > MAX_XML:
                raise ValueError('Ugyldig registreringsfil')
            return json.loads(p.read_text(encoding='utf-8'))
        record = read_json(files[MARKER])
        if record != registration_proof(source, root, record['original']):
            return False
        def same_original(value):
            # The import manifest may retain a Windows short path while the
            # registration marker stores the canonical resolved path. Require
            # that the absolute path still resolves to the same marked file.
            if not isinstance(value, str) or not value:
                return False
            path = Path(value)
            return (path.is_absolute()
                    and path.resolve(strict=True) == Path(record['original']))

        if 'metadata' not in files:
            return True
        meta = {p.name: p for p in entries(files['metadata'])}
        if set(meta) - {'source_evidence', 'depot_metadata.json', 'info-working.xml'}:
            return False
        if 'source_evidence' not in meta:
            return False
        if 'info-working.xml' in meta and not meta['info-working.xml'].is_file():
            return False
        evidence = entries(meta['source_evidence'])
        if len(evidence) != 1 or not re.fullmatch(r'info-[0-9a-f]{16}', evidence[0].name):
            return False
        per = {p.name: p for p in entries(evidence[0])}
        if set(per) != {'source', 'manifest.json'}:
            return False
        preserved = entries(per['source'])
        if len(preserved) != 1 or digest(preserved[0]) != record['sha256']:
            return False
        manifest = read_json(per['manifest.json'])
        if (manifest.get('job_id') != job_id or manifest.get('preservation_status') != 'preserved'
                or manifest.get('evidence_import_id') != evidence[0].name
                or not same_original(manifest.get('original_path'))
                or manifest.get('sha256') != record['sha256']
                or Path(manifest.get('preserved_file') or '') != preserved[0].relative_to(root)):
            return False
        if 'depot_metadata.json' in meta:
            stored = read_json(meta['depot_metadata.json'])
            imports = stored.get('source_imports', [])
            if (len(imports) != 1 or imports[0].get('sha256') != record['sha256']
                    or not same_original(imports[0].get('path'))):
                return False
        return True
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def selected_work_row(rows, source, work, targets, active_id, approval=None):
    """Decorate the live selection only; never infer ownership from aNN.

    This is display state, not permission to reuse Work. On restart or if
    there is no exact binding, keep the original inspection/guard status.
    """
    from dataclasses import replace
    def same_path(left, right):
        return bool(left and right and os.path.normcase(os.path.abspath(left))
                    == os.path.normcase(os.path.abspath(right)))
    rows = tuple(rows)
    i = next((i for i, row in enumerate(rows) if same_path(row.path, work)), None)
    if i is None:
        return rows, None
    row = rows[i]
    t = next((t for t in targets if t.job_id == active_id
              and same_path(t.source, source) and same_path(t.work, work)), None)
    # Session-approved registration or the canonical Work format identified
    # by the original guard. Don't claim historical/unknown foreign Work.
    approved = bool(approval and len(approval) >= 3
        and same_path(approval[0], source) and same_path(approval[1], work)
        and approval[2] in ('same_job', 'registration', 'empty'))
    if t is not None and row.action not in ('Opprett og velg', 'Velg annen Work', 'Undersøk manuelt'):
        if t.fresh and t.uid.startswith('draft:') and approved and row.action in ('Velg', 'Bekreft gjenbruk', 'Undersøk jobbliste', 'Åpne riktig jobbliste'):
            row = replace(row, status='Valgt Work – registrering pågår ('+t.job_id+')',
                          action='Allerede valgt')
        elif row.action == 'Åpne riktig jobbliste' and approved:
            row = replace(row, status='Valgt Work · '+row.status, action='Allerede valgt')
        rows = rows[:i] + (row,) + rows[i+1:]
    return rows, i


def stored_job_status(root):
    """Read only matching canonical snapshots; never infer status from filenames."""
    from noark5_workflow.core.job import JobStatus
    from noark5_workflow.core.work_job_store import WORK_JOB_FILE_TYPE, WORK_STATE_FILE_TYPE
    def read(name):
        p = root / name
        s = p.lstat()
        if (not stat.S_ISREG(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 0x400
                or s.st_size > 2_000_000):
            raise ValueError('Uverifisert statusfil')
        with p.open('rb') as f:
            return json.loads(f.read(2_000_001))
    try:
        definition, state = read('job.json'), read('job-state.json')
        if (definition.get('file_type') != WORK_JOB_FILE_TYPE
                or state.get('file_type') != WORK_STATE_FILE_TYPE
                or not definition.get('job_uid')
                or definition['job_uid'] != state.get('job_uid')):
            return ''
        status = JobStatus(state['state']['status']).value
        label = str(definition['job'].get('name', '') or '')[:120]
        return status + (' · ' + label if label else '')
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ''


def work_settings(settings, override=None):
    """Apply an explicit Source-local choice without saving Setup."""
    values = dict(settings)
    if override is not None:
        values.update(storage_layout_profile=override, storage_layout_profile_selected=True)
    return values


def mismatch_hint(source, layout):
    from app.storage_layouts import infer_package_root, load_storage_layouts
    patterns = [layout.match.get('extraction_relative_prefix', [])]
    patterns.extend(layout.match.get('extraction_relative_alternatives', []))
    expected = ' eller '.join('/'.join(parts) for parts in patterns if parts)
    matches = [item.label for item in load_storage_layouts()
               if item.roles.get('work_operations') and infer_package_root(source, item)]
    reason = ('Profilen forventer Source under ' + expected + '.' if expected
              else 'Profilen gir ingen Work-plassering for denne Source-mappen.')
    action = ('Prøv «' + matches[0] + '».' if matches
              else 'Kontroller Source i steg 1 eller bytt profil.')
    return reason + ' ' + action + ' Du kan også velge Work manuelt.'


def propose(source, settings, *, limit=40):
    from app.storage_profiles_v0110_a2 import resolve_storage_profile
    from app.storage_layouts import materialize_storage_roles, storage_layout_by_id
    from app.basic_work_guard_v0113_a3 import inspect_work
    from app.basic_start_v0111_a1 import ensure_separate_source_and_work
    from app.work_output_layout import validate_app_work_subfolder
    profile = resolve_storage_profile(settings)
    layout = storage_layout_by_id(profile)
    if not str(source or '').strip():
        return layout.label, (), 'Velg Source i steg 1 før du søker etter Work.'
    if profile == 'none':
        return layout.label, (), 'Automatiske forslag er slått av. Bytt profil eller velg Work manuelt.'
    try:
        identity(Path(source))
    except (OSError, ValueError) as exc:
        return layout.label, (), ('Kan ikke lese eller bekrefte Source. Kontroller stien i steg 1 '
                                  'og tilgangen til disken. ' + str(exc))
    roles = materialize_storage_roles(Path(source), layout_id=profile)
    if not roles.get('work_operations'):
        return layout.label, (), mismatch_hint(Path(source), layout)
    try:
        component = validate_app_work_subfolder(settings.get('app_work_subfolder', 'dwm'))
    except ValueError as exc:
        return layout.label, (), str(exc) + ' Rett app-undermappen i Setup eller velg Work manuelt.'
    base = roles['work_operations'] / component
    # Only inspect a bounded set of directories. Missing parent is not created.
    try:
        ensure_separate_source_and_work(Path(source), base)
        if base.exists():
            identity(base)
            children = entries(base)
        else:
            # Walk backwards to first existing parent and verify it.
            existing = base
            while existing != existing.parent and not existing.exists():
                existing = existing.parent
            identity(existing)
            children = []
        occupied = {p.name.casefold() for p in children}
        rows = []
        states = {
            'empty': ('Tom / bare jobblister', 'Velg'),
            'registration': ('Påbegynt registrering – ingen dokumentert kontrollkjøring', 'Bekreft gjenbruk'),
            'evidence_only': ('Kildeevidens – identitet ikke verifisert', 'Velg annen Work'),
            'same_job': ('Source stemmer – eksisterende jobb', 'Åpne riktig jobbliste'),
            'different_source': ('Annen Source', 'Velg annen Work'),
            'unknown_job': ('Eksisterende, uverifisert jobbgrunnlag', 'Undersøk jobbliste'),
            'unrelated': ('Annet innhold', 'Undersøk manuelt'),
        }
        for p in sorted(children, key=lambda p: p.name.casefold()):
            if not re.fullmatch(r'a\d{2,}', p.name.casefold()) or not p.is_dir():
                continue
            if len(rows) >= limit:
                break
            try:
                identity(p)
                obs = inspect_work(p, source, max_entries=MAX_ENTRIES)
                status, action = states[obs.kind]
                if obs.kind == 'same_job':
                    recorded = stored_job_status(p)
                    status += ' · ' + (recorded or 'Status ikke verifisert')
                rows.append(Candidate(p, status, action))
            except (ValueError, OSError):
                rows.append(Candidate(p, 'Utilgjengelig / ukjent', 'Undersøk manuelt'))
        number = next(n for n in range(1, MAX_ENTRIES + 2) if f'a{n:02d}' not in occupied)
        rows.append(Candidate(base / f'a{number:02d}', 'Neste ledige (forslag)', 'Opprett og velg'))
        return layout.label, tuple(rows), str(base)
    except (OSError, ValueError) as exc:
        return layout.label, (), ('Work kan ikke undersøkes. Kontroller mappetilgang eller velg Work manuelt. ' + str(exc))


def create_candidate(path, source):
    from app.basic_start_v0111_a1 import ensure_separate_source_and_work
    path = Path(path)
    ensure_separate_source_and_work(Path(source), path)
    parent = path.parent
    existing = parent
    while existing != existing.parent and not existing.exists():
        existing = existing.parent
    identity(existing)
    parent.mkdir(parents=True, exist_ok=True)
    identity(parent)
    path.mkdir(exist_ok=False)  # never silently select a concurrently created folder


def set_enabled(widget, enabled):
    current = (widget.isEnabledTo(widget.parentWidget())
               if hasattr(widget, 'isEnabledTo') and widget.parentWidget() is not None
               else widget.isEnabled())
    if current != bool(enabled):
        widget.setEnabled(bool(enabled))
