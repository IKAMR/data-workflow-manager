"""Presentation-only helpers shared by PDF, Word and HTML."""
from hashlib import sha256
import json


def note_reference(group, status, comment, author):
    if not group:
        return ''
    return 'G-' + sha256(json.dumps([group, status, comment, author or ''],
                                     ensure_ascii=False).encode()).hexdigest()[:16]


def column_weights(headers):
    # Group-reference column must fit the stable G-reference on portrait
    # main pages; do not treat it as a numeric-only count column.
    if [h.casefold() for h in headers] == ['kilde / test','faglig status','kildeposter','merknad / registrert']:
        return [2.1,1.4,1.8,3.0]
    weights = []
    for header in headers:
        h = header.casefold()
        if h in ('antall', 'lagret antall', 'kildeposter', 'valgt', 'ikke valgt', 'sperret', 'år', 'puid', 'kildestatus'):
            weight = .75
        elif any(x in h for x in ('merknad', 'begrunnelse', 'melding', 'restavvik')):
            weight = 3.2
        elif any(x in h for x in ('dato', 'periode', 'status', 'tidspunkt', 'start', 'slutt')):
            weight = 1.1
        elif 'arkivdel' in h or 'filtype' in h or 'kontroll' in h or 'test' in h:
            weight = 1.65
        else:
            weight = 1.3
        weights.append(weight)
    return weights
