"""Noark 5 physical document scope; not a normative validation rule."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
import os
import re

DOCUMENT_NAMES = frozenset(('dokument', 'dokumenter'))
SCOPE_POLICY = 'noark5-document-folder-v1'


def linked(path: Path) -> bool:
    return path.is_symlink() or bool(getattr(path, 'is_junction', lambda: False)())


def document_root(source: Path) -> Path:
    root = Path(source).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('Uttrekksmappen finnes ikke.')
    matches = sorted((p for p in root.iterdir() if p.name.casefold() in DOCUMENT_NAMES),
                     key=lambda p: (p.name.casefold(), p.name))
    if not matches:
        raise ValueError('Ingen DOKUMENT/DOKUMENTER-mappe i valgt Noark 5-uttrekk. '
                         'Hele uttrekksmappen skannes ikke.')
    if len(matches) != 1 or linked(matches[0]) or not matches[0].is_dir():
        raise ValueError('Dokumentmappen er ikke entydig eller er en lenke. '
                         'Velg riktig Noark 5-uttrekk.')
    return matches[0]


def scope_name(value) -> str:
    if isinstance(value, str) and value.casefold() in DOCUMENT_NAMES:
        return value.upper()
    return ''


def reference_key(value, *, windows: bool | None = None) -> str:
    """Explicit relative reference, never guess basename or merge folder aliases."""
    if not isinstance(value, str):
        return ''
    value = value.strip().replace('\\', '/')
    while value.startswith('./'):
        value = value[2:]
    if not value or value.startswith('/') or ':' in value or '\x00' in value or len(value) > 2048:
        return ''
    parts = value.split('/')
    if len(parts) < 2 or parts[0].casefold() not in DOCUMENT_NAMES or any(
            p in ('', '.', '..') for p in parts):
        return ''
    parts[0] = parts[0].casefold()
    if windows is None:
        windows = os.name == 'nt'
    if windows:
        parts = [p.casefold() for p in parts]
    return '/'.join(parts)


REFERENCE_MODEL = 'dwm.a29.reference-diagnostics.v1'
REFERENCE_LABELS = {
    'missing': 'Manglende / tom filreferanse',
    'multiple': 'Flere filreferanser i samme dokumentobjekt',
    'absolute': 'Absolutt filsti (hardkodet)',
    'drive_relative': 'Stasjonsavhengig relativ filsti',
    'traversal': 'Filsti med ..-segment',
    'outside_scope': 'Filsti utenfor dokumentmappen',
    'invalid': 'Ubrukbar filreferanse',
    'missing_file': 'Ingen match i lagret dokumentinventar',
    'shared': 'Gjentatt bruk av samme filreferanse',
}


def reference_issue(value: str, count: int) -> str:
    """Explain an A29 matching limitation, not an independent normative test."""
    if count > 1:
        return 'multiple'
    path = value.strip().replace('\\', '/')
    if not path:
        return 'missing'
    if path.startswith('/') or re.match(r'^[A-Za-z]:/', path):
        return 'absolute'
    if re.match(r'^[A-Za-z]:', path):
        return 'drive_relative'
    while path.startswith('./'):
        path = path[2:]
    if '..' in path.split('/'):
        return 'traversal'
    if reference_key(value):
        return ''
    if path.split('/', 1)[0].casefold() not in DOCUMENT_NAMES:
        return 'outside_scope'
    return 'invalid'


def inventory_key(relative: str, scope: str) -> str:
    if (not isinstance(relative, str) or relative != relative.strip()
            or '\\' in relative or relative.startswith('./')):
        raise ValueError('Ugyldig filsti i dokumentinventaret.')
    key = reference_key(relative)
    if not key or key.split('/', 1)[0] != scope_name(scope).casefold():
        raise ValueError('Filinventaret omfatter filer utenfor registrert dokumentmappe. '
                         'Kj\u00f8r Siegfried p\u00e5 nytt med korrekt omfang.')
    return key


def count_or_none(value):
    return value if type(value) is int and value >= 0 else None


@dataclass(frozen=True)
class InventorySummary:
    scope: str
    files: int | None
    objects: int | None
    descriptions: int | None
    reason: str = ''

    @property
    def difference(self):
        if self.files is None or self.objects is None:
            return None
        return self.files - self.objects


def inventory_summary(report: dict, statistics: dict) -> InventorySummary:
    summary = report.get('summary') or {}
    objects = count_or_none(summary.get('document_object_count'))
    descriptions = count_or_none(summary.get('document_description_count'))
    scope = scope_name(statistics.get('source_scope'))
    if not statistics:
        return InventorySummary('', None, objects, descriptions, 'Ingen lagret Siegfried-statistikk.')
    if not scope:
        return InventorySummary('', None, objects, descriptions,
            'Historisk eller ukjent Siegfried-omfang: ikke et verifisert dokumentinventar. '
            'Kj\u00f8r Siegfried p\u00e5 nytt med korrekt dokumentmappe.')
    total = count_or_none(statistics.get('files_total'))
    groups = statistics.get('format_groups')
    if (total is None or not isinstance(groups, list) or any(
            not isinstance(g, dict) or count_or_none(g.get('count')) is None for g in groups)
            or sum(g['count'] for g in groups) != total):
        return InventorySummary(scope, None, objects, descriptions,
                                'Lagret filstatistikk har ufullstendige eller motstridende totaler.')
    return InventorySummary(scope, total, objects, descriptions)


def format_notes(records, raw_sha: str) -> dict:
    """Summarize existing ledger; a neutral note never changes a decision."""
    prefix = 'analysis-a6:'
    result = {}
    for record in records:
        target = record.get('target') or {}
        ident = target.get('target_id')
        if target.get('view_id') != 'analysis' or not isinstance(ident, str) or not ident.startswith(prefix):
            continue
        try:
            fields = json.loads(ident[len(prefix):])
        except (ValueError, TypeError):
            continue
        if not (isinstance(fields, list) and len(fields) == 2 and fields[0] == raw_sha
                and isinstance(fields[1], str) and fields[1]):
            continue
        kind = target.get('target_type')
        if kind != 'format_note' and kind not in ('format_assessment_accepted',
                'format_assessment_deviation', 'format_assessment_clarify'):
            continue
        state = result.setdefault(fields[1], {'decision': '', 'notes': 0, 'last_note': ''})
        if kind == 'format_note':
            state['notes'] += 1
            state['last_note'] = str(record.get('annotation_type') or 'note')
        else:
            state['decision'] = kind[len('format_assessment_'):]
    return result


def professional_display(decision: str, notes: dict | None) -> str:
    label = {'accepted': 'Faglig akseptert', 'deviation': 'Avvik',
             'clarify': 'Til avklaring', '': 'Ikke vurdert'}.get(decision, 'Ukjent')
    if not notes or not notes.get('notes'):
        return label
    note = {'note': 'Merknad', 'question': 'Sp\u00f8rsm\u00e5l', 'follow_up': 'Oppf\u00f8lging',
            'accepted_deviation': 'Akseptabelt avvik', 'deviation': 'Avviksmerknad'}.get(
                notes.get('last_note'), 'Merknad')
    return label + ' | ' + note if decision else note
