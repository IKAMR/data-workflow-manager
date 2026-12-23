"""Bounded report-text proposals, without execution or inferred decisions.

Only effective report inputs and existing, bound Work metadata are used.
Rules control text inclusion, never a technical result or depot decision.
"""
from copy import deepcopy
from datetime import datetime
import re

from app import report_text_resources_v032_a25 as texts
from app import report_delivery_relations_v032_a28 as relations

SOURCES = {
    'archive_creator': 'Rapportparameter: arkivskaper (kontrollert av bruker)',
    'archive_owner': 'Rapportparameter: arkiveier (kontrollert av bruker)',
    'depot': 'Rapportparameter: arkivdepot (kontrollert av bruker)',
    'reviewer': 'Rapportparameter: utførende (GUI: lokal brukerprofil)',
    'system_name': 'Rapportparameter: systemnavn',
    'system_vendor': 'Rapportparameter: systemleverandør',
    'system_version': 'Rapportparameter: systemversjon',
    'job_id': 'Lagret Work-identitet: job_id',
    'job_name': 'Lagret Work-identitet: job_name',
    'technical_status': 'Lagret teknisk status: dwm_technical.status (ikke vedtak)',
    'report_date': 'Rapportidentitet: generated_at (lokal dato)',
    'report_id': 'Rapportidentitet: id',
    **relations.FIELDS,
}
MAX_TEXT = 10000


def plain(value, limit=MAX_TEXT):
    if (not isinstance(value, str) or len(value)>limit or
            any(ord(c)<32 and c not in '\n\t\r' for c in value)):
        raise ValueError('Ugyldig eller for lang tekstverdi.')
    return value.replace('\r\n','\n').replace('\r','\n').strip()


def report_time(value):
    if not isinstance(value,str) or len(value)>64:
        raise ValueError('Ugyldig rapportdato.')
    try: dt=datetime.fromisoformat(value)
    except ValueError as exc: raise ValueError('Ugyldig rapportdato.') from exc
    if dt.utcoffset() is None or dt.isoformat()!=value:
        raise ValueError('Rapportdato må ha eksplisitt tidssone.')
    return dt


def context(snapshot,index, *, actors, system_name,system_vendor,system_version,
            target_name, generated_at, catalog_revision, delivery_metadata_sha256, delivery_relations=None):
    job=snapshot.get('work_identity') or {}
    values=dict(actors, system_name=system_name,system_vendor=system_vendor,
                system_version=system_version, job_id=job.get('job_id'),
                job_name=job.get('job_name'),
                technical_status=(snapshot.get('dwm_technical') or {}).get('status'),
                report_date=report_time(generated_at).date().isoformat(),report_id=target_name)
    if delivery_relations is not None:delivery_relations=relations.validate_record(delivery_relations,index)
    values.update(relations.field_values(delivery_relations))
    # Only exact strings from the listed source; no fallbacks, guesses or zero.
    fields={k: {'value':plain(values[k],500) or None if isinstance(values.get(k),str) else None,
                'source':SOURCES[k]} for k in texts.FIELDS}
    binding={
        'job_uid':index['job_uid'],'depot_sha256':index['depot_sha256'],
        'catalog_revision':catalog_revision,'delivery_metadata_sha256':delivery_metadata_sha256,
        'report_id':target_name,'generated_at':generated_at}
    if delivery_relations is not None:binding['delivery_relations_sha256']=relations.digest(delivery_relations)
    return {'fields':fields,'binding':binding}


def rule_result(rule, fields):
    if rule is None:return 'match'
    value=fields[rule['field']]['value']
    op=rule['operator']
    if op=='present':return 'match' if value is not None else 'no_match'
    if op=='missing':return 'match' if value is None else 'no_match'
    if value is None:return 'unknown'
    matches=value==rule['value']
    if op=='not_equals':matches=not matches
    return 'match' if matches else 'no_match'


def proposals(rows, ctx):
    result=[]
    for row in texts.validate_selection(rows):
        if not texts.needs_resolution(row):continue
        data=row['data'];rule=data.get('rule')
        used=set(data['fields'])
        if rule:used.add(rule['field'])
        fields={k:deepcopy(ctx['fields'][k]) for k in texts.FIELDS if k in used}
        outcome=rule_result(rule,fields)
        missing=[k for k in data['fields'] if fields[k]['value'] is None]
        suggested=None
        if outcome=='match' and not missing:
            # Single substitution pass. A value cannot introduce another expansion.
            suggested=plain(re.sub(r'\{\{([a-z_]+)\}\}',lambda m:fields[m[1]]['value'],data['body']))
        proposal={'resource':row,'sha256':texts.digest(row),'fields':fields,
                  'binding':deepcopy(ctx['binding']),'rule_result':outcome,
                  'missing_fields':missing,'suggested_text':suggested}
        result.append(proposal)
    return result


def decision(proposal, action, body=''):
    if action not in ('include','omit'):raise ValueError('Ugyldig tekstvalg.')
    body=plain(body)
    if action=='include':
        if proposal['suggested_text'] is None or not body:
            raise ValueError('Uavklart eller tomt tekstforslag kan ikke tas med.')
    elif body:raise ValueError('Utelatt tekst skal ikke ha rapporttekst.')
    value={'proposal_sha256':texts.digest(proposal),'action':action,'text':body}
    return dict(value,decision_sha256=texts.digest(value))


def resolve(rows, ctx, decisions):
    selected=texts.validate_selection(rows)
    static=texts.freeze([r for r in selected if not texts.needs_resolution(r)])
    expected=proposals(selected,ctx)
    if not isinstance(decisions,(list,tuple)) or len(decisions)!=len(expected):
        raise ValueError('Tekstressurs med dynamiske felt eller regel krever bekreftet tekstforslag.')
    resolved=[]
    for p,d in zip(expected,decisions):
        if not isinstance(d,dict) or set(d)!={'proposal_sha256','action','text','decision_sha256'}:
            raise ValueError('Ugyldig bekreftelse av tekstforslag.')
        if d!=decision(p,d['action'],d['text']):
            raise ValueError('Tekstforslag eller rapportgrunnlag er endret. Bekreft på nytt.')
        if d['action']=='omit':
            # Omission must not disclose the actual text, template or source values.
            resource=p['resource']['data']
            omitted={'resource_id':resource['resource_id'],'revision':resource['revision'],
                'resource_sha256':p['sha256'],'proposal_sha256':d['proposal_sha256'],
                'binding':p['binding'],'rule_result':p['rule_result'],
                'missing_fields':p['missing_fields'],'action':'omit'}
            resolved.append({'omitted':omitted,'sha256':texts.digest(omitted)})
        else:resolved.append({'proposal':p,'decision':deepcopy(d)})
    return static,resolved


def verify_resolved(resolved, static, manifest):
    """Recompute included proposals; omitted rows retain only non-text metadata."""
    try:
        _verify_resolved(resolved,static,manifest)
    except (KeyError,TypeError,AttributeError,IndexError) as exc:
        raise ValueError('Ugyldig tekstforslagsmanifest.') from exc


def _verify_resolved(resolved,static,manifest):
    if not isinstance(resolved,list):raise ValueError('Ugyldig tekstforslagsmanifest.')
    if len(resolved)+len(static)>texts.MAX_SELECTED:raise ValueError('For mange tekstressurser.')
    rows=[item['resource'] for item in static]
    ids={r['data']['resource_id'] for r in rows}
    identity=manifest['report_identity']
    expected_binding={'job_uid':manifest['work_job_uid'],
        'depot_sha256':manifest['depot_report_sha256'],
        'catalog_revision':manifest['professional_supplement']['catalog_revision_sha256'],
        'delivery_metadata_sha256':manifest.get('report_delivery_metadata_sha256',''),
        'report_id':identity['id'],'generated_at':identity['generated_at']}
    delivery=manifest.get('report_delivery_relations')
    if delivery is not None:
        relations.verify_manifest(manifest)
        expected_binding['delivery_relations_sha256']=relations.digest(delivery)
    for item in resolved:
        if not isinstance(item,dict):raise ValueError('Ugyldig tekstforslagsmanifest.')
        if set(item)=={'omitted','sha256'}:
            o=item['omitted']
            if (set(o)!={'resource_id','revision','resource_sha256','proposal_sha256','binding',
                        'rule_result','missing_fields','action'} or
                    o['action']!='omit' or o['binding']!=expected_binding or
                    o['rule_result'] not in ('match','no_match','unknown') or
                    not re.fullmatch(r'[0-9a-f]{32}',o['resource_id']) or
                    type(o['revision']) is not int or not 1<=o['revision']<=999999 or
                    not all(re.fullmatch(r'[0-9a-f]{64}',o[k]) for k in ('resource_sha256','proposal_sha256')) or
                    not isinstance(o['missing_fields'],list) or
                    any(k not in texts.FIELDS for k in o['missing_fields']) or
                    item['sha256']!=texts.digest(o)):
                raise ValueError('Ugyldig utelatt tekstforslag.')
            rid=o['resource_id']
        else:
            if set(item)!={'proposal','decision'}:raise ValueError('Ugyldig tekstforslagsmanifest.')
            p=item['proposal']; row=p['resource']; rows.append(row)
            rid=row['data']['resource_id']
            if not texts.needs_resolution(row):raise ValueError('Ugyldig dynamisk ressurs.')
            b=p['binding']; fields=p['fields']
            if b!=expected_binding:raise ValueError('Tekstforslagets rapportbinding samsvarer ikke.')
            for k,f in fields.items():
                if k not in SOURCES or set(f)!={'value','source'} or f['source']!=SOURCES[k]:
                    raise ValueError('Ugyldig feltkilde.')
                if f['value'] is not None and (not f['value'] or plain(f['value'],500)!=f['value']):
                    raise ValueError('Ugyldig feltverdi.')
                if k in relations.FIELDS and f['value']!=relations.field_values(delivery)[k]:
                    raise ValueError('Tekstforslagets leveransekontekst samsvarer ikke.')
                if k in manifest['report_actors'] and f['value']!=(plain(manifest['report_actors'][k],500) or None):
                    raise ValueError('Tekstforslagets aktør samsvarer ikke.')
                if k=='report_id' and f['value']!=identity['id']:
                    raise ValueError('Tekstforslagets rapport-ID samsvarer ikke.')
                if k=='report_date' and f['value']!=report_time(identity['generated_at']).date().isoformat():
                    raise ValueError('Tekstforslagets rapportdato samsvarer ikke.')
            expected=proposals([row],{'fields':fields,'binding':b})[0]
            if p!=expected or item['decision']!=decision(p,'include',item['decision']['text']):
                raise ValueError('Frosset tekstforslag eller bekreftelse samsvarer ikke.')
        if rid in ids:raise ValueError('Velg kun én revisjon per tekstressurs.')
        ids.add(rid)
    texts.validate_selection(rows)
