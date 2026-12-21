"""Source-preserving status themes for the guided professional review.

A match is an aggregate agreement within the same verified KS revision,
not proof of identical XML objects. Only the three explicitly mapped
status tests are coordinated. No normative rules are added or changed.
"""
from functools import lru_cache
from pathlib import Path
import json
import re

DWM = 'DWM avleveringskontroll'
ARK = 'Arkade 5'
STATUS = {
    'M052': ('N5.15', 'Saksmappestatus', 'saksmapper'),
    'M053': ('N5.22', 'Journalstatus', 'journalposter'),
    'M054': ('N5.25', 'Dokumentstatus', 'dokumentbeskrivelser'),
}
BY_TEST = {v[0]: (k, *v[1:]) for k, v in STATUS.items()}
RULE_PATH = Path(__file__).resolve().parents[1] / 'config/noark5/standards/delivery_value_conditions_v023_a10.json'


@lru_cache(maxsize=4)
def rules(version):
    versions = json.loads(RULE_PATH.read_text(encoding='utf-8'))['versions']
    return {r['metadata_id']: r for r in versions.get(version, {}).get('rules', [])}


def arkade_status(row):
    fields = BY_TEST.get(row.get('test_id'))
    if row.get('source') != ARK or row.get('severity') != 'ERROR' or not fields:
        return None
    mid, label, _ = fields
    m = re.fullmatch(re.escape(label) + r':\s*(.+?)\s*-\s*Antall:\s*([0-9]{1,12})\s*', row.get('message') or '')
    if m and int(m[2]) > 0:
        return mid, m[1], int(m[2])
    return None


def connections(conn, metadata, known, version, part=""):
    """Coordinate a common professional theme, not object identity.

    The complete, verified index binds the actual source posts to the same
    Work/report revision, including legacy inline Arkade evidence. Require
    exact mapped status, one aggregate and equal reported count. Do not use
    object scope, file name or source line references as a prerequisite for
    a common whole-extraction *assessment*: preserve them for inspection.
    No archive-part inference, deduplication of evidence or automatic review.
    """
    from app.validation_presentation_v030_a2 import finding_group, scope_binding
    if not metadata or not metadata.get('complete') or not metadata.get('index_sha256'):
        return {}
    candidates = {}
    for key, raw in conn.execute("SELECT finding_key,payload FROM findings WHERE source=? AND test_id IN ('N5.15','N5.22','N5.25') AND severity='ERROR'", (ARK,)):
        row = json.loads(raw)
        parsed = arkade_status(row)
        if not parsed:continue
        if len(candidates)>1000:return {}
        mid,value,count=parsed
        k=(mid,value)
        eligible=(mid in rules(version) and value not in rules(version)[mid]['delivery_values'])
        if k in candidates:candidates[k]=None
        else:candidates[k]=(key,row,count,eligible)
    candidates={k:v for k,v in candidates.items() if v is not None and v[3]}
    if not candidates:return {}
    stats={}
    for (raw,) in conn.execute("SELECT payload FROM findings WHERE source=? AND test_id IN ('DWM-AVLEVERING-M052','DWM-AVLEVERING-M053','DWM-AVLEVERING-M054') AND severity='ERROR'", (DWM,)):
        row=json.loads(raw)
        k=(row.get('metadata_id'),row.get('value'))
        if k not in candidates:continue
        ark = candidates[k][1]
        ark_lines = ark.get('lines') or []
        # Exact single-file, unique line matching is additional evidence,
        # not a replacement for explicit source scope or object identity.
        s=stats.get(k)
        if s is None:
            exact = (ark.get('file') == 'arkivstruktur.xml' and len(ark_lines)==candidates[k][2]
                     and all(type(n) is int and n>0 for n in ark_lines)
                     and len(set(ark_lines))==len(ark_lines))
            s=stats[k]={'count':0,'group':finding_group(row),'valid':True,'parts':set(),
                        'expected_lines':set(ark_lines) if exact else set(),'seen_lines':set(),'line_match':exact}
        if s['line_match']:
            lines=row.get('lines') or []
            if (row.get('file')!=ark.get('file') or len(lines)!=1 or
                    type(lines[0]) is not int or lines[0] not in s['expected_lines'] or lines[0] in s['seen_lines']):
                s['line_match']=False
            else:
                s['seen_lines'].add(lines[0])
        s['parts'].add(scope_binding(row,known))
        s['count']+=1
        # Canonical rule identity, exact value and recorded source outcome.
        # The index has already been revision/hash-verified by page().
        if (finding_group(row)!=s['group'] or row.get('test_id')!='DWM-AVLEVERING-'+k[0]
                or row.get('delivery_value') is not False
                or row.get('noark_version') not in (None,'',version)):
            s['valid']=False
    linked={}
    for k,(key,row,count,_) in candidates.items():
        s=stats.get(k)
        if not s or not s['valid'] or s['count']!=count:continue
        # A scoped common theme requires the entire matched population to
        # have one direct DWM part and the aggregate to explicitly name it.
        ark_part,ark_kind=scope_binding(row,known)
        scoped=bool(ark_part and ark_kind in ('direct','arkade_context')
                    and s['parts']=={(ark_part,'direct')})
        if part and (not scoped or ark_part!=part):continue
        linked[key]=dict(group=s['group'],count=count,test_id=row['test_id'],
            basis='Samme kontrolltema, statusverdi og antall i valgt KS-grunnlag. '+
                  ('Alle XML-linjereferanser samsvarer i samme fil. ' if s['line_match'] and s['seen_lines']==s['expected_lines'] else '')+
                  'Begge kilder vurderes samlet etter uttrykkelig bekreftelse. '
                  'Arkades sammendrag er ikke et ekstra objekt. ' +
                  ('Arkivdelen er dokumentert i begge kilder; objektidentitet er ikke utledet.' if scoped else
                   'Objektidentitet og arkivdelkobling er ikke utledet; se original kildeevidens.'))
    return linked


def describe(group, total, version, linked=None, message=''):
    source,test,mid,value,severity,raw=group
    if source==DWM and mid in (*STATUS,'M051'):
        objects=STATUS[mid][2] if mid in STATUS else 'arkivdeler'
        n=linked['count'] if linked else total
        rule=rules(version).get(mid)
        requirement=(f"Noark 5 v{version}, vedlegg 1, {mid}, s. {rule['page']}: tillatt ved avlevering: "
                     + ' / '.join(rule['delivery_values']) if rule else 'Kravgrunnlag for denne versjonen er ikke dokumentert her.')
        return dict(title=f'{n} {objects} har status «{value}» ved avlevering',
                    requirement=requirement,
                    sources='DWM + Arkade 5' if linked else 'DWM',
                    evidence=f'{n} DWM-forekomster + 1 Arkade-sammendrag' if linked else f'{total} kontrollfunn',
                    basis=linked['basis'] if linked else '')
    if source==ARK:
        parsed=arkade_status(dict(source=source,test_id=test,severity=severity,message=raw))
        if parsed:
            mid,value,n=parsed
            rule=rules(version).get(mid)
            requirement=(f"Noark 5 v{version}, vedlegg 1, {mid}, s. {rule['page']}: tillatt ved avlevering: "
                         + ' / '.join(rule['delivery_values']) if rule else 'Kravgrunnlag må avklares.')
            return dict(title=f'{n} {STATUS[mid][2]} med status «{value}» (rapportert av Arkade)',
                        requirement=requirement,sources='Arkade 5',evidence=f'{total} kontrollfunn',basis='')
    return dict(title=raw or message or ' | '.join(x for x in (mid,value,test) if x),
                requirement='Se kontrollgrunnlag og originalmelding i detaljene.',
                sources=source,evidence=f'{total} kontrollfunn',basis='')
