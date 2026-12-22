"""Bind a DWM A140 execution to its separate Siegfried evidence identity.

The durable raw result is authoritative: never infer a mapping from timestamps,
latest directory, file counts or the prefix of a run ID. Historical files are
read only. An unknown or broad document scope cannot be reused for aftercare.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re

from app.document_scope_v027_a29 import inventory_key, linked, scope_name

A140 = 'siegfried_pronom_identification'
RUN = re.compile(r'^\d{8}T\d{6}Z-[0-9a-f]{8,32}$')
RAW = 'wf/results/raw-results.jsonl'


class SiegfriedBindingError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise SiegfriedBindingError(message)


def _token(value):
    return str(value or '').replace('\\', '/').rstrip('/').casefold()


def member(work, relative):
    root = Path(work).resolve(strict=True)
    value = str(relative)
    path = PurePosixPath(value)
    require(value and not path.is_absolute() and ':' not in value
            and '\\' not in value and all(x not in ('', '.', '..') for x in value.split('/')),
            'Utrygg Work-referanse: ' + value)
    result = root
    for part in path.parts:
        result = result / part
        require(not linked(result), 'Lenke i Work-referanse: ' + value)
    require(result.is_file() and result.resolve(strict=True).is_relative_to(root),
            'Mangler sikker Work-fil: ' + value)
    return result


def read(path, limit=24_000_000):
    require(path.stat().st_size <= limit, 'Evidensfil er for stor: ' + path.name)
    doc = json.loads(path.read_text(encoding='utf-8'))
    require(isinstance(doc, dict), 'Ugyldig JSON: ' + path.name)
    return doc


def _digest(path):
    digest = sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


@dataclass(frozen=True)
class Binding:
    dwm_run_id: str
    evidence_run_id: str
    manifest: Path
    statistics: Path
    scope: str
    files_total: int


def _raw_binding(work, job, dwm_run_id, *, location=None):
    """Stream only exact A140 raw-result matches for this durable job."""
    ids = set()
    token = lambda value: _token(location.live(value) if location else value)
    source = token(job.get('source_extraction') or job.get('source_root'))
    uid = str(job.get('job_uid') or '')
    jid = str(job.get('job_id') or '')
    require(uid and jid and source, 'Work-jobben mangler kildeidentitet.')
    with member(work, RAW).open('r', encoding='utf-8') as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict) or row.get('run_id') != dwm_run_id:
                continue
            if row.get('operation_id') != A140:
                continue
            require(row.get('job_uid') == uid and row.get('job_id') == jid
                    and token(row.get('source_root')) == source,
                    'A140-råresultat har en annen jobb- eller kildeidentitet.')
            require(row.get('ok') is True, 'A140-råresultatet er ikke vellykket.')
            data = row.get('data')
            require(isinstance(data, dict) and data.get('evidence_type') ==
                    'dwm_siegfried_pronom_identification', 'Ugyldig A140-råresultat.')
            evidence_id = str(data.get('run_id') or '')
            count = data.get('files_total')
            require(RUN.fullmatch(evidence_id) and type(count) is int and count >= 0,
                    'A140-råresultatet mangler gyldig evidens-ID eller filantall.')
            ids.add((evidence_id, count))
    require(len(ids) == 1, 'DWM A140 har ingen entydig kobling til Siegfried-evidens.')
    return next(iter(ids))


def resolve_binding(work, dwm_run_id, *, verify_inventory=False):
    """Resolve the exact completed run, requiring document-only evidence.

    The cheap variant checks manifest/statistics and durable run identity.
    Before execution the caller also validates the streaming inventory and hash.
    """
    work = Path(work)
    require(isinstance(dwm_run_id, str) and RUN.fullmatch(dwm_run_id),
            'Ugyldig DWM-kjørings-ID.')
    root = read(member(work, 'job.json'))
    job = root.get('job')
    require(isinstance(job, dict) and root.get('job_uid') == job.get('job_uid'),
            'Ugyldig varig Work-jobbidentitet.')
    jid = str(job.get('job_id') or '')
    require(re.fullmatch(r'[A-Za-z0-9_-]{1,80}', jid), 'Ugyldig jobb-ID.')
    meta = read(member(work, 'run_logs/' + jid + '/' + dwm_run_id + '.json'))
    require(meta.get('run_id') == dwm_run_id and meta.get('job_id') == jid
            and meta.get('job_uid') == job.get('job_uid')
            and meta.get('run_kind') == 'subjob' and meta.get('operation_id') == A140
            and meta.get('status') == 'finished', 'A140 mangler verifisert ferdig DWM-kjøring.')
    from noark5_workflow.core.portable_work_v032_a14 import WorkLocation
    location = WorkLocation(work, root)
    token = lambda value: _token(location.live(value))
    evidence_id, count = _raw_binding(work, job, dwm_run_id, location=location)
    folder = 'external_evidence/siegfried/' + evidence_id + '/'
    manifest = member(work, folder + 'manifest.json')
    statistics = member(work, folder + 'pronom_statistics.json')
    m, s = read(manifest), read(statistics)
    require(m.get('file_type') == 'dwm-siegfried-run' and m.get('run_id') == evidence_id
            and s.get('run_id') == evidence_id and m.get('job_id') == jid
            and m.get('job_uid') == job.get('job_uid')
            and token(m.get('source_root')) == token(job.get('source_extraction') or job.get('source_root'))
            and m.get('files_total') == count and s.get('files_total') == count,
            'Siegfried-evidensen stemmer ikke med A140-råresultatet.')
    scope = scope_name(m.get('source_scope'))
    require(scope and scope == scope_name(s.get('source_scope')),
            'Historisk eller ukjent Siegfried-omfang. Ny A140 med DOKUMENT/DOKUMENTER kreves.')
    if verify_inventory:
        inventory = member(work, folder + 'file_inventory.jsonl')
        digest = sha256()
        actual = 0
        with inventory.open('rb') as stream:
            for line in stream:
                digest.update(line)
                row = json.loads(line)
                require(isinstance(row, dict), 'Ugyldig filinventar.')
                inventory_key(row.get('path'), scope)
                actual += 1
        require(actual == count and digest.hexdigest() == m.get('inventory_sha256'),
                'Siegfried-inventarets antall eller SHA-256 stemmer ikke.')
    return Binding(dwm_run_id, evidence_id, manifest, statistics, scope, count)


def verify_canonical_binding(work, dwm_run_id, source):
    binding = resolve_binding(work, dwm_run_id)
    manifest = member(work, source.get('manifest') or '')
    statistics = member(work, source.get('file') or '')
    require(manifest == binding.manifest and statistics == binding.statistics,
            'A210 valgte ikke det eksakte Siegfried-resultatet for DWM-kjøringen.')
    require(_digest(manifest) == source.get('manifest_sha256')
            and _digest(statistics) == source.get('sha256'),
            'A210 refererer Siegfried-evidens med feil SHA-256.')
    return binding
