"""Read-only, scoped presentation of already available measurements."""
from dataclasses import replace
import re

from app.review_overview_v031_a13 import overview_rows
from app.validation_workspace_v030_a1 import text

def number(row):
    if row.category == 'missing':
        return None
    if type(row.raw_preview) is int:
        return row.raw_preview if row.raw_preview >= 0 else None
    value = row.value.replace(' ', '').replace('\u00a0', '')
    return int(value) if re.fullmatch(r'[0-9]+', value) else None

def percent(n, total):
    return f'{100*n/total:.1f}'.replace('.', ',')+' %' if total and 0 <= n <= total else ''

def display_value(row):
    raw = row.raw_preview
    if type(raw) is int:
        return text(raw) if row.category != 'missing' else row.value
    if isinstance(raw, dict) and set(raw) == {'first','last'}:
        return text(raw['first'])+' – '+text(raw['last'])
    if isinstance(raw, dict) and 0 < len(raw) <= 4 and all(type(v) is int for v in raw.values()) and 'forhåndsvisning' not in row.detail:
        return ' · '.join(f'{k}: {text(v)}' for k,v in raw.items())
    return row.value

def cells(row):
    return row.group, row.label, display_value(row), row.status

def _unique_count(rows, predicate):
    candidates = [r for r in rows if predicate(r) and r.sha and number(r) is not None]
    values = {number(r) for r in candidates}
    return candidates[0] if len(values) == 1 else None

def _ratio(row, denominator):
    n = number(row)
    if n is None or denominator is None or not row.sha:
        return row
    total = number(denominator)
    share = percent(n,total)
    if not share:
        return row
    # No new finding or evidence file; both original references remain visible.
    return replace(row, value=f'{text(n)} ({share})', raw_preview=None,
        detail=row.detail+f'\nAndel av {denominator.label}: {text(total)}. Beskrivende, ikke avvik.\n'
        f'Nevner: {denominator.source} · SHA-256: {denominator.sha}')

def summary_rows(rows, level):
    all_rows = list(rows)
    selected = overview_rows(all_rows, level)
    head = _unique_count(selected, lambda r:r.group=='Hovedtall' and r.target==level)
    seen=set()
    result=[]
    for row in selected:
        # Keep all originals in Måleverdier; collapse only explicit duplicates
        # of the same value, not independent observations with differing counts.
        if level==7 and (row.group.startswith('Journalposter') and row.label in
            ('Journalstatus – fordeling','Antall journalposter','Journalposttyper – fordeling')):
            continue
        if head and row.group!='Hovedtall' and row.label in {
            1:('Antall arkiv',),2:('Antall arkivdeler',),3:('Antall klassifikasjonssystemer',),
            4:('Antall klasser',),5:('Antall mapper',),6:('Antall registreringer',),
            7:('Antall dokumentbeskrivelser',),8:('Antall dokumentobjekter',)}.get(level,()) and number(row)==number(head):
            continue
        signature=(row.label,row.value,row.source,row.sha)
        if row.group!='Hovedtall' and row.sha and signature in seen:
            continue
        seen.add(signature)
        if ((level==4 and row.label=='Tomme klasser') or
            (level==5 and row.label in ('Uten undermapper eller registreringer','Mapper uten undermapper eller registreringer')) or
            (level==6 and row.label=='Registreringer uten dokumentbeskrivelse') or
            (level==7 and row.label in ('Dokumentbeskrivelser uten dokumentobjekt','Dokumentbeskrivelser tilknyttet som hoveddokument','Dokumentbeskrivelser ikke tilknyttet som hoveddokument'))):
            row=_ratio(row,head)
        if level==9 and row.group=='Siegfried – PUID-fordeling' and head and row.sha==head.sha and row.source==head.source:
            row=_ratio(row,head)
        if level==8 and row.label=='Variantformat – fordeling' and isinstance(row.raw_preview,dict) and head and row.sha:
            counts=row.raw_preview;total=number(head)
            if all(type(n) is int and n>=0 for n in counts.values()) and sum(counts.values())==total and total:
                row=replace(row,value=' · '.join(f'{k}: {text(n)} ({percent(n,total)})' for k,n in counts.items()),raw_preview=None,
                            detail=row.detail+'\nAndel av rapporterte dokumentobjekter; deklarert metadata, ikke identifisert filformat.')
        if row.label=='Gjentatte dokumentobjektreferanser':
            row=replace(row,detail=row.detail+'\nEkstra referanser utover første per unik brukbar filreferanse (sum av forekomster minus én per fil).')
        if row.label=='Gjentatt bruk av samme filreferanse':
            row=replace(row,detail=row.detail+'\nDokumentobjekter i delte, matchende referansegrupper, inkludert første forekomst. Ikke samme mål som ekstra referanser.')
        if level==3 and row.category=='missing':
            row=replace(row,detail=row.detail+'\nSeparat måleverdi, ikke erstattet med hovedtallet. Utforsk objekter viser klassifikasjonssystemer når objektindeksen er tilgjengelig.')
        if level==6 and row.label=='Tom journalstatus' and number(row):
            status_rows=[r for r in all_rows if r.label=='Journalstatus – fordeling' and isinstance(r.raw_preview,dict)]
            if any(any(k.strip() and type(n) is int and n>0 for k,n in r.raw_preview.items() if isinstance(k,str)) for r in status_rows):
                row=replace(row,status='Lagret verdi – må avstemmes',category='review',
                            detail=row.detail+'\nSamtidig finnes journalstatusfordeling med tekstverdier. Kontroller definisjon og original evidens før faglig konklusjon; lagret verdi er uendret.')
        result.append(row)
    # Put the most common identified formats first, leave source order elsewhere.
    puids=[r for r in result if r.group.startswith('Siegfried – PUID-fordeling')]
    def count(r):
        return int(r.value.split(' (')[0].replace(' ','')) if r.value.split(' (')[0].replace(' ','').isdigit() else -1
    return [r for r in result if not r.group.startswith('Siegfried – PUID-fordeling')]+sorted(puids,key=count,reverse=True)
