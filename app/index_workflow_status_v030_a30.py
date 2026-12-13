"""Read-only workflow-cursor presentation; not an index integrity attestation."""
from __future__ import annotations
from app.workflow_dependencies_v022_a7 import OPTIONAL_INDEX_IDS

CODES = dict(zip(OPTIONAL_INDEX_IDS, ('A270','A280')))


def index_states(target):
    if target is None:
        return {}
    ids = tuple(target.operations)
    cursor = target.cursor
    if type(cursor) is not int or not 0 <= cursor <= len(ids):
        return {}
    result = {}
    for op in OPTIONAL_INDEX_IDS:
        if op not in ids:
            result[op] = 'Ikke valgt'
            continue
        pos = ids.index(op)
        if pos < cursor:
            status = 'Fullført (kjøremarkør)'
        elif pos == cursor:
            status = {'Feil':'Feilet', 'Avbrutt':'Avbrutt', 'Kjører':'Pågår',
                      'Hoppet over':'Hoppet over', 'Venter ved kontrollpunkt':'Venter'}.get(target.status,'Ikke startet')
        else:
            status = 'Ikke startet'
        result[op] = status
    return result


def summary(target):
    if target is None:
        return ''
    states = index_states(target)
    if not states or not any(op in target.operations for op in OPTIONAL_INDEX_IDS):
        return ''
    total = sum(op not in CODES for op in target.operations)
    passed = sum(op not in CODES for op in target.operations[:target.cursor])
    parts = [f'Ordinære deljobber: {passed}/{total} passert (ikke faglig godkjenning).']
    parts.extend(f'{CODES[op]}: {state}.' for op,state in states.items() if op in target.operations)
    if any(state in ('Feilet','Avbrutt') for state in states.values()):
        parts.append('Fortsett jobb fra neste gjenstående deljobb; ikke nullstill. A270 bygger rot-XML på nytt hvis komplett indeks mangler.')
    return ' '.join(parts)
