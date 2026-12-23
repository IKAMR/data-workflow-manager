"""Explicit delivery context. References are operator-recorded, not inspected files."""
from copy import deepcopy
from datetime import date, datetime
from hashlib import sha256
from pathlib import Path
import json
import re
from uuid import uuid4
from html import escape

RELATIVE = 'metadata/report_delivery_relations.json'
MAX_BYTES = 256 * 1024
BASES = {'unknown':'Ikke dokumentert','production':'Produksjonsbase','hist':'HIST-base','other':'Annen base'}
KINDS = {'noark_production':'Noark 5 – produksjonsbase','noark_hist':'Noark 5 – HIST-base',
         'siard':'SIARD','database':'Database','other':'Annet uttrekk'}
RELATIONS = {'same_system':'Samme system, separat uttrekk','source':'Kilde for dette uttrekket',
             'derived':'Avledet fra dette uttrekket','supplement':'Supplerende representasjon','other':'Annen dokumentert relasjon'}
VERSIONS = {'production':'Produksjonsversjon','archive':'Arkivversjon','other':'Annen dokumentversjon'}
FIELDS = {'source_base':'Kildebase (registrert leveransekontekst)',
          'migration_method':'Migrerings-/uttrekksmetode (registrert leveransekontekst)',
          'migration_actor':'Migreringsaktør (registrert leveransekontekst)',
          'migration_date':'Migreringsdato (registrert leveransekontekst)',
          'related_production_id':'Entydig relatert Noark-produksjonsuttrekk (registrert)',
          'related_hist_id':'Entydig relatert Noark-HIST-uttrekk (registrert)',
          'related_siard_id':'Entydig relatert SIARD-uttrekk (registrert)',
          'document_version_roles':'Registrerte dokumentversjonsroller (ikke opptelling)'}


def blank():
    return {'base':'unknown','base_reference':'','migration':{'method':'','actor':'','date':'','reference':''},
            'related':[],'versions':[]}


def _text(value, limit=500, required=False):
    if not isinstance(value,str) or len(value)>limit or any(ord(c)<32 for c in value):
        raise ValueError('Ugyldig eller for lang verdi i leveransekontekst.')
    value=value.strip()
    if required and not value:raise ValueError('Identitet og kildehenvisning må oppgis.')
    return value


def _keys(value, keys):
    if not isinstance(value,dict) or set(value)!=set(keys):raise ValueError('Ugyldig leveransekontekst.')


def _choice(value, choices):
    if not isinstance(value,str) or value not in choices:raise ValueError('Ukjent leveranserolle.')
    return value


def validate(data):
    _keys(data,blank())
    out=blank()
    out['base']=_choice(data['base'],BASES)
    out['base_reference']=_text(data['base_reference'],required=out['base']!='unknown')
    if out['base']=='unknown' and out['base_reference']:raise ValueError('Velg dokumentert kildebase eller fjern kildehenvisning.')
    m=data['migration'];_keys(m,blank()['migration'])
    out['migration']={k:_text(v,10 if k=='date' else 500) for k,v in m.items()}
    m=out['migration']
    if m['date'] and date.fromisoformat(m['date']).isoformat()!=m['date']:raise ValueError('Bruk dato ÅÅÅÅ-MM-DD.')
    if any(m[k] for k in ('method','actor','date')) and not m['reference']:
        raise ValueError('Migrerings-/uttrekksopplysninger krever kildehenvisning.')
    if m['reference'] and not any(m[k] for k in ('method','actor','date')):
        raise ValueError('Oppgi minst én migrerings-/uttrekksopplysning.')
    for group,keys in [('related',('kind','identity','relation','reference')),('versions',('role','description','reference'))]:
        rows=data[group]
        if not isinstance(rows,list) or len(rows)>50:raise ValueError('Maksimalt 50 rader per leveranseregister.')
        seen=set()
        for row in rows:
            _keys(row,keys)
            if group=='related':
                item={'kind':_choice(row['kind'],KINDS),'identity':_text(row['identity'],required=True),
                      'relation':_choice(row['relation'],RELATIONS),'reference':_text(row['reference'],required=True)}
                key=(item['kind'],item['identity'].casefold(),item['relation'])
            else:
                item={'role':_choice(row['role'],VERSIONS),'description':_text(row['description'],required=True),
                      'reference':_text(row['reference'],required=True)}
                key=(item['role'],item['description'].casefold())
            if key in seen:raise ValueError('Duplikat i leveransekontekst.')
            seen.add(key);out[group].append(item)
    return out


def digest(data):
    return sha256(json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def binding(index):
    uid=index.get('job_uid');depot=index.get('depot_sha256')
    if not isinstance(uid,str) or not uid or not isinstance(depot,str) or not re.fullmatch('[0-9a-f]{64}',depot):
        raise ValueError('Mangler entydig Work- eller depotbinding.')
    return {'job_uid':uid,'depot_sha256':depot}


def record(data,index,author,when=None):
    stamp=when or datetime.now().astimezone().isoformat()
    if not isinstance(stamp,str) or len(stamp)>64:raise ValueError('Ugyldig registreringstid.')
    dt=datetime.fromisoformat(stamp)
    if dt.utcoffset() is None or dt.isoformat()!=stamp:raise ValueError('Ugyldig registreringstid.')
    binds=binding(index);data=validate(data)
    if any(r['identity'].casefold()==binds['job_uid'].casefold() for r in data['related']):
        raise ValueError('En jobb kan ikke relateres til sin egen Work-UID.')
    return {'schema':1,'binding':binds,'author':_text(author,250,True),
            'registered_at':stamp,'data':data}


def validate_record(value,index):
    _keys(value,('schema','binding','author','registered_at','data'))
    if type(value['schema']) is not int or value['schema']!=1 or value['binding']!=binding(index):
        raise ValueError('Leveransekonteksten tilhører en annen jobb eller kontrollrevisjon.')
    if value!=record(value['data'],index,value['author'],value['registered_at']):
        raise ValueError('Ugyldig registrert leveransekontekst.')
    return deepcopy(value)


def _path(work):
    from noark5_workflow.reporting.professional_report_v027_a32 import _safe_file
    return _safe_file(work,RELATIVE)


def load(work,index,*,allow_previous=False):
    path=_path(work)
    if not path.exists():return None
    if not path.is_file() or path.stat().st_size>MAX_BYTES:raise ValueError("Ugyldig leveransekontekstfil.")
    with path.open('rb') as handle:raw=handle.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError('Leveransekonteksten er for stor.')
    data=json.loads(raw.decode('utf-8'))
    # Never silently reuse context after a new depot revision or in another job.
    if allow_previous and isinstance(data,dict) and isinstance(data.get("binding"),dict):
        old=data["binding"]
        if old.get("job_uid")==index.get("job_uid"):
            return validate_record(data,old)
    return validate_record(data,index)


def save(work,snapshot,index,value,expected):
    from noark5_workflow.reporting.qa_complete_report_v023_a13 import _check_binding
    from noark5_workflow.core.atomic_publish_v030_a26 import publish_atomic
    root,_=_check_binding(work,snapshot,index)
    value=validate_record(value,index)
    path=_path(root);path.parent.mkdir(exist_ok=True)
    temp=path.with_name(path.name+'.'+uuid4().hex+'.tmp')
    raw=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()
    if len(raw)>MAX_BYTES:raise ValueError('Leveransekonteksten er for stor.')
    def check():
        if _path(root)!=path or load(root,index,allow_previous=True)!=expected:
            raise ValueError('Leveransekonteksten er endret. Åpne rapportprosessen på nytt.')
    check()
    try:
        with temp.open('xb') as handle:handle.write(raw)
        publish_atomic(temp,path,replace_existing=expected is not None,before_attempt=check)
    finally:
        if temp.exists():temp.unlink()
    return value


def verify_manifest(manifest):
    if 'report_delivery_relations' not in manifest or 'report_delivery_relations_sha256' not in manifest:
        raise ValueError('Leveransekontekst eller avtrykk mangler.')
    value=validate_record(manifest['report_delivery_relations'],
        {'job_uid':manifest['work_job_uid'],'depot_sha256':manifest['depot_report_sha256']})
    if manifest.get('report_delivery_relations_sha256')!=digest(value):
        raise ValueError('Leveransekontekstens avtrykk samsvarer ikke.')


def field_values(value):
    if value is None:return dict.fromkeys(FIELDS)
    data=value['data'];m=data['migration']
    def unique(kind):
        ids={r['identity'] for r in data['related'] if r['kind']==kind}
        return next(iter(ids)) if len(ids)==1 else None
    roles={r['role'] for r in data['versions']}
    return {'source_base':BASES[data['base']] if data['base']!='unknown' else None,
            'migration_method':m['method'] or None,'migration_actor':m['actor'] or None,
            'migration_date':m['date'] or None,
            'related_production_id':unique('noark_production'),
            'related_hist_id':unique('noark_hist'),'related_siard_id':unique('siard'),
            'document_version_roles':', '.join(label for k,label in VERSIONS.items() if k in roles) or None}


def html(value):
    if value is None:return ''
    d=value['data'];m=d['migration']
    def p(title,text):return '<p><b>'+escape(title)+':</b> '+escape(text or 'Ikke dokumentert')+'</p>'
    def table(headers,rows):
        if not rows:return '<p>Ingen relasjoner dokumentert.</p>'
        return '<table><thead><tr>'+''.join('<th>'+escape(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join(
            '<tr>'+''.join('<td>'+escape(c)+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table>'
    return ('<h2>Migrering og uttrekksmetode</h2><p>Registrert leveransekontekst med oppgitte kildehenvisninger; ikke en ny teknisk kontroll.</p>'+
            p('Registrert av',value['author'])+p('Registrert tidspunkt',value['registered_at'])+
            p('Kildebase',BASES[d['base']])+p('Kildehenvisning',d['base_reference'])+
            p('Metode',m['method'])+p('Aktør',m['actor'])+p('Dato',m['date'])+p('Kildehenvisning',m['reference'])+
            '<h2>Relaterte uttrekk</h2><p>Separate uttrekk og representasjoner. Kontrollresultater og antall er ikke slått sammen.</p>'+
            table(('Type','Leveranse-/uttrekks-ID','Relasjon','Kildehenvisning'),
                  [(KINDS[r['kind']],r['identity'],RELATIONS[r['relation']],r['reference']) for r in d['related']])+
            '<h2>Dokumentversjoner – leveransekontekst</h2><p>Registrerte versjonsroller; ikke en opptelling eller automatisk klassifisering av filer.</p>'+
            table(('Versjonsrolle','Beskrivelse','Kildehenvisning'),
                  [(VERSIONS[r['role']],r['description'],r['reference']) for r in d['versions']]))
