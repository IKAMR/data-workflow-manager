"""Optional, read-only common DAKM advisory integration. No validation rules."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Mapping

from .dakm_consumer import KnowledgeBase
from .dakm_consumer.contract import COMMON, VERSION_IDS

PATH_KEY = 'knowledge_bundle_path'
LANGUAGE_KEY = 'knowledge_language'
LANGUAGES = ('NO-BM', 'NO-NN')
MAX_BUNDLE_BYTES = 128 * 1024 * 1024


class KnowledgeError(ValueError):
    pass


def preferences(settings: Mapping) -> tuple[str, str]:
    path = settings.get(PATH_KEY, '')
    language = settings.get(LANGUAGE_KEY, 'NO-BM')
    if not isinstance(path, str) or not isinstance(language, str) or language not in LANGUAGES:
        raise KnowledgeError('Ugyldig kunnskapsbaseoppsett.')
    path = path.strip()
    if path and (not Path(path).is_absolute() or Path(path).suffix.lower() != '.json'):
        raise KnowledgeError('Velg en JSON-kunnskapspakke med absolutt filsti.')
    return path, language


class BundleCache:
    """Reuse a checked bundle; never return a stale bundle after a failed reload."""

    def __init__(self):
        self._key = None
        self._bundle = None

    def clear(self):
        self._key = self._bundle = None

    def load(self, filename: str, *, force=False) -> KnowledgeBase:
        try:
            if not filename:
                raise KnowledgeError('Ingen kunnskapspakke valgt. Se Setup / Kunnskapsbase.')
            path = Path(filename).resolve(strict=True)
            info = path.stat()
            key = (path, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino)
            if not path.is_file() or info.st_size > MAX_BUNDLE_BYTES:
                raise KnowledgeError('Ugyldig eller for stor kunnskapspakke (maks 128 MiB).')
            if not force and self._key == key and self._bundle is not None:
                return self._bundle
            self.clear()
            bundle = KnowledgeBase.load(path)
            if bundle.profile != COMMON:
                raise KnowledgeError('Kun den felles kunnskapsbasen kan brukes i DWM.')
            # The consumer validates reference/version keys; guard the display
            # data too, so a malformed locally supplied bundle cannot break Qt.
            for reference in bundle.refs.values():
                if any(not isinstance(value, dict) for value in reference['definitions'].values()):
                    raise KnowledgeError('Ugyldig definisjon i kunnskapspakken.')
            after = path.stat()
            if key != (path, after.st_size, after.st_mtime_ns, after.st_ctime_ns, after.st_ino):
                raise KnowledgeError('Kunnskapspakken ble endret under lesing. Prøv på nytt.')
            self._key, self._bundle = key, bundle
            return bundle
        except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RuntimeError) as exc:
            self.clear()
            raise KnowledgeError(str(exc)) from exc


CACHE = BundleCache()


@dataclass(frozen=True)
class LookupTarget:
    reference: str
    version: str | None = None


def format_target(puid) -> LookupTarget | None:
    if not isinstance(puid, str):
        return None
    if re.fullmatch(r'(?:x-)?fmt/\d+', puid):
        return LookupTarget(puid)
    # Only the explicitly unidentified state maps to DAKM UNKNOWN.
    if puid in ('__unidentified__', 'UNKNOWN'):
        return LookupTarget('UNKNOWN')
    return None


def analysis_target(kind, payload) -> LookupTarget | None:
    if not isinstance(payload, dict):
        return None
    if kind == 'format':
        return format_target(payload.get('puid'))
    if kind == 'metadata':
        mid, version = payload.get('metadata_id'), payload.get('version')
        if not isinstance(mid, str) or not re.fullmatch(r'M\d{3}', mid):
            return None
        # Do not assume the latest Noark release when the report has no version.
        if version in ('3.1', '4.0', '5.0'):
            version = 'noark.5.' + version
        if version not in VERSION_IDS:
            raise KnowledgeError('Noark-versjon mangler eller er ikke støttet i valgt delresultat.')
        return LookupTarget(mid, version)
    return None


def lookup(target: LookupTarget, settings: Mapping, *, force=False) -> dict:
    path, language = preferences(settings)
    try:
        return CACHE.load(path, force=force).lookup(target.reference, language, target.version)
    except (ValueError, KeyError, TypeError) as exc:
        raise KnowledgeError(str(exc)) from exc


def bundle_summary(bundle: KnowledgeBase, language: str) -> str:
    assessments = bundle.common['assessments']
    canonical = {'NO-BM': 'nb-NO', 'NO-NN': 'nn-NO'}[language]
    count = sum(canonical in a['translations'] for a in assessments)
    return (f'Felles kunnskapsbase · {len(bundle.refs)} referanser\n'
            f'{len(assessments)} vurderinger med godkjent tekst; {count} på valgt målform\n'
            f'Pakkerevisjon: {bundle.revision}\n'
            'Faglig støtte, ikke normativ kontroll eller depotgodkjenning.')


@dataclass(frozen=True)
class TextSuggestion:
    text: str
    provenance: str


def suggestion(result: Mapping, index: int) -> TextSuggestion:
    entry = result['entries'][index]
    translation = entry['translation']
    if translation['review_status'] != 'approved' or entry['profile'] != COMMON:
        raise KnowledgeError('Kun godkjente felles standardtekster kan brukes.')
    comment = translation['comment'].strip()
    action = translation['recommended_action'].strip()
    text = '\n\n'.join(x for x in (comment, ('Anbefalt tiltak: ' + action) if action else '') if x)
    provenance = (f'DAKM: {result["reference"]}; vurdering {entry["id"]}; '
                  f'rev. {entry["assessment_revision"]}/{translation["revision"]}; '
                  f'språk {entry["language"]}; '
                  f'Noark-versjon {result["noark_version"] or "ikke relevant"}; '
                  f'pakke {result["bundle_revision"]}')
    return TextSuggestion(text, provenance)


def note_with_provenance(text: str, sources: list[TextSuggestion]) -> str:
    text = text.strip()
    if not text or not sources:
        return text
    lines = list(dict.fromkeys(s.provenance for s in sources))
    return text + '\n\nKilde til valgt standardtekst (kan være tilpasset):\n' + '\n'.join(lines)
