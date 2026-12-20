"""Read-only drilldown helpers. No new approval or execution rules."""
from __future__ import annotations

from contextlib import closing
from pathlib import PureWindowsPath
import os
import sqlite3

from app.noark_object_browser_v027_a5 import (
    ObjectIndexError, _source, _signature, object_details,
)


def document_file(snapshot, meta, object_id):
    """Return an XML reference and a safe current file, never a guessed match.

    The reference is from the indexed XML. The file's current presence/size
    is a filesystem observation, not a new checksum or PRONOM verification.
    """
    from app.document_scope_v027_a29 import document_root, linked, reference_key

    obj = object_details(snapshot, meta, object_id)
    ref = obj['fields'].get('referanseDokumentfil', '')
    result = {'reference': ref, 'path': None, 'size': None, 'status': ''}
    if obj['kind'] != 'dokumentobjekt' or obj.get('reference_count') != 1 or not reference_key(ref):
        result['status'] = 'Ingen entydig, brukbar dokumentfilreferanse i objektet.'
        return result
    if meta.get('source_binding') != 'work_sha256_verified':
        result['status'] = 'Viser XML-referansen. Historisk kildehash er ikke verifisert.'
        return result
    try:
        xml = _source(snapshot)
        if str(xml) != meta['source_path'] or list(_signature(xml)) != meta['source_signature']:
            raise ObjectIndexError('Source er endret siden indeksering.')
        folder = document_root(xml.parent)
        raw = ref.strip().replace('\\', '/')
        while raw.startswith('./'):
            raw = raw[2:]
        parts = raw.split('/')
        if parts[0].casefold() != folder.name.casefold():
            raise ObjectIndexError('Referansen peker til en annen dokumentmappe.')
        path = folder
        for part in parts[1:]:
            if os.name == 'nt' and (part.endswith(('.', ' ')) or PureWindowsPath(part).is_reserved()):
                raise ObjectIndexError('Utrygt Windows-filnavn i referansen.')
            path = path / part
            if linked(path):
                raise ObjectIndexError('Dokumentstien går gjennom en lenke eller junction.')
        path = path.resolve(strict=True)
        if not path.is_relative_to(folder.resolve(strict=True)) or not path.is_file():
            raise ObjectIndexError('Referansen er ikke en ordinær dokumentfil.')
        result.update(path=path, size=path.stat().st_size,
                      status='Filen finnes i registrert Source. Størrelse er lest nå; ny filhash er ikke beregnet.')
    except (OSError, ValueError, RuntimeError) as exc:
        result['status'] = 'Kun XML-referanse tilgjengelig: ' + str(exc)
    return result


def unlinked_files_page(snapshot, meta, page=0, page_size=100):
    """Read the already published a29 inventory, without another scan."""
    from app.noark5_document_workbench_v027_a6 import _checked_db
    if (type(page) is not int or page < 0 or type(page_size) is not int
            or not 1 <= page_size <= 250):
        raise ValueError('Ugyldig side.')
    if meta.get('xml_mapping', {}).get('state') != 'work_sha256_verified':
        raise ValueError('Arkivdelkoblingen er ikke kildeverifisert.')
    db = _checked_db(snapshot, meta)
    with closing(sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)) as conn:
        conn.execute('PRAGMA query_only=ON')
        total = conn.execute("SELECT count(*) FROM files WHERE part_id='' ").fetchone()[0]
        rows = conn.execute("SELECT rel,puid,size FROM files WHERE part_id='' "
                            'ORDER BY id LIMIT ? OFFSET ?', (page_size, page * page_size)).fetchall()
    return total, rows


def preferred_left_width(window_width: int) -> int:
    """Conservative width on large displays, logical Qt pixels."""
    return min(650, max(350, round(window_width * .32)))


def empty_object_message(report, meta, kind, archive_part='', *, whole, filtered):
    """Explain an empty result without substituting another level or scope."""
    if filtered:
        return 'Ingen objekter med valgt søk/filter. Fjern søket eller velg et annet objektnivå.'
    if not whole:
        return ('Ingen direkte underobjekter med valgt type. Velg Alle eller '
                'Neste objektnivå for søk i hele valgt omfang.')
    from app.validation_workspace_v030_a1 import CODES, COUNT_FIELDS, selected_part
    if kind not in CODES[:8]:
        return 'Ingen objekter i valgt omfang.'
    field, label, _ = COUNT_FIELDS[CODES.index(kind)]
    report = report or {}
    try:
        source = selected_part(report, archive_part) if archive_part else report.get('summary')
    except ValueError:
        source = None  # No borrowing totals from the whole extraction.
    expected = (source or {}).get(field)
    count = (meta.get('counts_by_kind') or {}).get(kind, 0)
    if type(expected) is int and expected > 0:
        return (f'{label}: ingen indekserte objekter i valgt omfang, men lagret rapport '
                f'oppgir {expected:,}. Hele objektindeksen har {count:,} av denne typen. '
                'Kontroller indeksgrunnlaget. Bygg objektindeksen på nytt ved behov; '
                'ingen ny teknisk kontroll. Ikke tolket som fravær av objekter.')
    return f'{label}: ingen indekserte objekter i valgt omfang. Ingen automatisk overgang til et annet nivå.'
