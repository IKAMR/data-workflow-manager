"""Unified read-only search over the existing A37, A52 and A53 projections.

A hit keeps its own unit, source and revision. Never join journal/XML rows to
objects by title, line number or a guessed ID. Document context uses the exact
stored relative reference and actual hierarchy; bytes are verified on opening.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import sqlite3

from app import portable_insight_v027_a52 as access
from app import insight_preparation_v027_a52 as prep
from app import document_index_v027_a53 as docs
from app.document_scope_v027_a29 import reference_key

OBJECTS = 'objects'
DOCUMENTS = 'documents'
SOURCES = (OBJECTS, *prep.ROOTS, DOCUMENTS)
LABELS = {OBJECTS: 'Arkivobjekter', **prep.LABELS, DOCUMENTS: 'Dokumentinnhold'}
UNITS = {OBJECTS: 'objekter', **dict.fromkeys(prep.ROOTS, 'XML-felt'), DOCUMENTS: 'filer'}


@dataclass(frozen=True)
class SearchBasis:
    context: access.AccessContext
    metadata: prep.MetadataIndex | None
    plan: docs.Plan | None
    coverage: dict
    metadata_choices: tuple = ()


def _coverage(state, label, **more):
    return {'state': state, 'label': label, **more}


def load_basis(ctx, *, live=False, metadata_relative='', limits=None, cancelled=None, progress=None, documents=False):
    """Do not build an index. In ordinary mode select only current XML bytes.

    Preserved mode has no writable document plan. Ambiguous historic metadata
    revisions require explicit selection; do not pick a newest file by mtime.
    """
    ctx.checked()
    coverage = {OBJECTS: _coverage('available', 'Direkte indekserte objektfelt', count=ctx.row_count)}
    choices = (); index = None; plan = None
    error = ''
    try:
        if progress: progress('Finn og verifiser rot-XML-indeks…')
        choices = prep.metadata_choices(ctx, cancelled)
        if live and ctx.source is not None:
            source_rows = prep._source_files(ctx, cancelled)
            expected = prep._source_identity(source_rows)
            choices = tuple(r for r in choices if prep._source_identity(r['sources']) == expected)
        if metadata_relative:
            if not any(r['relative'] == metadata_relative for r in choices):
                raise access.AccessError('Valgt rot-XML-revisjon passer ikke denne innsynsøkten')
        elif len(choices) == 1:
            metadata_relative = choices[0]['relative']
        if metadata_relative:
            index = prep.open_metadata(ctx, metadata_relative, cancelled)
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
        access._check(cancelled); error = str(exc)
    for key in prep.ROOTS:
        if index is not None:
            row = next(r for r in index.sources if r['key'] == key)
            coverage[key] = (_coverage('available', 'Lagret XML-revisjon', count=row['rows']) if row['state'] == 'observed'
                             else _coverage('absent', 'XML-fil manglet ved klargjøring'))
        else:
            coverage[key] = _coverage('unavailable' if error else 'choose' if len(choices) > 1 else 'missing',
                error or ('Velg rot-XML-revisjon' if len(choices) > 1 else 'Ingen passende rot-XML-indeks'))
    if not live:
        coverage[DOCUMENTS] = _coverage('unavailable', 'Dokumentfulltekst er bare tilgjengelig i ordinær Work')
    elif ctx.source is None:
        coverage[DOCUMENTS] = _coverage('unavailable', 'Registrert Source må være tilkoblet')
    elif not documents:
        coverage[DOCUMENTS] = _coverage('deferred', 'Ikke undersøkt – kontrolleres ved fulltekstsøk')
    else:
        try:
            if progress: progress('Kontroller dokumentinventar og lagret indeks…')
            plan = docs.make_plan(ctx, limits=limits, cancelled=cancelled, progress=progress)
            s = docs.status(plan, cancelled=cancelled, deep=True, progress=progress)
            indexed = s.get('indexed')
            if s['state'] == 'recovery':
                coverage[DOCUMENTS] = _coverage('unavailable', 'Indeks må gjenopprettes via Fortsett', status=s)
            elif s['state'] == 'not_started':
                coverage[DOCUMENTS] = _coverage('missing', 'Dokumentindeks mangler – klargjør indeksen', status=s)
            elif not indexed:
                coverage[DOCUMENTS] = _coverage('available' if s['state']=='finished' else 'partial', 'Ingen lagret søkbar dokumenttekst', status=s)
            else:
                state = 'available' if s['state'] == 'finished' else 'partial'
                coverage[DOCUMENTS] = _coverage(state, f"{indexed} av {s['total']} oppføringer med søkbar tekst", status=s)
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
            access._check(cancelled)
            coverage[DOCUMENTS] = _coverage('unavailable', str(exc))
    ctx.checked()
    return SearchBasis(ctx, index, plan, coverage, choices)


def _object_context(obj):
    """Observed field values, not reconstructed normative case numbers."""
    chain = (*obj['ancestors'], obj)
    def last(kind):
        return next((x for x in reversed(chain) if x['kind'] == kind), {})
    part, case, reg, desc = (last(k) for k in ('arkivdel', 'mappe', 'registrering', 'dokumentbeskrivelse'))
    c, r = case.get('fields', {}), reg.get('fields', {})
    # Display mappeID and the observed components explicitly. No assumption
    # that all archives use a particular string format for case numbering.
    case_id = c.get('mappeID', '')
    if not case_id and c.get('saksaar') and c.get('sakssekvensnummer'):
        case_id = c['saksaar'] + ' / ' + c['sakssekvensnummer']
    reg_id = r.get('registreringsID', '')
    if not reg_id and r.get('journalaar') and r.get('journalsekvensnummer'):
        reg_id = r['journalaar'] + ' / ' + r['journalsekvensnummer']
    if r.get('journalpostnummer'):
        reg_id = (reg_id + ' · ' if reg_id else '') + 'Journalpost ' + r['journalpostnummer']
    return {'object_id': obj['id'], 'kind': obj['kind'], 'part': part.get('title', '') or part.get('native_id', ''),
            'part_id': part.get('id', 0), 'case': case_id, 'journal': reg_id,
            'title': desc.get('title', '') or obj.get('title', ''),
            'line': obj['line'], 'native_id': obj['native_id'],
            'relative': obj['fields'].get('referanseDokumentfil', '')}


def document_context(basis, row, cancelled=None):
    """Resolve exact references for display, without reading document bytes.

    Keep multiple possible objects separate. This is not an integrity check of
    the current document. Opening uses A53 linked_objects + A52 prepare_document.
    """
    ctx = basis.context
    if ctx.source_root is None:
        return ()
    key = reference_key(row['relative'])
    if not key:
        return ()
    with access._connection(ctx, cancelled) as conn:
        ids = [r[0] for r in conn.execute('SELECT object_id FROM document_refs WHERE ref_key=? ORDER BY object_id LIMIT 101', (key,))]
    if len(ids) > 100:
        return ()
    result = []
    for ident in ids:
        access._check(cancelled)
        obj = access.object_detail(ctx, ident, cancelled=cancelled)
        try:
            _, rel = access._document_path(ctx, obj)
        except (OSError, ValueError):
            continue
        if rel == row['relative'] or (os.name == 'nt' and rel.casefold() == row['relative'].casefold()):
            result.append(_object_context(obj))
    return tuple(result)


def _object_hit(basis, row, query, cancelled):
    obj = access.object_detail(basis.context, row['id'], cancelled=cancelled)
    context = _object_context(obj)
    values = [f'{key}: {value}' for key, value in obj['fields'].items() if query.casefold() in value.casefold() or query.casefold() in key.casefold()]
    return {**context, 'source': OBJECTS, 'contexts': (context,), 'snippet': '\n'.join(values)[:4000] or obj['title'],
            'field': obj['kind'], 'status': obj['status']}


def _document_hit(basis, row, cancelled):
    contexts = document_context(basis, row, cancelled)
    # No fabricated single parent for a shared file. The complete list remains
    # available for inspection and explicit choice on opening.
    context = contexts[0] if len(contexts) == 1 else {}
    return {**context, 'source': DOCUMENTS, 'id': row['id'], 'contexts': contexts,
            'relative': row['relative'], 'title': context.get('title') or '',
            'snippet': row['snippet'], 'status': row['status'],
            'link_status': 'Entydig referanse' if len(contexts) == 1 else 'Flere referanser' if contexts else 'Ingen sikker kobling'}


def search_source(basis, source, query, *, exact=False, page=0, part=0, kind='', cancelled=None):
    if source not in SOURCES or type(page) is not int or page < 0 or type(exact) is not bool:
        raise ValueError('Ugyldig søkekilde eller side')
    if type(part) is not int or part<0 or kind not in ('',*access.KINDS):
        raise ValueError('Ugyldig arkivdel eller nivå')
    query = str(query).strip()
    if not query or len(query) > 240:
        raise ValueError('Skriv søketekst (maks 240 tegn)')
    cov = basis.coverage[source]
    if cov['state'] not in ('available', 'partial'):
        return {'source': source, 'unit': UNITS[source], 'total': None, 'pages': 0, 'page': 0, 'rows': [], 'coverage': cov}
    if ((part or kind) and source not in (OBJECTS,DOCUMENTS)) or (kind and source==DOCUMENTS):
        return {'source':source,'unit':UNITS[source],'total':None,'pages':0,'page':0,'rows':[],
                'coverage':_coverage('unavailable','Kilden har ingen sikker kobling for valgt arkivdel/nivå')}
    if source == OBJECTS:
        # A37 global exact-all is not supported. Exact-value search is done in
        # A52 scalar values, while objects retain the documented substring rule.
        if exact:
            return {'source': source, 'unit': UNITS[source], 'total': None, 'pages': 0, 'page': 0, 'rows': [],
                    'coverage': _coverage('unavailable', 'Eksakt verdi: bruk arkivstrukturens XML-felt')}
        result = access.search_page(basis.context, access.Search(text=query, page=page, size=50, part=part, kind=kind), cancelled=cancelled)
        rows = [_object_hit(basis, row, query, cancelled) for row in result['rows']]
    elif source == DOCUMENTS:
        if part:
            def predicate(row):
                hit=_document_hit(basis,row,cancelled)
                return hit if any(c['part_id']==part for c in hit['contexts']) else None
            result=docs.search_filtered(basis.plan,query,predicate,phrase=exact,page=page,cancelled=cancelled)
            rows=result['rows']
        else:
            result = docs.search(basis.plan, query, phrase=exact, page=page, cancelled=cancelled)
            rows = [_document_hit(basis, row, cancelled) for row in result['rows']]
        s = result['status']
        cov = _coverage('available' if s['state'] == 'finished' else 'partial',
                        f"{s['indexed']} av {s['total']} oppføringer med søkbar tekst", status=s)
        if part: cov={**cov,'label':cov['label']+' · kun dokumenter med eksakt referanse til valgt arkivdel'}
    else:
        result = prep.search_metadata(basis.metadata, text=query, file=source, exact=exact, page=page, cancelled=cancelled)
        rows = [{**r, 'source': source, 'contexts': (), 'snippet': r['value'], 'title': r['field'],
                 'status': 'XML-felt', 'link_status': 'Original XML-linje; ingen entydig objektkobling'} for r in result['rows']]
    return {**result, 'source': source, 'unit': UNITS[source], 'rows': rows, 'coverage': cov}


def search_all(basis, sources, query, *, exact=False, part=0, kind='', cancelled=None, progress=None):
    sources = tuple(sources)
    if not sources or len(set(sources)) != len(sources) or set(sources) - set(SOURCES):
        raise ValueError('Velg én eller flere søkekilder')
    results = {}
    for source in sources:
        access._check(cancelled)
        if progress: progress('Søker i ' + LABELS[source] + '…')
        try:
            results[source] = search_source(basis, source, query, exact=exact, part=part, kind=kind, cancelled=cancelled)
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
            access._check(cancelled)
            results[source] = {'source': source, 'unit': UNITS[source], 'total': None, 'pages': 0, 'page': 0,
                               'rows': [], 'coverage': _coverage('unavailable', str(exc))}
    return results
