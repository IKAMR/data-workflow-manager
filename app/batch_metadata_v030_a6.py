"""Optional batch metadata: distinguish received XML from editable DIAS METS.

Discovery and classification are read-only. Non-METS XML is retained separately
from canonical depot metadata; no false METS mapping or metadata review state.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import xml.etree.ElementTree as ET

MAX_INFO_BYTES = 8_000_000
METS_ROOT = '{http://www.loc.gov/METS/}mets'
LEGACY_ROOT = '{www.arkivverket.no/standarder/info}info'


@dataclass(frozen=True)
class InfoChoice:
    path: Path | None
    kind: str
    caption: str


def _read_source(path: Path) -> bytes:
    if not path.is_file() or path.is_symlink():
        raise ValueError('Metadatafilen er ikke en vanlig fil.')
    with path.open('rb') as stream:
        data = stream.read(MAX_INFO_BYTES + 1)
    if len(data) > MAX_INFO_BYTES:
        raise ValueError('Metadatafilen overstiger størrelsesgrensen.')
    return data


def classify_info(path: Path) -> str:
    try:
        root = ET.fromstring(_read_source(path))
    except (OSError, ValueError, ET.ParseError):
        return 'invalid'
    if root.tag == METS_ROOT:
        return 'mets'
    if root.tag == LEGACY_ROOT:
        return 'legacy-info'
    return 'other-xml'


def choose_info(matches, *, explicit: Path | None = None, skip: bool = False,
                shared=()) -> InfoChoice:
    """No automatic guessing among multiple or cross-job metadata sources."""
    if skip:
        return InfoChoice(None, 'skip', 'Utsatt – importeres senere')
    if explicit is not None:
        path = explicit
    elif len(matches) == 1 and matches[0] not in shared:
        path = matches[0]
    elif matches:
        return InfoChoice(None, 'ambiguous', 'Tvetydig/felles metadata – utsatt; dobbeltklikk for valg')
    else:
        return InfoChoice(None, 'missing', 'Ikke funnet – kan importeres senere')
    kind = classify_info(path)
    captions = {
        'mets': 'METS – importeres',
        'legacy-info': 'Eldre info.xml – kun kildeevidens',
        'other-xml': 'Annen XML – kun kildeevidens',
        'invalid': 'Ugyldig/utilgjengelig XML – DIAS utsettes',
    }
    return InfoChoice(path, kind, captions[kind])


def preserve_received_info(work: Path, path: Path, kind: str) -> Path:
    """Save byte-identical, hashed evidence outside the canonical METS store."""
    data = _read_source(path)
    sha = hashlib.sha256(data).hexdigest()
    identity = hashlib.sha256((str(path.resolve()) + '|' + sha).encode('utf-8')).hexdigest()
    root = Path(work) / 'metadata' / 'received_info' / identity
    # Reject redirected evidence paths, including on Windows.
    for parent in (root, root.parent, root.parent.parent, Path(work)):
        if parent.is_symlink() or getattr(parent, 'is_junction', lambda: False)():
            raise ValueError('Kildeevidens kan ikke skrives via lenke/junction.')
    root.mkdir(parents=True, exist_ok=True)
    target = root / 'original.xml'
    if target.exists():
        if target.is_symlink() or target.read_bytes() != data:
            raise ValueError('Eksisterende kildeevidens avviker.')
    else:
        with target.open('xb') as stream:
            stream.write(data)
    manifest = root / 'manifest.json'
    payload = {'source_path': str(path.resolve()), 'source_kind': kind,
               'sha256': sha, 'size': len(data), 'preserved_file': target.name,
               'applied_as_dias_metadata': False}
    if manifest.exists():
        if manifest.is_symlink() or json.loads(manifest.read_text(encoding='utf-8')) != payload:
            raise ValueError('Eksisterende evidensmanifest avviker.')
    else:
        with manifest.open('x', encoding='utf-8') as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
    return manifest


def import_optional_info(job, work: Path, choice: InfoChoice, *, read_mets=None,
                         persist_mets=None) -> str | None:
    """Called after job registration; metadata failures are warnings, not rollback."""
    if choice.path is None:
        return None
    try:
        kind = classify_info(choice.path)
        if kind == 'mets' and choice.kind == 'mets':
            if read_mets is None or persist_mets is None:
                from app.dias_info_v0113_a2 import read_original, persist_metadata
                read_mets, persist_mets = read_original, persist_metadata
            values = read_mets(choice.path)
            persist_mets(job, values, choice.path)
        else:
            preserve_received_info(work, choice.path, kind)
            return 'DIAS-metadata utsatt: ' + choice.caption
    except (OSError, ValueError, RuntimeError, ET.ParseError) as exc:
        return 'Jobben er opprettet; metadataimport må avklares senere: ' + str(exc)
    return None
