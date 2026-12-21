"""Project current structure assessments into the existing A32 catalogue.

No separate register, implicit recipient choice, or Source access.
Historical text remains in the existing ledger/editor, not auto-exported.
"""
import hashlib
import json
import re
from collections import Counter

from app.structure_assessment_v031_a19 import MODEL, VIEW, STATES, TYPES, OPEN, NO_REMARK, NO_REMARK_TEXT
from app.structure_review_v031_a8 import STATES as LEGACY_STATES
from app.validation_workspace_v030_a1 import LEVELS

OBJECT_MODEL = 'dwm.structure-review.v1'
FAMILIES = {'level': 'Struktur – nivå', 'measurement': 'Struktur – målerad',
            'object': 'Struktur – objekt/egenskap'}


def _scope(part, model):
    if part == '':
        return 'extract'
    if isinstance(part, str) and part:
        matches = [p for p in model.get('archive_parts', [])
                   if (p.get('archive_part') or {}).get('system_id') == part]
        if len(matches) == 1:
            return 'part:' + part
    raise ValueError('Arkivdel mangler entydig rapportidentitet')


def _name(scope):
    return 'Hele uttrekket' if scope == 'extract' else (
        'Arkivdel ' + scope[5:] if scope.startswith('part:') else 'Uten verifisert arkivdel')


def _verify(record, model, index, sources):
    a, t = record['assessment'], record['target']
    state = a.get('status')
    version = (model.get('delivery_validation') or {}).get('version')
    if not a.get('version') or (version and a['version'] != version):
        raise ValueError('Vurderingen gjelder en annen Noark-versjon')
    if a['model'] == MODEL:
        kind = a['kind']
        if (kind not in ('level', 'measurement') or t.get('view_id') != VIEW
                or t.get('target_type') != 'noark5_' + kind
                or a.get('report_sha256') != index['depot_sha256']
                or state not in STATES or TYPES[state] != record['annotation_type']):
            raise ValueError('Ugyldig strukturvurderingsidentitet')
        if state == NO_REMARK and (record.get('text') != NO_REMARK_TEXT or
                a.get('no_remark_basis') not in (('level',) if kind == 'level' else ('descriptive_count','descriptive_metric'))):
            raise ValueError('Ugyldig vurdering uten merknad')
        ident = a['identity']
        if kind == 'level':
            if (type(ident) is not int or not 0 <= ident < len(LEVELS)
                    or a['source'] != index['depot_report_relative']
                    or a['source_sha256'] != index['depot_sha256']):
                raise ValueError('Ugyldig nivågrunnlag')
            label = LEVELS[ident]
        else:
            if (not isinstance(ident, list) or len(ident) != 4
                    or not all(isinstance(v, str) for v in ident[:3])
                    or (ident[3] is not None and (type(ident[3]) is not int
                        or not 0 <= ident[3] < len(LEVELS)))):
                raise ValueError('Ugyldig måleradidentitet')
            label = ident[0] + ' · ' + ident[1]
        fields = {k:a[k] for k in ('part','kind','identity','version','source','source_sha256')}
        key = hashlib.sha256(json.dumps(fields, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        if key != t.get('target_id'):
            raise ValueError('Vurderingsmål samsvarer ikke med lagret identitet')
        scope = _scope(a['part'], model)
        if (not isinstance(a.get('source_sha256'),str)
                or not re.fullmatch(r'[a-f0-9]{64}',a['source_sha256'])
                or sources.fingerprint(a['source'], required=False) != a['source_sha256']):
            raise ValueError('Lagret målekilde er endret eller mangler')
        return kind, scope, state, STATES[state], label, {
            **fields, 'observed_value':a.get('observed_value'),
            'observed_status':a.get('observed_status'), 'binding':'verified_work_sha256'}
    # Legacy A8 object target is an ordinal within exact XML SHA, not system-ID.
    if (t.get('view_id') != 'analysis' or t.get('target_type') not in
            ('noark5_object','noark5_object_property')):
        raise ValueError('Ugyldig objektmål')
    digest = a.get('source_sha256')
    dv = model.get('delivery_validation') or {}
    if (not isinstance(digest,str) or not re.fullmatch(r'[a-f0-9]{64}',digest)
            or dv.get('complete') is not True or dv.get('source_sha256') != digest):
        raise ValueError('Objektets historiske XML-hash samsvarer ikke med rapporten')
    prefix, _, tail = t['target_id'].partition(':')
    ident, end = json.JSONDecoder().raw_decode(tail)
    prop = a.get('property','')
    if (prefix not in ('analysis-a5','analysis-a37') or not isinstance(ident,list)
            or len(ident)!=3 or ident[0]!=digest or type(ident[1]) is not int
            or ident[1]<=0 or not isinstance(ident[2],str)
            or tail[end:] != (':property:'+json.dumps(prop,ensure_ascii=False) if prop else '')
            or t['target_type'] != ('noark5_object_property' if prop else 'noark5_object')):
        raise ValueError('Ugyldig objekt-/egenskapsidentitet')
    if state == NO_REMARK:
        raise ValueError('Vurdering uten merknad gjelder ikke objekt/egenskap')
    if state in STATES:
        if TYPES[state] != record['annotation_type']:
            raise ValueError('Ugyldig objektstatus')
        human = STATES[state]
    elif state in LEGACY_STATES and state == record['annotation_type']:
        human = LEGACY_STATES[state]
        if state in ('question','deviation','follow_up'):
            state = 'requires_clarification' if state=='question' else 'follow_up'
    else:
        raise ValueError('Ukjent objektvurdering')
    # Older entries did not persist scope. Never infer it from a label.
    scope = 'unassigned'
    if 'part' in a and a['part'] is not None:
        scope = _scope(a['part'],model)
    return 'object',scope,state,human,t.get('target_label') or t['target_id'], {
        'version':a['version'],'source':'arkivstruktur.xml (historisk rapportbinding)',
        'source_sha256':digest,'property':prop,'identity':ident,
        'binding':'historical_report_xml_sha256'}


def project(rows, records, model, index, sources):
    """Latest ledger event per exact target, not latest *valid* event."""
    groups = {}
    ids = set()
    for r in records:
        if not isinstance(r,dict):
            continue
        a,t = r.get('assessment'),r.get('target')
        if not isinstance(a,dict) or a.get('model') not in (MODEL,OBJECT_MODEL):
            continue
        if not isinstance(t,dict) or not isinstance(t.get('target_id'),str) or not t['target_id']:
            raise ValueError('Strukturvurdering mangler målidentitet')
        ident = r['annotation_id']
        if ident in ids:
            raise ValueError('Duplisert strukturvurdering')
        ids.add(ident)
        groups.setdefault((a['model'],t['target_id']),[]).append(r)
    if not groups:
        return rows
    latest = {'annotation:'+rs[-1]['annotation_id']:rs for rs in groups.values()}
    old_ids = {'annotation:'+i for i in ids}
    result=[]
    for row in rows:
        rid=row['id']
        if rid not in old_ids:
            result.append(row)
            continue
        events=latest.get(rid)
        if not events:continue
        entry=events[-1]
        if entry.get('status')=='closed':continue
        try:
            kind,scope,state,human,label,detail=_verify(entry,model,index,sources)
            note = ('Lagret strukturvurdering; ikke KS-funn eller depotvedtak. '
                    'Tidligere revisjoner beholdes i vurderingshistorikken, ikke automatisk eksportert.')
            detail.update(kind=kind,history_count=len(events)-1,latest_for_target=True)
            if kind=='object':
                note += ' Historisk kildeattest fra rapporten; ingen ny lesing av Source.'
            row={**row,'family':FAMILIES[kind],'target':label,'scope':_name(scope),
                 'scope_id':scope,'status':human,'status_code':state,'blocked':'',
                 'evidence':{**row['evidence'],'structure_assessment':detail,'note':note}}
        except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
            if isinstance(exc,InterruptedError):raise
            row={**row,'family':'Struktur – sperret','scope':'Ikke verifisert omfang',
                 'scope_id':'unassigned','status':'Grunnlag ikke verifisert','status_code':'',
                 'blocked':str(exc) or 'Ugyldig vurderingsgrunnlag',
                 'evidence':{**row['evidence'],'structure_assessment':{'latest_for_target':True},
                             'note':'Historisk merknad; kan ikke inngå i rapportutvalg.'}}
        result.append(row)
    missing={k for k,v in latest.items() if v[-1].get('status')!='closed'}-{r['id'] for r in result}
    if missing:raise ValueError('Strukturvurdering mangler i rapportkatalog')
    return result


def summarize(records):
    counts=Counter()
    for row in records:
        detail=(row.get('evidence') or {}).get('structure_assessment')
        if not detail:continue
        if row.get('blocked'):
            counts['blocked']+=1
        else:
            counts[detail['kind']]+=1
            counts['open' if row['status_code'] in OPEN else 'done']+=1
    return {k:counts[k] for k in ('level','measurement','object','open','done','blocked')}
