"""A28: read-only advisory status, exact reference browsing and explicit reuse.

A view holds one checked bundle per refresh, not one file read per row.
No normative rules, review decisions or historical comments are inferred.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .dakm_consumer.contract import VERSION_IDS
from .knowledge_v027_a27 import (
    CACHE, LookupTarget, KnowledgeError, TextSuggestion, preferences,
    analysis_target, format_target, suggestion, note_with_provenance,
)

STATUS_LABELS = {
    'available': 'Med standardtekst',
    'empty': 'Ingen godkjent tekst',
    'missing': 'Ikke i katalogen',
    'version': 'Versjon uavklart / ikke relevant',
    'unsupported': 'Ikke koblet',
    'offline': 'Kunnskapsbase utilgjengelig',
    'disabled': 'Ikke konfigurert',
}
FILTERS = (
    ('Alle', 'all'), ('Med standardtekst', 'available'),
    ('Uten godkjent standardtekst', 'empty'),
    ('Mangler katalogtreff / versjon / kobling', 'unresolved'),
    ('Kunnskapsbase utilgjengelig', 'unavailable'),
)
MAX_REUSE_TARGETS = 50


def known_version(value):
    if isinstance(value, str):
        if value in ('3.1', '4.0', '5.0'):
            value = 'noark.5.' + value
        if value in VERSION_IDS:
            return value
    return None


def matches_status(status, filter_key):
    if filter_key == 'all':
        return True
    if filter_key == 'unresolved':
        return status in ('missing', 'version', 'unsupported')
    if filter_key == 'unavailable':
        return status in ('offline', 'disabled')
    return status == filter_key


@dataclass(frozen=True)
class Availability:
    status: str
    count: int = 0
    reason: str = ''

    @property
    def label(self):
        return (f'{self.count} godkjent' if self.status == 'available'
                else STATUS_LABELS[self.status])


@dataclass(frozen=True)
class Choice:
    """Identity includes revision/language/bundle, not just identical wording."""
    key: tuple
    target: LookupTarget
    item: TextSuggestion


class KnowledgeView:
    """One consistent, optional bundle snapshot for a view refresh or dialog."""

    def __init__(self, settings: Mapping, *, force=False, cache=CACHE):
        self.bundle = None
        self.error = ''
        self.state = 'disabled'
        self.language = 'NO-BM'
        self._results = {}
        self._availability = {}
        try:
            path, self.language = preferences(settings)
            if path:
                self.bundle = cache.load(path, force=force)
                self.state = 'ready'
        except KnowledgeError as exc:
            self.state, self.error = 'offline', str(exc)

    @property
    def revision(self):
        return self.bundle.revision if self.bundle is not None else None

    @property
    def stamp(self):
        return (self.state, self.language, self.revision, self.error)

    @property
    def status_text(self):
        if self.bundle is None:
            return STATUS_LABELS[self.state] + (': ' + self.error if self.error else '')
        return f'DAKM: {self.language} · pakke {self.revision[:12]}…'

    def target_for_reference(self, reference, version=None):
        """Only exact catalogue keys; no heuristic relationship inference."""
        if self.bundle is None or reference not in self.bundle.refs:
            return None
        data = self.bundle.refs[reference]
        versions = data['available_versions']
        if versions:
            version = known_version(version)
            if version is None:
                raise KnowledgeError('Velg dokumentert Noark-versjon for denne referansen.')
            return LookupTarget(reference, version)
        return LookupTarget(reference)

    def rows(self, dataset='', query=''):
        """Browse all declared datasets, incl. tests, review and valuesets."""
        if self.bundle is None:
            return ()
        query = query.strip().casefold()
        return tuple(sorted((r for r in self.bundle.refs.values()
                             if (not dataset or r['dataset'] == dataset)
                             and (not query or query in (r['reference'] + ' ' + r['name']).casefold())),
                            key=lambda r: (r['dataset'], r['reference'])))

    def result(self, target):
        if self.bundle is None:
            raise KnowledgeError(self.status_text)
        if target not in self._results:
            try:
                self._results[target] = self.bundle.lookup(
                    target.reference, self.language, target.version)
            except (ValueError, KeyError, TypeError) as exc:
                raise KnowledgeError(str(exc)) from exc
        return self._results[target]

    def choices(self, target):
        result = self.result(target)
        out = []
        for i, entry in enumerate(result['entries']):
            item = suggestion(result, i)
            if not item.text:
                continue
            # Related references are intentionally NOT additional targets.
            if result['reference'] not in (entry['reference'], *entry['additional_targets']):
                continue
            key = (result['bundle_revision'], entry['profile'], entry['id'],
                   entry['assessment_revision'], entry['language'],
                   entry['translation']['revision'], item.text)
            out.append(Choice(key, target, item))
        return tuple(out)

    def availability(self, target):
        if target is None:
            return Availability('unsupported')
        if self.bundle is None:
            return Availability(self.state, reason=self.error)
        if target not in self._availability:
            try:
                result = self.result(target)
                if not result['found']:
                    status = Availability('missing')
                elif not result.get('applicable'):
                    status = Availability('version')
                else:
                    count = len(self.choices(target))
                    status = Availability('available', count) if count else Availability('empty')
            except KnowledgeError as exc:
                status = Availability('offline', reason=str(exc))
            self._availability[target] = status
        return self._availability[target]

    def analysis_status(self, kind, payload):
        try:
            target = analysis_target(kind, payload)
        except KnowledgeError as exc:
            return Availability('version', reason=str(exc))
        return self.availability(target)

    def format_status(self, puid):
        return self.availability(format_target(puid))

    def compatible(self, source: Choice, candidates):
        """Only the identical approved assessment on each explicitly targeted ref.

        Every destination receives its own provenance, including actual version.
        A stale source choice from another bundle/language cannot be reused.
        """
        out = {}
        for target in dict.fromkeys(candidates):
            if target is None:
                continue
            for choice in self.choices(target):
                if choice.key == source.key:
                    out[target] = choice
                    break
        return out


@dataclass(frozen=True)
class ReuseResult:
    saved: tuple
    failed: object = None
    error: str = ''
    remaining: tuple = ()


def save_reuse(view, source, selected, text, writer):
    """Preflight every destination before first write; stop on first failure.

    writer receives (destination, note). Existing ledger appends are not a
    transaction across rows; return exact partial outcome, never auto-retry.
    """
    selected = tuple(selected)
    if not selected or len(selected) > MAX_REUSE_TARGETS:
        raise KnowledgeError(f'Velg 1–{MAX_REUSE_TARGETS} mål.')
    if len(set(selected)) != len(selected):
        raise KnowledgeError('Dupliserte mål i felles merknad.')
    if not text.strip():
        raise KnowledgeError('Merknaden kan ikke være tom.')
    compatible = view.compatible(source, selected)
    if len(compatible) != len(selected):
        raise KnowledgeError('Standardteksten gjelder ikke alle valgte mål. Ingen merknader lagret.')
    notes = [(target, note_with_provenance(text, [compatible[target].item]))
             for target in selected]
    saved = []
    for i, (target, note) in enumerate(notes):
        try:
            writer(target, note)
        except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            return ReuseResult(tuple(saved), target, str(exc), selected[i+1:])
        saved.append(target)
    return ReuseResult(tuple(saved))
