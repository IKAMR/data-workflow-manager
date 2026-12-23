"""Immutable, portable report text resources in the established local data root.

A25 storage contract; A26 adds an optional declarative condition.
Historical resource bytes and static freeze shape remain unchanged.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from uuid import uuid4
import json
import re
import tempfile

from app import reusable_profiles_v032_a11 as profiles
from app.user_data_v032_a13 import _mkdir, _safe, _exists, _copy_new
from app.user_profile import user_data_dir

KIND = 'report-text'
MODULES = tuple(f'R{i:02d}' for i in range(1, 23))
LANGUAGES = ('nb-NO', 'nn-NO', 'en')
CATEGORIES = ('standard', 'system', 'depot', 'letter')
FIELDS = ('archive_creator','archive_owner','depot','reviewer','job_id','job_name',
          'system_name','system_vendor','system_version','report_date','report_id','technical_status',
          'source_base','migration_method','migration_actor','migration_date',
          'related_production_id','related_hist_id','related_siard_id','document_version_roles')
RULE_OPERATORS = ('present','missing','equals','not_equals')
MAX_REVISIONS = 5000
MAX_SELECTED = 12


def payload(data):
    required=('resource_id','revision','language','category','module','owner','body','fields')
    profiles.keys(data, (*required,'rule') if isinstance(data,dict) and 'rule' in data else required)
    rid=data['resource_id']
    if not isinstance(rid,str) or not re.fullmatch(r'[0-9a-f]{32}',rid):
        raise ValueError('Ugyldig tekstressurs-ID.')
    rev=data['revision']
    if type(rev) is not int or not 1<=rev<=999999:
        raise ValueError('Ugyldig tekstressursrevisjon.')
    if data['language'] not in LANGUAGES or data['category'] not in CATEGORIES or data['module'] not in MODULES:
        raise ValueError('Ugyldig språk, ressurskategori eller rapportmodul.')
    owner=profiles.name(data['owner'])
    body=data['body']
    if (not isinstance(body,str) or not body.strip() or len(body)>5000 or
            any(ord(c)<32 and c not in '\n\r\t' for c in body)):
        raise ValueError('Standardtekst må være 1–5000 tegn.')
    body=body.replace('\r\n','\n').replace('\r','\n').strip()
    fields=profiles.choices(data['fields'],FIELDS)
    used=re.findall(r'\{\{([a-z_]+)\}\}',body)
    remainder=re.sub(r'\{\{[a-z_]+\}\}','',body)
    if '{{' in remainder or '}}' in remainder or set(used)!=set(fields):
        raise ValueError('Plassholdere må være deklarerte, tillatte feltnavn i {{felt}}.')
    result=dict(resource_id=rid,revision=rev,language=data['language'],
                category=data['category'],module=data['module'],owner=owner,
                body=body,fields=fields)
    if 'rule' in data:result['rule']=validate_rule(data['rule'])
    return result


def validate_rule(rule):
    profiles.keys(rule,('field','operator','value'))
    field,operator,value=rule['field'],rule['operator'],rule['value']
    if field not in FIELDS or operator not in RULE_OPERATORS or not isinstance(value,str):
        raise ValueError('Ugyldig standardtekstregel.')
    if operator in ('present','missing'):
        if value!='':raise ValueError('Tilstede/mangler krever ingen sammenligningsverdi.')
    else:value=profiles.name(value)
    return dict(field=field,operator=operator,value=value)


def needs_resolution(row):
    return bool(row['data']['fields'] or 'rule' in row['data'])


def make(label, *, owner, body, module, language='nb-NO', category='standard',
         resource_id=None, revision=1, rule=None):
    if not isinstance(body,str):raise ValueError('Standardtekst må være tekst.')
    data=dict(resource_id=resource_id or uuid4().hex,
        revision=revision,language=language,category=category,module=module,
        owner=owner,body=body,fields=list(dict.fromkeys(re.findall(r'\{\{([a-z_]+)\}\}',body))))
    if rule is not None:data['rule']=rule
    return profiles.envelope(KIND,label,data)


def key(row):
    data=row['data']
    return data['resource_id']+'-r'+f"{data['revision']:06d}"


def digest(row):
    return sha256(json.dumps(row,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8')).hexdigest()


class TextResources:
    def __init__(self,directory=None):
        self.directory=Path(directory) if directory is not None else user_data_dir()/'report-texts'

    def list(self):
        rows={}; errors=[]
        if not _exists(self.directory):return rows,errors
        _safe(self.directory,directory=True)
        for i,p in enumerate(sorted(self.directory.glob('*.json'))):
            if i>=MAX_REVISIONS:
                raise ValueError('For mange tekstressursrevisjoner.')
            try:
                _safe(p)
                row=profiles.read(p,KIND)
                if p.stem!=key(row):raise ValueError('Ressurs-ID/revisjon samsvarer ikke.')
                rows[key(row)]=row
            except (OSError,ValueError,RuntimeError) as exc:
                errors.append(p.name+': '+str(exc))
        return rows,errors

    def save(self,row):
        """Import/publish an exact immutable revision; conflicts never overwrite."""
        row=profiles.validate(row,KIND)
        _mkdir(self.directory.parent);_mkdir(self.directory)
        target=self.directory/(key(row)+'.json')
        if _exists(target):
            _safe(target)
            if profiles.read(target,KIND)!=row:raise FileExistsError('Samme ressurs-ID/revisjon har annet innhold.')
            return key(row)
        rows,errors=self.list()
        if errors:raise ValueError('Kontroller uleselige tekstressurser før registeret endres.')
        if len(rows)>=MAX_REVISIONS:raise ValueError('For mange tekstressursrevisjoner.')
        with tempfile.TemporaryDirectory(prefix='.dwm-text-',dir=self.directory) as tmp:
            source=Path(tmp)/'resource.json'
            profiles.write(source,row,KIND)
            _copy_new(source,target,sha256(source.read_bytes()).hexdigest())
        return key(row)

    def revise(self,previous,*,label,owner,body,module,language,category,rule=None):
        previous=profiles.validate(previous,KIND)
        rows,errors=self.list()
        if errors or rows.get(key(previous))!=previous:
            raise ValueError('Valgt revisjon finnes ikke uendret i registeret.')
        rid=previous['data']['resource_id']
        latest=max(r['data']['revision'] for r in rows.values() if r['data']['resource_id']==rid)
        if latest!=previous['data']['revision']:raise ValueError('Velg nyeste revisjon før redigering.')
        row=make(label,owner=owner,body=body,module=module,language=language,
                 category=category,resource_id=rid,revision=latest+1,rule=rule)
        self.save(row)
        return row


def validate_selection(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>MAX_SELECTED:
        raise ValueError('Velg høyst 12 standardtekster.')
    selected=[];ids=set()
    for value in rows:
        row=profiles.validate(deepcopy(value),KIND)
        rid=row['data']['resource_id']
        if rid in ids:raise ValueError('Velg kun én revisjon per tekstressurs.')
        ids.add(rid)
        selected.append(row)
    return selected


def freeze(rows):
    frozen=[]
    for row in validate_selection(rows):
        if needs_resolution(row):
            raise ValueError('Tekstressurs med dynamiske felt eller regel krever bekreftet tekstforslag.')
        frozen.append({'resource':row,'sha256':digest(row)})
    return frozen


def verify_frozen(rows):
    if not isinstance(rows,list) or any(not isinstance(r,dict) or set(r)!={'resource','sha256'} for r in rows):
        raise ValueError('Ugyldig frosset tekstressursgrunnlag.')
    expected=freeze([r['resource'] for r in rows])
    if rows!=expected:raise ValueError('Tekstressursavtrykk samsvarer ikke.')
